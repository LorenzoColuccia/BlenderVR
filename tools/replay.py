import argparse
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

USAGE = """Replay a VR Modeler recording without a headset.
  python tools/replay.py RECORDING [--blend FILE]        (with the bpy module)
  blender -b FILE --python tools/replay.py -- RECORDING  (with Blender)"""


def parse(argv):
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    parser = argparse.ArgumentParser(description=USAGE,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("recording")
    parser.add_argument("--blend", default="")
    parser.add_argument("--no-restore", action="store_true")
    return parser.parse_args(argv)


def main(argv):
    args = parse(argv)
    import bpy
    from vrmodeler.blender.scene import BlenderScene
    from vrmodeler.core import recording, replay
    if args.blend:
        bpy.ops.wm.open_mainfile(filepath=args.blend)
    rec = recording.read(args.recording)
    scene = BlenderScene()
    missing = [] if args.no_restore else scene.restore(rec.header.get("scene", []))
    session = replay.run(rec, scene)
    moved = sorted({c["params"]["name"] for c in session.commands.history
                    if "name" in c["params"]})
    header = {k: v for k, v in rec.header.items() if k != "scene"}
    out = {
        "recording": {**header, "frames": len(rec.frames), "truncated": rec.truncated,
                      "errors": len(rec.errors), "commands": len(rec.commands),
                      "notes": [n for n in rec.notes if n["k"] != "summary"]},
        "recorded_performance": replay.recorded_stats(rec),
        "replay": replay.summary(session),
        "missing_objects": missing,
        "final_poses": {name: scene.get_pose(name) for name in moved
                        if name in bpy.data.objects},
        "recorded_errors": [e["text"].strip().splitlines()[-1] for e in rec.errors][:10],
    }
    print(json.dumps(out, indent=2, default=str))
    return 0 if session.errors == 0 else 1


if __name__ == "__main__":
    code = main(sys.argv[1:])
    if "--" not in sys.argv:
        sys.exit(code)
