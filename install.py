"""CAPTAIN RICK'S ISS MONITORS — the house installer.

Copies the program from this folder into the owner's chosen home
(default: ~/CaptainRicksISSMonitors, or the folder named on the
command line), verifies every copied file's SHA-256 against its
source, and writes the install record (.iss-monitors-manifest.json
+ INSTALL-REPORT.txt) into the installed copy. The uninstaller
reads that same record and removes exactly what the installer
placed — nothing else.

The package carries all of the program's own assets — nothing is
fetched at install time. Only live DATA (the position service, the
crew service, CelesTrak elements, map tiles, NASA's streams) ever
comes over the wire, and that happens when the program runs.

Run:  python3 install.py [target-folder]
"""

import hashlib
import json
import os
import shutil
import sys
import time

FILES = [
    "captain_ricks_iss_monitors.py",
    "updater.py",
    "make_update_package.py",
    "install.py",
    "uninstall.py",
    "iss-monitors-panel.html",
    "captain-rick-in-the-chair-small.jpg",
    "README.txt",
    "LICENSE.txt",
    "DRIVERS.txt",
    "LISTING.txt",
    "BUILD-NOTES.txt",
    "updates/index.json",
    "updates/shelf.json",
    "updates/incoming/README.txt",
    "updates/refused/README.txt",
    "addon/iss-display.html",
    "addon/captain-rick-in-the-chair-small.jpg",
    "addon/ADDON-README.txt",
]

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST_NAME = ".iss-monitors-manifest.json"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/CaptainRicksISSMonitors")
    target = os.path.abspath(target)
    placed = []
    for rel in FILES:
        src = os.path.join(HERE, rel)
        dst = os.path.join(target, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        if sha256_file(src) != sha256_file(dst):
            print(f"REFUSED: {rel} failed its checksum after copying — install stopped.")
            return 1
        placed.append(rel)
    manifest = {"program": "captain-ricks-iss-monitors",
                "installed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "target": target, "files": placed}
    with open(os.path.join(target, MANIFEST_NAME), "w") as f:
        json.dump(manifest, f, indent=2)
    with open(os.path.join(target, "INSTALL-REPORT.txt"), "w") as f:
        f.write("CAPTAIN RICK'S ISS MONITORS — INSTALL REPORT\n")
        f.write(f"Installed to: {target}\n")
        f.write(f"Files placed and checksum-verified: {len(placed)}\n")
        for rel in placed:
            f.write(f"  {rel}\n")
        f.write("Uninstall: run uninstall.py in this folder — it removes\nexactly the files named in the install record.\n")
    print(f"Installed {len(placed)} files to {target} — every file checksum-verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
