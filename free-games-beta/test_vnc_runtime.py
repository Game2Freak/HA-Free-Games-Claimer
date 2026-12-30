"""Native CI smoke test: disposable Xvfb and VNC, no accounts or exposed ports."""
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import tempfile
import time


def listeners(path, port):
    table = Path(path)
    if not table.exists():
        return []
    return [line.split()[1] for line in table.read_text().splitlines()[1:]
            if line.split()[3] == "0A" and int(line.split()[1].split(":")[1], 16) == port]


def verify(proc, port, expected, auth_type):
    for _ in range(100):
        if proc.poll() is not None:
            raise RuntimeError("x11vnc exited early")
        if listeners("/proc/net/tcp", port):
            break
        time.sleep(.1)
    assert listeners("/proc/net/tcp", port) == [expected], "Unexpected IPv4 listener"
    assert not listeners("/proc/net/tcp6", port), "Unexpected IPv6 listener"
    with socket.create_connection(("127.0.0.1", port), timeout=3) as conn:
        conn.settimeout(3)
        with conn.makefile("rb") as stream:
            greeting = stream.read(12)
            assert greeting.startswith(b"RFB "), "Missing VNC protocol greeting"
            conn.sendall(b"RFB 003.008\n")
            count = stream.read(1)
            assert count and count[0], "No VNC security types offered"
            types = stream.read(count[0])
            assert auth_type in types, "Expected VNC security type missing"
            if auth_type == 2:
                assert 1 not in types, "Direct VNC must require authentication"
    print(f"VNC {port}: correct IPv4 listener and security type", flush=True)


def stop(proc):
    if proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=3)


def main():
    print("Starting private X display", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        auth = Path(tmp) / "Xauthority"
        auth.touch(mode=0o600)
        env = {**os.environ, "DISPLAY": ":99", "XAUTHORITY": str(auth), "HOME": tmp}
        subprocess.run(["xauth", "-f", str(auth), "add", ":99", "MIT-MAGIC-COOKIE-1", secrets.token_hex(16)],
                       env=env, check=True, timeout=5)
        procs = []
        try:
            x = subprocess.Popen(["Xvfb", ":99", "-screen", "0", "640x480x24", "-nolisten", "tcp",
                                  "-auth", str(auth)], env=env, start_new_session=True)
            procs.append(x)
            for _ in range(50):
                if x.poll() is not None:
                    raise RuntimeError("Xvfb exited early")
                probe = subprocess.run(["xdpyinfo"], env=env, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, timeout=2)
                if probe.returncode == 0:
                    break
                time.sleep(.1)
            else:
                raise RuntimeError("Display did not become ready")
            common = ["x11vnc", "-display", ":99", "-auth", str(auth),
                      "-no6", "-noipv6", "-rfbportv6", "0", "-httpportv6", "0", "-forever", "-shared", "-noremote"]
            password = Path(tmp) / "test-password"
            password.write_text("Test1234\n")
            password.chmod(0o600)
            configs = [
                (5900, "0100007F:170C", 1, ["-localhost", "-listen", "127.0.0.1", "-nopw"]),
                (5901, "00000000:170D", 2, ["-listen", "0.0.0.0", "-passwdfile", "rm:" + str(password)]),
            ]
            for port, expected, auth_type, args in configs:
                print(f"Starting test listener {port}", flush=True)
                proc = subprocess.Popen(common + ["-rfbport", str(port)] + args, env=env, start_new_session=True)
                procs.append(proc)
                verify(proc, port, expected, auth_type)
        finally:
            for proc in reversed(procs):
                stop(proc)
    print("VNC smoke test complete", flush=True)

if __name__ == "__main__":
    main()
