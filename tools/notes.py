import os
import sys
import tomllib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def version():
    with open(os.path.join(ROOT, "vrmodeler", "blender_manifest.toml"), "rb") as f:
        return tomllib.load(f)["version"]


def section(text, wanted):
    lines = []
    inside = False
    for line in text.splitlines():
        if line.startswith("## "):
            if inside:
                break
            inside = line[3:].strip() == wanted
            continue
        if inside:
            lines.append(line)
    if not inside and not lines:
        raise SystemExit(f"no changelog section for {wanted}")
    return "\n".join(lines).strip() + "\n"


def main(argv):
    wanted = argv[0] if argv else version()
    with open(os.path.join(ROOT, "docs", "CHANGELOG.md"), encoding="utf-8") as f:
        sys.stdout.write(section(f.read(), wanted))


if __name__ == "__main__":
    main(sys.argv[1:])
