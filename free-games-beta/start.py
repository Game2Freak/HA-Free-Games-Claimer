"""Start a persistent browser desktop without changing Chromium's security settings."""
import json
import os
import re
import sys
import secrets
import signal
import subprocess
import time
from pathlib import Path
from datetime import datetime, timezone

UID = GID = 1000
HOME = Path("/data/home")
PROFILE = HOME / "chromium"
RUNTIME = Path("/run/browser")
AUTH = RUNTIME / "Xauthority"
SESSION_SOCKET = RUNTIME / "session-bus"
SESSION_ADDRESS = "unix:path=" + str(SESSION_SOCKET)
CHROMIUM = "Chromium"
STATUS = Path("/usr/share/novnc/desktop-status.json")
DISPLAY = ":0"
OPTIONS = Path("/data/options.json")
VNC_PASSWORD = RUNTIME / "direct-vnc-password"
DIRECT_VNC = "direct VNC"
MQTT_REPORTER = "optional MQTT reporting"
EXTENSION = Path("/opt/free-games-monitor/extension")
REPORT = Path("/usr/share/novnc/monitor-status.json")
BUNDLE_MARKER = Path("/data/ha-extension-started-version")
sys.path.insert(0, "/opt/free-games-monitor")
from native_host import ID, ReportValidationError, validate
from prepare import OVERLAY_REVISION
children = []
stopping = False
monitor_state = None
reporter_expected = False
reporter_restarts = 0
browser_started_at = None

def log(message):
    print(message, flush=True)

def stop_requested(*_):
    global stopping
    stopping = True

def owned_dir(path):
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chown(path, UID, GID)
    path.chmod(0o700)

def browser_env():
    return dict({k: v for k, v in os.environ.items() if k not in ("SUPERVISOR_TOKEN", "HASSIO_TOKEN")},
                HOME=str(HOME), USER="browser", LOGNAME="browser",
                DISPLAY=DISPLAY, XAUTHORITY=str(AUTH), XDG_RUNTIME_DIR=str(RUNTIME),
                FONTCONFIG_FILE="/etc/fonts/fonts.conf", FONTCONFIG_PATH="/etc/fonts")

def unprivileged(args):
    return ["setpriv", "--reuid=1000", "--regid=1000", "--init-groups", "--", *args]

def start(name, args, *, browser_user=False, supervisor_service=False, session_bus=False):
    log("Starting " + name)
    env = browser_env()
    if session_bus:
        env["DBUS_SESSION_BUS_ADDRESS"] = SESSION_ADDRESS
    if supervisor_service:
        env["SUPERVISOR_TOKEN"] = os.environ.get("SUPERVISOR_TOKEN", "")
    proc = subprocess.Popen(unprivileged(args) if browser_user else args,
                            env=env, start_new_session=True)
    children.append((name, proc))
    return proc

def publish_status():
    # This is process health only; never read browser profiles or account data.
    data = {"checked_at": time.time(),
            "components": {name: proc.poll() is None for name, proc in children},
            "mqtt_restart_attempts": reporter_restarts}
    if reporter_expected:
        data["components"].setdefault(MQTT_REPORTER, False)
    temp = STATUS.with_suffix(".tmp")
    temp.write_text(json.dumps(data), encoding="utf-8")
    temp.chmod(0o644)
    temp.replace(STATUS)

def monitor_log(state):
    global monitor_state
    if state != monitor_state:
        log("HA monitoring report: " + state)
        monitor_state = state

