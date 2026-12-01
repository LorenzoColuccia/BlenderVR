import glob
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SOURCE = os.path.join(ROOT, "vrmodeler")


def blender_ext():
    found = os.environ.get("BLENDER_EXT", "")
    if found:
        return found
    import bpy
    base = os.path.dirname(os.path.dirname(os.path.dirname(bpy.__file__)))
    matches = glob.glob(os.path.join(base, "addons_core", "bl_pkg", "cli", "blender_ext.py"))
    if not matches:
        raise SystemExit("blender_ext.py not found: set BLENDER_EXT")
    return matches[0]


def build(output_dir):
    os.makedirs(output_dir, exist_ok=True)
    cli = blender_ext()
    subprocess.run([sys.executable, cli, "build", "--source-dir", SOURCE,
                    "--output-dir", output_dir], check=True, timeout=120,
                   capture_output=True, text=True)
    zips = sorted(glob.glob(os.path.join(output_dir, "vrmodeler-*.zip")), key=os.path.getmtime)
    subprocess.run([sys.executable, cli, "validate", zips[-1]], check=True, timeout=120,
                   capture_output=True, text=True)
    return zips[-1]


if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dist")))
