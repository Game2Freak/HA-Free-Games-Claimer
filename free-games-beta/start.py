"""Start a persistent browser desktop without changing Chromium's security settings."""
import json
import os
import sys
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
STATUS = Path("/usr/share/novnc/desktop-status.json")
DISPLAY = ":0"
EXTENSION = Path("/opt/free-games-monitor/extension")
REPORT = Path("/usr/share/novnc/monitor-status.json")
sys.path.insert(0, "/opt/free-games-monitor")
from native_host import validate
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
    return dict(os.environ, HOME=str(HOME), USER="browser", LOGNAME="browser",
                DISPLAY=DISPLAY, XAUTHORITY=str(AUTH), XDG_RUNTIME_DIR=str(RUNTIME))

def unprivileged(args):
    return ["setpriv", "--reuid=1000", "--regid=1000", "--init-groups", "--", *args]

def start(name, args, *, browser_user=False):
    log("Starting " + name)
    proc = subprocess.Popen(unprivileged(args) if browser_user else args,
                            env=browser_env(), start_new_session=True)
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

def publish_monitor():
    # Read as the browser user; do not follow profile-controlled paths as root.
    # Bound the read before parsing. Publish only validated, allowlisted fields.
    try:
        result = subprocess.run(unprivileged(["python3", "-c",
            "from pathlib import Path; import sys; p=Path.home()/'.local/share/ha-free-games-monitor/status.json'; sys.stdout.buffer.write(p.open('rb').read(262145))"]),
            env=browser_env(), capture_output=True, timeout=2, check=True)
        if len(result.stdout) > 262144:
            raise ValueError("Report exceeds limit")
        report = validate(json.loads(result.stdout))
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        REPORT.unlink(missing_ok=True)
        return
    temp = REPORT.with_suffix(".tmp")
    temp.write_text(json.dumps(report, allow_nan=False), encoding="utf-8")
    temp.chmod(0o644)
    temp.replace(REPORT)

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

def cleanup():
    for name, proc in reversed(children):
        if proc.poll() is None:
            log("Stopping " + name)
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()

def main():
    signal.signal(signal.SIGTERM, stop_requested)
    signal.signal(signal.SIGINT, stop_requested)
    STATUS.unlink(missing_ok=True)
    REPORT.unlink(missing_ok=True)
    for directory in (HOME, PROFILE, RUNTIME):
        owned_dir(directory)
    AUTH.touch(mode=0o600, exist_ok=True)
    os.chown(AUTH, UID, GID)
    AUTH.chmod(0o600)
    # X11 access is local and requires a randomly generated cookie.
    subprocess.run(unprivileged(["xauth", "-f", str(AUTH), "add", DISPLAY,
                                 "MIT-MAGIC-COOKIE-1", secrets.token_hex(16)]),
                   env=browser_env(), check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    start("X display", ["Xvfb", DISPLAY, "-screen", "0", "1280x800x24",
                        "-nolisten", "tcp", "-auth", str(AUTH)], browser_user=True)
    wait_display()
    start("window manager", ["openbox"], browser_user=True)
    start("local VNC", ["x11vnc", "-display", DISPLAY, "-auth", str(AUTH),
                        "-localhost", "-rfbport", "5900", "-forever", "-shared",
                        "-nopw"], browser_user=True)
    start("local WebSocket bridge", ["websockify", "127.0.0.1:6080",
                                     "127.0.0.1:5900"], browser_user=True)
    start("Ingress", ["nginx", "-g", "daemon off;"])
    args = ["dbus-run-session", "--", "chromium", "--user-data-dir=" + str(PROFILE),
            "--no-first-run", "--no-default-browser-check",
            "--load-extension=" + str(EXTENSION)]
    start("Chromium", args, browser_user=True)
    next_status = 0
    while not stopping:
        for name, proc in children:
            if proc.poll() is not None:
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
    raise SystemExit(status)