def publish_monitor():
    # Read as the browser user; do not follow profile-controlled paths as root.
    # Bound the read before parsing. Publish only validated, allowlisted fields.
    try:
        result = subprocess.run(unprivileged(["python3", "-c",
            "from pathlib import Path; import sys; p=Path.home()/'.local/share/ha-free-games-monitor/status.json'; sys.stdout.buffer.write(p.open('rb').read(262145))"]),
            env=browser_env(), capture_output=True, timeout=2, check=True)
    except (OSError, subprocess.SubprocessError):
        REPORT.unlink(missing_ok=True)
        monitor_log("waiting for readable native snapshot (check extension diagnostics)")
        return
    try:
        if len(result.stdout) > 262144:
            raise ValueError("Report exceeds limit")
        report = validate(json.loads(result.stdout))
        stamp = datetime.fromisoformat(report["reportedAt"].replace("Z", "+00:00"))
        age = (datetime.now(timezone.utc) - stamp).total_seconds()
        if not snapshot_from_start(stamp, browser_started_at):
            REPORT.unlink(missing_ok=True)
            monitor_log("waiting for a snapshot from the current browser start")
            return
    except ReportValidationError as error:
        REPORT.unlink(missing_ok=True)
        monitor_log("native snapshot rejected: " + error.code)
        return
    except (ValueError, TypeError, OverflowError):
        REPORT.unlink(missing_ok=True)
        monitor_log("native snapshot rejected by add-on validation")
        return
    try:
        temp = REPORT.with_suffix(".tmp")
        temp.write_text(json.dumps(report, allow_nan=False), encoding="utf-8")
        temp.chmod(0o644)
        temp.replace(REPORT)
    except OSError:
        REPORT.unlink(missing_ok=True)
        monitor_log("could not publish validated snapshot")
        return
    monitor_log(snapshot_readiness(report, age))


def snapshot_from_start(stamp, started_at):
    # A snapshot from an earlier browser process is not current, even if its
    # normal three-minute freshness window has not elapsed. Never delete it.
    return started_at is not None and stamp >= started_at


def snapshot_readiness(report, age):
    if not -15 <= age <= 180:
        return "snapshot stale or clock outside tolerance"
    if report.get("reportSource") != "background":
        return "fresh snapshot available; waiting for background worker verification"
    revision = report.get("workerRevision")
    if revision == OVERLAY_REVISION:
        return "fresh snapshot available; background worker current (revision %d)" % OVERLAY_REVISION
    if type(revision) is int:
        return "fresh snapshot available; background revision differs (expected %d)" % OVERLAY_REVISION
    return "fresh snapshot available; background revision unavailable"


class ReporterRestartBudget:
    """Bounded process recovery; never restarts Chromium or forces claims."""
    def __init__(self):
        self.attempts = 0
        self.deadline = None

    def schedule(self, now):
        if self.deadline is not None:
            return True
        if self.attempts >= 3:
            return False
        self.deadline = now + (30 * 2 ** self.attempts)
        return True

    def take(self, now):
        if self.deadline is None or now < self.deadline:
            return False
        self.deadline = None
        self.attempts += 1
        return True


def launch_reporter():
    start(MQTT_REPORTER, ["python3", "-u", "/opt/free-games-monitor/mqtt_reporter.py"], supervisor_service=True)


def maintain_reporter(budget, now):
    global reporter_restarts
    for name, proc in list(children):
        if name == MQTT_REPORTER and proc.poll() is not None:
            children.remove((name, proc))
            log("Optional MQTT reporter exited; desktop remains available.")
            if not budget.schedule(now):
                log("Optional MQTT restart budget exhausted; inspect logs or restart the add-on manually.")
    if budget.take(now):
        reporter_restarts = budget.attempts
        log("Restarting optional MQTT reporter (attempt %d of 3)" % budget.attempts)
        try:
            launch_reporter()
        except OSError:
            log("Optional MQTT reporter could not start; desktop remains available.")
            if not budget.schedule(now):
                log("Optional MQTT restart budget exhausted; inspect logs or restart the add-on manually.")

