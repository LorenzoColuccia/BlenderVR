import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build

CHILD = r'''
import json, os, sys
import bpy
zip_path = sys.argv[1]
bpy.ops.extensions.package_install_files(filepath=zip_path, repo="user_default", enable_on_install=True)
key = "bl_ext.user_default.vrmodeler"
mod = sys.modules[key]
paths = sys.modules[key + ".blender.paths"]
runtime = sys.modules[key + ".blender.runtime"]
sources = sys.modules[key + ".blender.sources"]
current = runtime.start(sources.SimSource(), record=paths.record_enabled())
current.tick()
runtime.stop("done")
print("RESULT " + json.dumps({
    "enabled": key in bpy.context.preferences.addons,
    "root": paths.ROOT,
    "recordings": paths.recordings_dir(),
    "recorded": os.path.exists(current.path),
    "errors": current.session.errors,
}))
'''


class InstallTests(unittest.TestCase):
    def test_zip_installs_as_extension_and_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = build.build(tmp)
            env = dict(os.environ)
            env.pop("VRMODELER_RECORDINGS", None)
            env["BLENDER_USER_RESOURCES"] = os.path.join(tmp, "user")
            out = subprocess.run([sys.executable, "-c", CHILD, zip_path], env=env,
                                 capture_output=True, text=True, timeout=240)
            lines = [l for l in out.stdout.splitlines() if l.startswith("RESULT ")]
            self.assertTrue(lines, out.stdout + out.stderr)
            result = json.loads(lines[-1][len("RESULT "):])
        self.assertTrue(result["enabled"])
        self.assertEqual(result["root"], "bl_ext.user_default.vrmodeler")
        self.assertTrue(result["recordings"].startswith(os.path.join(tmp, "user")))
        self.assertTrue(result["recorded"])
        self.assertEqual(result["errors"], 0)


if __name__ == "__main__":
    unittest.main()
