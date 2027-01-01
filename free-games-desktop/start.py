"""Start a persistent browser desktop without changing Chromium's security settings."""
import json
import os
import re
import secrets
import signal
import subprocess
import time
from pathlib import Path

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
STORE = "https://chromewebstore.google.com/detail/free-game-claimer-for-ste/mndghaafpgiinfecbbbcppppiblmjepk"
children = []
stopping = False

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

def start(name, args, *, browser_user=False, session_bus=False):
    log("Starting " + name)
    env = browser_env()
    if session_bus:
        env["DBUS_SESSION_BUS_ADDRESS"] = SESSION_ADDRESS
    proc = subprocess.Popen(unprivileged(args) if browser_user else args,
                            env=env, start_new_session=True)
    children.append((name, proc))
    return proc

def publish_status():
    # This is process health only; never read browser profiles or account data.
    data = {"checked_at": time.time(),
            "components": {name: proc.poll() is None for name, proc in children}}
    temp = STATUS.with_suffix(".tmp")
    temp.write_text(json.dumps(data), encoding="utf-8")
    temp.chmod(0o644)
    temp.replace(STATUS)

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
    defaults = {"direct_vnc": False, "vnc_password": "",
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

def main():
    signal.signal(signal.SIGTERM, stop_requested)
    signal.signal(signal.SIGINT, stop_requested)
    STATUS.unlink(missing_ok=True)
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
    first_start = not (PROFILE / "Local State").exists()
    start_session_bus()
    args = ["chromium", "--user-data-dir=" + str(PROFILE),
            "--no-first-run", "--no-default-browser-check"]
    if first_start:
        args.append(STORE)
    start(CHROMIUM, args, browser_user=True, session_bus=True)
    next_status = 0
    optional_failure_logged = False
    while not stopping:
        for name, proc in children:
            if proc.poll() is not None:
                if name == DIRECT_VNC:
                    if not optional_failure_logged:
                        log("Direct VNC stopped; Ingress remains available.")
                        optional_failure_logged = True
                    continue
                raise RuntimeError(f"{name} exited ({proc.returncode}); see logs above")
        if time.monotonic() >= next_status:
            publish_status()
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
        cleanup()
        VNC_PASSWORD.unlink(missing_ok=True)
    raise SystemExit(status)
