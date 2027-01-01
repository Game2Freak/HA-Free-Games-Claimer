"""Handle duplicate findmnt output in Debian's Chromium shared-memory probe.

Keep the distribution launcher and its flags. Only patch the known probe;
a different package version is left intact and checked in native CI.
"""
from pathlib import Path

PROBE = 'shm_avail=$(findmnt -bnr -o avail -T /dev/shm)'
CONDITION = 'if [ $shm_avail -lt 4080218931 ]'
# df reports the space on the filesystem actually backing the path.
NEW_PROBE = "shm_avail=$(LC_ALL=C df -B1 --output=avail /dev/shm | tail -n 1 | tr -d '[:space:]')\ncase $shm_avail in ''|*[!0-9]*) shm_avail=0;; esac"
NEW_CONDITION = 'if [ "$shm_avail" -lt 4080218931 ]'


def fix(path=Path("/etc/chromium.d/dev-shm")):
    if not path.is_file():
        print("Chromium shared-memory probe not present; no patch applied")
        return False
    content = path.read_text()
    if content.count(PROBE) != 1 or content.count(CONDITION) != 1:
        print("Chromium shared-memory probe differs; no patch applied")
        return False
    path.write_text(content.replace(PROBE, NEW_PROBE).replace(CONDITION, NEW_CONDITION))
    print("Corrected Debian Chromium shared-memory probe")
    return True


if __name__ == "__main__":
    fix()