def wait_display():
    for _ in range(100):
        if stopping:
            raise RuntimeError("Stop requested")
        if children[0][1].poll() is not None:
            raise RuntimeError("X server exited")
        if subprocess.run(unprivileged(["xdpyinfo"]), env=browser_env(),
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
            return
        time.sleep(.1)
    raise RuntimeError("X server did not become ready")

def start_session_bus():
    # Keep the session bus alive until after Chromium has exited.
    SESSION_SOCKET.unlink(missing_ok=True)
    proc = start("browser session bus",
                 ["dbus-daemon", "--session", "--nofork", "--address=" + SESSION_ADDRESS],
                 browser_user=True)
    for _ in range(50):
        if stopping or proc.poll() is not None:
            raise RuntimeError("Browser session bus stopped before becoming ready")
        try:
            probe = subprocess.run(unprivileged(["dbus-send", "--bus=" + SESSION_ADDRESS,
                    "--print-reply", "--dest=org.freedesktop.DBus",
                    "/org/freedesktop/DBus", "org.freedesktop.DBus.ListNames"]),
                    env=browser_env(), stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, timeout=1)
            if probe.returncode == 0:
                return
        except subprocess.TimeoutExpired:
            pass
        time.sleep(.1)
    raise RuntimeError("Browser session bus did not become ready")

def cleanup():
    for name, proc in reversed(children):
        if proc.poll() is None:
            log("Stopping " + name)
            try:
                if name == CHROMIUM:
                    # Let the browser flush its profile before terminating helpers.
                    proc.terminate()
                else:
                    os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=8)
                log("Stopped " + name)
            except subprocess.TimeoutExpired:
                log(name + " did not exit in time; forcing shutdown")
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()

def read_options(path=OPTIONS):
    defaults = {"refresh_extension_on_update": True, "mqtt_reporting": False, "direct_vnc": False, "vnc_password": "",
                "desktop_width": 1280, "desktop_height": 800, "verbose_vnc_logs": False}
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Invalid add-on options")
        defaults.update(data)
    for key, low, high in (("desktop_width", 640, 2560),
                           ("desktop_height", 480, 1600)):
        value = defaults[key]
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"Invalid {key}")
    return defaults

def valid_vnc_password(value):
    # Classic VNC authentication only uses the first eight ASCII characters.
    # Restrict to alphanumeric characters to avoid password-file directives.
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9]{8}", value) is not None

def vnc_log_args(options):
    # x11vnc quiet mode reduces informational chatter; process exit is still logged.
    return [] if options.get("verbose_vnc_logs") is True else ["-quiet"]


def direct_vnc_args(options, password_path=VNC_PASSWORD):
    if options.get("direct_vnc") is not True:
        return None
    if not valid_vnc_password(options.get("vnc_password")):
        log("Direct VNC disabled: set a unique random eight-character alphanumeric password.")
        return None
    return ["x11vnc", "-display", DISPLAY, "-auth", str(AUTH),
            "-listen", "0.0.0.0", "-no6", "-noipv6", "-rfbportv6", "0", "-httpportv6", "0", "-rfbport", "5901", "-forever",
            "-shared", "-noremote", "-passwdfile", "rm:" + str(password_path)] + vnc_log_args(options)

