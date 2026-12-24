"""CAPTAIN RICK'S ISS MONITORS — the house updater.

The update-package system, the fleet-usable form (the same mechanism
as the Tricorder's Update 1.1): every update ships as its OWN package;
packages wait on the update shelf; this updater checks the house
(aarpotech1 GitHub) for new packages, downloads them in order,
verifies every file's SHA-256 checksum, applies them AUTOMATICALLY,
purges the staging shelf, and prints a plain report of what applied
and when. A package whose checksums do not match is REFUSED — moved
to updates/refused/, never applied.

Updates are free (the Captain's law: updates are given away).

House index: updates/index.json in the program's private repo,
aarpotech1/captain-ricks-iss-monitors. On the Captain's own
machines the house token (~/.ghdevice/token) opens the private
shelf; anywhere else the updater says so plainly and still applies
any packages waiting in updates/incoming/.

Run:  python3 updater.py            (check the house + apply)
      python3 updater.py --report   (print the shelf, change nothing)
"""

import hashlib
import json
import os
import shutil
import sys
import time
import urllib.request
import zipfile

PROGRAM = "captain-ricks-iss-monitors"
HOUSE_INDEX_URL = ("https://raw.githubusercontent.com/aarpotech1/"
                   "captain-ricks-iss-monitors/main/updates/index.json")
HOUSE_RAW = ("https://raw.githubusercontent.com/aarpotech1/"
             "captain-ricks-iss-monitors/main/")

HERE = os.path.dirname(os.path.abspath(__file__))
UPDATES = os.path.join(HERE, "updates")
INCOMING = os.path.join(UPDATES, "incoming")
STAGING = os.path.join(UPDATES, "staging")
REFUSED = os.path.join(UPDATES, "refused")
SHELF_PATH = os.path.join(UPDATES, "shelf.json")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_shelf():
    try:
        with open(SHELF_PATH) as fh:
            shelf = json.load(fh)
        if isinstance(shelf, dict) and isinstance(shelf.get("applied"), list):
            return shelf
    except Exception:
        pass
    return {"program": PROGRAM, "applied": []}


def save_shelf(shelf):
    with open(SHELF_PATH, "w") as fh:
        json.dump(shelf, fh, indent=2)
        fh.write("\n")


def house_token():
    """The house token, when this machine carries one (the Captain's
    own machines). Never printed, never logged."""
    try:
        with open(os.path.expanduser("~/.ghdevice/token")) as fh:
            return fh.read().strip()
    except Exception:
        return None


def house_fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "AARPOTECH-SeismicDetector-Updater/1.0"})
    token = house_token()
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def check_house(applied_numbers, log):
    """Download any house packages not yet applied into incoming/.
    Returns the count downloaded. Says plainly when the house shelf
    cannot be read (private repo, no house token on this machine)."""
    try:
        raw = house_fetch(HOUSE_INDEX_URL)
        index = json.loads(raw.decode("utf-8"))
    except Exception as ex:
        log.append(f"HOUSE: the house index could not be read ({ex}). "
                   "On a machine without the house sign-in the private shelf stays shut — "
                   "packages placed in updates/incoming/ still apply below.")
        return 0
    wanted = []
    for entry in index.get("packages", []):
        num = entry.get("package")
        if num is not None and num not in applied_numbers:
            wanted.append(entry)
    wanted.sort(key=lambda e: e["package"])
    got = 0
    for entry in wanted:
        name = entry.get("file")
        if not name:
            continue
        dest = os.path.join(INCOMING, name)
        if os.path.exists(dest):
            continue
        try:
            data = house_fetch(HOUSE_RAW + "updates/packages/" + name)
        except Exception as ex:
            log.append(f"HOUSE: package {entry.get('package')} could not be downloaded ({ex}).")
            continue
        want_sha = entry.get("sha256")
        if want_sha and sha256_bytes(data) != want_sha:
            log.append(f"HOUSE: package {entry.get('package')} downloaded but its checksum "
                       "does not match the house index — NOT taken in.")
            continue
        with open(dest, "wb") as fh:
            fh.write(data)
        got += 1
        log.append(f"HOUSE: package {entry['package']} ({name}) downloaded to the shelf.")
    if not wanted:
        log.append("HOUSE: the shelf is up to date — no new packages at the house.")
    return got


