"""CAPTAIN RICK'S ISS MONITORS — update package maker (house side).

Builds ONE update package in the house form: a zip carrying the
payload files at their program-relative paths plus an
update-manifest.json that names the program, the package number,
and the SHA-256 checksum of every payload file. updater.py verifies
those checksums before anything lands; a package that does not
verify is refused whole.

Usage:
  python3 make_update_package.py <number> <name> <payload-dir> <out-zip>

<payload-dir> holds the payload files laid out at their
program-relative paths (e.g. payload/VERSION.txt lands as
VERSION.txt in the program folder). Packages are numbered in the
order they apply; numbers are never reused.
"""

import hashlib
import json
import os
import sys
import time
import zipfile

PROGRAM = "captain-ricks-iss-monitors"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv):
    if len(argv) != 5:
        print(__doc__)
        return 2
    number = int(argv[1])
    name = argv[2]
    payload_dir = argv[3]
    out_zip = argv[4]
    files = []
    for root, _dirs, names in os.walk(payload_dir):
        for n in sorted(names):
            full = os.path.join(root, n)
            rel = os.path.relpath(full, payload_dir)
            files.append({"path": rel.replace(os.sep, "/"), "sha256": sha256_file(full)})
    files.sort(key=lambda e: e["path"])
    manifest = {
        "program": PROGRAM,
        "package": number,
        "name": name,
        "issued": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
        "files": files,
    }
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("update-manifest.json", json.dumps(manifest, indent=2) + "\n")
        for entry in files:
            zf.write(os.path.join(payload_dir, entry["path"]), entry["path"])
    print(f"package {number} — {name} — {len(files)} file(s) -> {out_zip}")
    print(f"package sha256: {sha256_file(out_zip)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
