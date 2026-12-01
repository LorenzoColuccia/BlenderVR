import ast
import io
import os
import sys
import tokenize
import tomllib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MAX_LINES = 200
CORE_FORBIDDEN = {"bpy", "mathutils", "gpu", "blf", "bmesh", "gpu_extras", "bpy_extras"}
FORBIDDEN_CALLS = ("ops.ed.undo(", "ops.ed.redo(", "ops.ed.undo_history(")


def python_files():
    for folder in ("vrmodeler", "tests", "tools"):
        for base, dirs, files in os.walk(os.path.join(ROOT, folder)):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for name in files:
                if name.endswith(".py"):
                    yield os.path.join(base, name)


def imported(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.module.split(".")[0]


def check_file(path):
    rel = os.path.relpath(path, ROOT)
    with open(path, "rb") as f:
        raw = f.read()
    problems = []
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError:
        return [f"{rel}: not ASCII"]
    if "\r" in text or "\t" in text:
        problems.append(f"{rel}: CR or tab characters")
    lines = text.count("\n")
    if lines > MAX_LINES:
        problems.append(f"{rel}: {lines} lines (max {MAX_LINES})")
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.COMMENT:
            problems.append(f"{rel}:{tok.start[0]}: comment")
    if rel.startswith("vrmodeler"):
        for call in FORBIDDEN_CALLS:
            if call in text:
                problems.append(f"{rel}: {call} crashes Blender when run from a timer (D12)")
    tree = ast.parse(text)
    if rel.startswith(os.path.join("vrmodeler", "core")):
        for name in imported(tree):
            if name in CORE_FORBIDDEN:
                problems.append(f"{rel}: core must not import {name}")
    return problems


def check_version():
    with open(os.path.join(ROOT, "vrmodeler", "blender_manifest.toml"), "rb") as f:
        manifest = tomllib.load(f)
    sys.path.insert(0, ROOT)
    from vrmodeler.core.version import VERSION
    if manifest["version"] != VERSION:
        return [f"manifest version {manifest['version']} != core version {VERSION}"]
    return []


def main():
    problems = check_version()
    count = 0
    for path in python_files():
        count += 1
        problems.extend(check_file(path))
    for line in problems:
        print(line)
    print(f"checked {count} files, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
