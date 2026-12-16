from . import clay_ops, shape_ops, steps
from .scene_modeling import changed


class ClayScene:
    def clay_create(self, shape, radius, uniform):
        done, text, count = clay_ops.create(shape, radius)
        if not done:
            return done, text, count
        count += self.switch_mode("SCULPT")
        changed()
        if self.current_mode() != "SCULPT":
            return True, "Clay created. Open Sculpt Mode to keep working", count
        if uniform:
            fixed, text = clay_ops.remesh()
            count += 1 if fixed else 0
            changed()
        return True, text, count

    def clay_remesh(self):
        result = clay_ops.remesh()
        changed()
        return result

    def shape_stamp(self, shape, sign):
        done, text, _ = shape_ops.apply(shape, sign, undo=False)
        changed()
        return done, text

    def clay_commit(self):
        return 1 if steps.push("Clay") else 0
