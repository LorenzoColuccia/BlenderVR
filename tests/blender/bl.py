import os
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
RECORDINGS = tempfile.mkdtemp(prefix="vrm-rec-")
os.environ["VRMODELER_RECORDINGS"] = RECORDINGS

import bpy

import vrmodeler
from vrmodeler.core import mathx
from vrmodeler.core.inputs import Hand


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.0, 0.0))
    cube = bpy.context.active_object
    cube.name = "Box"
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(4.0, 0.0, 0.0))
    bpy.context.active_object.name = "Ball"
    bpy.context.view_layer.update()
    return cube


def location(name):
    return tuple(bpy.data.objects[name].matrix_world.translation)


def hand(loc, forward=(0.0, 1.0, 0.0), squeeze=0.0):
    pose = (tuple(loc), mathx.q_look(forward))
    return Hand(grip=pose, aim=pose, squeeze=squeeze, active=True)


def recordings():
    return sorted(os.path.join(RECORDINGS, f) for f in os.listdir(RECORDINGS))


def register():
    vrmodeler.register()


def unregister():
    vrmodeler.unregister()
