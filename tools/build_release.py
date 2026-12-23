#!/usr/bin/env python3
"""Build a PencilDeck release.

Makes, in the site folder:
  pencildeck-<version>.zip          the Blender extension (built and checked by Blender itself)
  index.json                        the update list Blender reads (every version in the folder)
  index.html                        the install page (from tools/site_template.html)
  PencilDeck-Float-<version>.exe    PencilDeck Float for Windows, when the Ahk2Exe compiler is found
  PencilDeck-Float-<version>.ahk    the same panel as a script, for people who have AutoHotkey v2
  images/                           pictures for the install page

Run it with any Python 3.11 or newer (Blender's own Python works too):

    python tools/build_release.py --blender "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"

Options: --site DIR (default dist/site), --ahk2exe PATH, --ahk-base PATH, --force (rebuild a version
that is already in the site folder). Publishing = copying the site folder to the gh-pages branch;
see RELEASING.md.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "extension"
FLOAT = ROOT / "float"
IMAGES = ROOT / "docs" / "images"
TEMPLATE = ROOT / "tools" / "site_template.html"
SITE_URL = "https://theankitghotala.github.io/pencildeck/"

AHK2EXE_PLACES = (  # where AutoHotkey puts its compiler, and a copy next to this repository
    r"C:\Program Files\AutoHotkey\Compiler\Ahk2Exe.exe",
    str(ROOT / "tools" / "ahk2exe" / "Ahk2Exe.exe"),
)
AHK_BASE_PLACES = (r"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe",)


def fail(msg):
    sys.exit("build_release: " + msg)


def run(*cmd):
    print(">", " ".join(f'"{c}"' if " " in str(c) else str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    if out:
        print(out, flush=True)
    if r.returncode != 0:
        fail("that step failed (exit code %d)" % r.returncode)


def first_existing(*paths):
    for p in paths:
        if p and Path(p).is_file():
            return Path(p)
    return None


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--blender", default=os.environ.get("BLENDER", "blender"), help="Blender 5.2 or newer")
    ap.add_argument("--site", default=str(ROOT / "dist" / "site"), help="the site folder (keeps every version)")
    ap.add_argument("--ahk2exe", default=os.environ.get("AHK2EXE", ""), help="AutoHotkey's compiler, Ahk2Exe.exe")
    ap.add_argument("--ahk-base", default=os.environ.get("AHK_BASE", ""), help="AutoHotkey v2's AutoHotkey64.exe")
    ap.add_argument("--force", action="store_true", help="rebuild a version that is already in the site folder")
    a = ap.parse_args()

    manifest = tomllib.loads((EXT / "blender_manifest.toml").read_text("utf-8"))
    ext_id, version = manifest["id"], manifest["version"]
    site = Path(a.site)
    site.mkdir(parents=True, exist_ok=True)
    zip_name = f"{ext_id}-{version}.zip"
    if (site / zip_name).exists() and not a.force:
        fail(f"{zip_name} is already in {site}. Raise the version in extension/blender_manifest.toml "
             "(and CHANGELOG.md) first, or use --force to rebuild it.")

    # 1. the extension, checked and packed by Blender itself (it leaves out __pycache__ and the like)
    run(a.blender, "--factory-startup", "--command", "extension", "validate", EXT)
    run(a.blender, "--factory-startup", "--command", "extension", "build", "--source-dir", EXT, "--output-dir", site)
    if not (site / zip_name).exists():
        fail(f"Blender didn't make {zip_name}")

    # 2. PencilDeck Float: the script always, the .exe when the compiler is here (Windows only)
    float_ahk = FLOAT / "PencilDeck Float.ahk"
    float_text = float_ahk.read_text("utf-8")
    if f";@Ahk2Exe-SetVersion {version}" not in float_text or f"PencilDeck Float {version} " not in float_text:
        fail(f"PencilDeck Float.ahk should say version {version} too (its first comment and ;@Ahk2Exe-SetVersion)")
    float_ico = FLOAT / "PencilDeck Float.ico"
    ahk_name, exe_name = f"PencilDeck-Float-{version}.ahk", f"PencilDeck-Float-{version}.exe"
    shutil.copy2(float_ahk, site / ahk_name)
    ahk2exe = first_existing(a.ahk2exe, *AHK2EXE_PLACES)
    base = first_existing(a.ahk_base, *AHK_BASE_PLACES)
    exe_built = False
    if ahk2exe and base:
        run(ahk2exe, "/in", float_ahk, "/out", site / exe_name, "/icon", float_ico, "/base", base, "/silent", "verbose")
        exe_built = (site / exe_name).exists()
        if not exe_built:
            fail("Ahk2Exe didn't make " + exe_name)
    else:
        print("Ahk2Exe or AutoHotkey v2 not found: no .exe this time (the .ahk is there)")

    # 3. pictures for the install page
    if IMAGES.is_dir():
        shutil.copytree(IMAGES, site / "images", dirs_exist_ok=True)

    # 4. the update list (every zip in the folder) and the install page
    run(a.blender, "--factory-startup", "--command", "extension", "server-generate",
        "--repo-dir", site, "--html", "--html-template", TEMPLATE)
    page = (site / "index.html").read_text("utf-8")
    exe_link = (f'<a class="button" href="./{exe_name}">PencilDeck Float {version} for Windows (.exe)</a>'
                if exe_built or (site / exe_name).exists() else "")
    for key, value in {
        "@@VERSION@@": version,
        "@@ZIP@@": zip_name,
        "@@BLENDER_MIN@@": manifest["blender_version_min"],
        "@@REPO_URL@@": SITE_URL + "index.json",
        "@@FLOAT_EXE_LINK@@": exe_link,
        "@@FLOAT_AHK@@": ahk_name,
    }.items():
        page = page.replace(key, value)
    (site / "index.html").write_text(page, "utf-8")

    print("\nRelease %s is in %s" % (version, site))
    for name in (zip_name, exe_name, ahk_name, "index.json", "index.html"):
        p = site / name
        if p.exists():
            print("  %-34s %9d bytes  sha256 %s" % (name, p.stat().st_size, sha256(p)))
    print("\nNext: test it, then publish the site folder to the gh-pages branch (RELEASING.md).")


if __name__ == "__main__":
    main()
