import time

from . import clay_flow, mathx, shapes

END_FRACTION = 0.2
FLOW_PULSE = 0.12


class StrokeMixin:
    def grow(self, stroke, tip, now):
        volume, flow = stroke["volume"], stroke["flow"]
        ghost = self.ghost[stroke["side"]]
        stroke["right"], stroke["up"] = ghost["right"], ghost["up"]
        volume.grow(tip, stroke["right"], stroke["up"])
        if volume.full():
            self.land(stroke)
            stroke["volume"] = volume = self.scene.clay_volume(
                stroke["kind"], stroke["radius"], stroke["right"], stroke["up"], stroke["sign"], self.cell())
            if volume is None:
                return
            volume.grow(tip, stroke["right"], stroke["up"])
        volume.pump(tip)
        if mathx.distance(tip, stroke["points"][-1]) >= stroke["spacing"]:
            stroke["points"] = [tip]
            stroke["total"] += 1
        if now - flow.last >= clay_flow.INTERVAL:
            flow.last = now
            self.pulse(stroke["side"], FLOW_PULSE)

    def land(self, stroke):
        volume, stroke["volume"] = stroke["volume"], None
        if volume is None:
            return
        volume.release()
        if volume.empty():
            return
        volume.settle()
        if volume.solid:
            stroke["solid"] = True
            done, text = volume.finish()
        else:
            done, text = self.stamp(volume.shape(), stroke)
        stroke["flow"].record(stroke["flow"].last, 0.0, done, text)

    def reach(self, stroke):
        tip = self.ghost[stroke["side"]]["tip"]
        if mathx.distance(tip, stroke["points"][-1]) > END_FRACTION * stroke["spacing"]:
            stroke["points"].append(tip)
            stroke["total"] += 1

    def deposit(self, stroke, now):
        shape = shapes.build(stroke["kind"], stroke["points"], stroke["right"], stroke["up"],
                             stroke["radius"])
        flow = stroke["flow"]
        began = time.perf_counter()
        done, text = self.stamp(shape, stroke)
        flow.record(now, time.perf_counter() - began, done, text)
        stroke["points"] = stroke["points"][-1:]
        if done:
            self.pulse(stroke["side"], FLOW_PULSE)

    def stamp(self, shape, stroke):
        if self.scene.sculpt_target() is not None:
            return self.scene.shape_stamp(shape, stroke["sign"])
        flow = stroke["flow"]
        if flow.applied:
            return False, "Open Sculpt Mode to keep working"
        done, text, steps = self.scene.clay_create(shape, stroke["radius"], False)
        flow.steps += steps
        if done:
            self.tools.enter_clay()
            if self.scene.sculpt_target() is None:
                flow.stop(text)
        return done, text