def package_number(path):
    try:
        with zipfile.ZipFile(path) as zf:
            manifest = json.loads(zf.read("update-manifest.json").decode("utf-8"))
        return manifest.get("package"), manifest
    except Exception:
        return None, None


def apply_package(path, shelf, log):
    """Verify one package in staging and apply it. Returns True when
    applied. Any failure: refuse — staging purged, package moved to
    refused/, nothing lands."""
    num, manifest = package_number(path)
    base = os.path.basename(path)
    if manifest is None:
        shutil.move(path, os.path.join(REFUSED, base))
        log.append(f"REFUSED {base}: no readable update-manifest.json inside — not applied.")
        return False
    if manifest.get("program") != PROGRAM:
        shutil.move(path, os.path.join(REFUSED, base))
        log.append(f"REFUSED {base}: built for '{manifest.get('program')}', not {PROGRAM} — not applied.")
        return False
    if num in [a.get("package") for a in shelf["applied"]]:
        os.remove(path)
        log.append(f"SKIPPED package {num} ({base}): already on the shelf — duplicate removed.")
        return False
    # Stage it, then verify EVERY payload file against the manifest.
    if os.path.isdir(STAGING):
        shutil.rmtree(STAGING)
    os.makedirs(STAGING)
    try:
        with zipfile.ZipFile(path) as zf:
            zf.extractall(STAGING)
        files = manifest.get("files", [])
        for entry in files:
            staged = os.path.join(STAGING, entry["path"])
            if not os.path.isfile(staged):
                raise ValueError(f"payload file missing: {entry['path']}")
            if sha256_file(staged) != entry["sha256"]:
                raise ValueError(f"checksum mismatch: {entry['path']}")
    except Exception as ex:
        shutil.rmtree(STAGING, ignore_errors=True)
        shutil.move(path, os.path.join(REFUSED, base))
        log.append(f"REFUSED package {num} ({base}): {ex} — not applied.")
        return False
    # Verified — land every file at its place in the program.
    for entry in files:
        src = os.path.join(STAGING, entry["path"])
        dst = os.path.join(HERE, entry["path"])
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    shutil.rmtree(STAGING, ignore_errors=True)
    record = {
        "package": num,
        "name": manifest.get("name", ""),
        "file": base,
        "sha256": sha256_file(path),
        "files": len(files),
        "applied_at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
    }
    shelf["applied"].append(record)
    save_shelf(shelf)
    os.remove(path)
    log.append(f"APPLIED package {num} — {record['name']} — {len(files)} file(s) landed, "
               f"checksum-verified, {record['applied_at']}.")
    return True


def run(report_only=False):
    log = []
    shelf = load_shelf()
    applied_numbers = [a.get("package") for a in shelf["applied"]]
    if report_only:
        log.append(f"SHELF: {len(shelf['applied'])} update package(s) applied to this copy.")
        for a in shelf["applied"]:
            log.append(f"  package {a['package']} — {a['name']} — applied {a['applied_at']}")
        return log
    os.makedirs(INCOMING, exist_ok=True)
    os.makedirs(REFUSED, exist_ok=True)
    check_house(applied_numbers, log)
    waiting = []
    for name in sorted(os.listdir(INCOMING)):
        if name.endswith(".zip"):
            num, _ = package_number(os.path.join(INCOMING, name))
            waiting.append((num if num is not None else 10 ** 9, name))
    waiting.sort()
    applied_now = 0
    for _, name in waiting:
        if apply_package(os.path.join(INCOMING, name), shelf, log):
            applied_now += 1
    if os.path.isdir(STAGING):
        shutil.rmtree(STAGING, ignore_errors=True)
    log.append(f"UPDATE RUN COMPLETE: {applied_now} package(s) applied this run; "
               f"{len(shelf['applied'])} on the shelf in all. Updates are free.")
    return log


if __name__ == "__main__":
    for line in run(report_only="--report" in sys.argv[1:]):
        print(line)
