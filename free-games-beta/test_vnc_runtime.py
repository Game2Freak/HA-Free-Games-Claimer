"""Native CI smoke test: private disposable Xvfb/VNC, no accounts or host ports."""
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time


def listeners(path, port):
    return [line.split()[1] for line in Path(path).read_text().splitlines()[1:]
            if line.split()[3] == "0A" and int(line.split()[1].split(":")[1], 16) == port]


def verify(proc, port, expected):
    for _ in range(100):
        if proc.poll() is not None:
            raise RuntimeError("x11vnc exited early")
        if listeners("/proc/net/tcp", port):
            break
        time.sleep(.1)
    assert listeners("/proc/net/tcp", port) == [expected], "Unexpected IPv4 listener"
    assert not listeners("/proc/net/tcp6", port), "Unexpected IPv6 listener"
    with socket.create_connection(("127.0.0.1", port), timeout=3) as conn:
        assert conn.recv(12).startswith(b"RFB "), "Missing VNC protocol greeting"


def main():
    common = ["x11vnc", "-display", os.environ["DISPLAY"], "-auth", os.environ["XAUTHORITY"],
              "-no6", "-noipv6", "-forever", "-shared", "-noremote"]
    with tempfile.TemporaryDirectory() as tmp:
        password = Path(tmp) / "test-password"
        password.write_text("Test1234\n")
        password.chmod(0o600)
        configs = [
            (5900, "0100007F:170C", ["-localhost", "-listen", "127.0.0.1", "-nopw"]),
            (5901, "00000000:170D", ["-listen", "0.0.0.0", "-passwdfile", "rm:" + str(password)]),
        ]
        procs = []
        try:
            for port, expected, args in configs:
                proc = subprocess.Popen(common + ["-rfbport", str(port)] + args)
                procs.append(proc)
                verify(proc, port, expected)
        finally:
            for proc in reversed(procs):
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()

if __name__ == "__main__":
    main()
