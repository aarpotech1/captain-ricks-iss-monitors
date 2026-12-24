"""CAPTAIN RICK'S ISS MONITORS — the house uninstaller.

Reads the install record (.iss-monitors-manifest.json) written by
install.py and removes exactly the files that record names, then
the record itself and the install report. Anything else in the
folder — anything the owner put there — is left standing and named
in the output. If the record is missing, nothing is removed.

Run:  python3 uninstall.py
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST_NAME = ".iss-monitors-manifest.json"


def main():
    mpath = os.path.join(HERE, MANIFEST_NAME)
    if not os.path.exists(mpath):
        print("No install record here — nothing removed.")
        return 1
    with open(mpath) as f:
        manifest = json.load(f)
    removed = []
    for rel in manifest.get("files", []):
        p = os.path.join(HERE, rel)
        if os.path.exists(p):
            os.remove(p)
            removed.append(rel)
    for extra in (MANIFEST_NAME, "INSTALL-REPORT.txt"):
        p = os.path.join(HERE, extra)
        if os.path.exists(p):
            os.remove(p)
            removed.append(extra)
    # clear now-empty directories the installer made
    for sub in ("updates/incoming", "updates/refused", "updates", "addon"):
        d = os.path.join(HERE, sub)
        if os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d)
    left = sorted(os.listdir(HERE))
    print(f"Removed {len(removed)} files (the install record's list).")
    if left:
        print("Left standing (not the installer's to remove): " + ", ".join(left))
    return 0


if __name__ == "__main__":
    sys.exit(main())