def start_direct_vnc(options):
    VNC_PASSWORD.unlink(missing_ok=True)
    args = direct_vnc_args(options)
    if args is None:
        return
    # Never put the secret into process arguments, environment or logs.
    fd = os.open(VNC_PASSWORD, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as file:
        os.fchown(file.fileno(), UID, GID)
        file.write(options["vnc_password"] + "\n")
    start(DIRECT_VNC, args, browser_user=True)

def upgrade_check_url(options, manifest_path=None, marker=None):
    """Open a local extension-owned upgrade check once per observed bundle change."""
    manifest_path = manifest_path or EXTENSION / "manifest.json"
    marker = marker or BUNDLE_MARKER
    try:
        version = json.loads(manifest_path.read_text())["version"]
        if not isinstance(version, str) or not re.fullmatch(r"[0-9]{1,5}(\.[0-9]{1,5}){3}", version):
            return None
        previous = marker.read_text().strip() if marker.exists() else None
        if previous == version:
            return None
        # Record before opening a tab, so a failing launch cannot loop on restart.
        temp = marker.with_suffix(".tmp")
        temp.write_text(version + "\n")
        temp.chmod(0o600)
        temp.replace(marker)
        if options.get("refresh_extension_on_update") is True:
            return f"chrome-extension://{ID}/ha-upgrade-check.html"
    except (OSError, ValueError, KeyError, TypeError):
        log("Extension upgrade check unavailable; browser startup continues.")
    return None


def main():
    global reporter_expected, browser_started_at
    signal.signal(signal.SIGTERM, stop_requested)
    signal.signal(signal.SIGINT, stop_requested)
    STATUS.unlink(missing_ok=True)
    REPORT.unlink(missing_ok=True)
    for directory in (HOME, PROFILE, RUNTIME):
        owned_dir(directory)
    options = read_options()
    geometry = f'{options["desktop_width"]}x{options["desktop_height"]}x24'
    AUTH.touch(mode=0o600, exist_ok=True)
    os.chown(AUTH, UID, GID)
    AUTH.chmod(0o600)
    # X11 access is local and requires a randomly generated cookie.
    subprocess.run(unprivileged(["xauth", "-f", str(AUTH), "add", DISPLAY,
                                 "MIT-MAGIC-COOKIE-1", secrets.token_hex(16)]),
                   env=browser_env(), check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    start("X display", ["Xvfb", DISPLAY, "-screen", "0", geometry,
                        "-nolisten", "tcp", "-auth", str(AUTH)], browser_user=True)
    wait_display()
    start("window manager", ["openbox"], browser_user=True)
    start("local VNC", ["x11vnc", "-display", DISPLAY, "-auth", str(AUTH),
                        "-localhost", "-listen", "127.0.0.1", "-no6", "-noipv6", "-rfbportv6", "0", "-httpportv6", "0", "-rfbport", "5900", "-forever", "-shared",
                        "-noremote", "-nopw"] + vnc_log_args(options), browser_user=True)
    start("local WebSocket bridge", ["websockify", "127.0.0.1:6080",
                                     "127.0.0.1:5900"], browser_user=True)
    start("Ingress", ["nginx", "-g", "daemon off;"])
    try:
        start_direct_vnc(options)
    except OSError:
        log("Direct VNC could not start; Ingress remains available.")
        VNC_PASSWORD.unlink(missing_ok=True)
    start_session_bus()
    args = ["chromium", "--user-data-dir=" + str(PROFILE),
            "--no-first-run", "--no-default-browser-check",
            "--load-extension=" + str(EXTENSION)]
    check_url = upgrade_check_url(options)
    if check_url:
        log("Opening one-time local extension upgrade check")
        args.append(check_url)
    browser_started_at = datetime.now(timezone.utc)
    start(CHROMIUM, args, browser_user=True, session_bus=True)
    reporter_expected = options.get("mqtt_reporting") is True
    restart_budget = ReporterRestartBudget()
    if reporter_expected:
        try:
            launch_reporter()
        except OSError:
            log("Optional MQTT reporting could not start; desktop remains available.")
            restart_budget.schedule(time.monotonic())
    next_status = 0
    optional_failure_logged = set()
    while not stopping:
        if reporter_expected:
            maintain_reporter(restart_budget, time.monotonic())
        for name, proc in children:
            if proc.poll() is not None:
                if name in (DIRECT_VNC, MQTT_REPORTER):
                    if name not in optional_failure_logged:
                        log(f"{name} stopped; desktop remains available.")
                        optional_failure_logged.add(name)
                    continue
                raise RuntimeError(f"{name} exited ({proc.returncode}); see logs above")
        if time.monotonic() >= next_status:
            publish_status()
            publish_monitor()
            next_status = time.monotonic() + 5
        time.sleep(1)

if __name__ == "__main__":
    status = 0
    try:
        main()
    except Exception as exc:
        log(f"Desktop stopped: {exc}")
        status = 0 if stopping else 1
    finally:
        STATUS.unlink(missing_ok=True)
        REPORT.unlink(missing_ok=True)
        cleanup()
        VNC_PASSWORD.unlink(missing_ok=True)
    raise SystemExit(status)




