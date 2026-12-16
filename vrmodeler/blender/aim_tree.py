import numpy as np

CHUNK = 128
BATCH = 4
BITS = 10
LEVELS = (1 << BITS) - 1
TINY = 1e-12
SLACK = 1e-7


def spread(values):
    values = (values | (values << 16)) & 0x030000FF
    values = (values | (values << 8)) & 0x0300F00F
    values = (values | (values << 4)) & 0x030C30C3
    return (values | (values << 2)) & 0x09249249


def morton_order(centers):
    low = centers.min(axis=0)
    span = max(float((centers.max(axis=0) - low).max()), TINY)
    cells = np.minimum(((centers - low) * (LEVELS / span)).astype(np.uint32), LEVELS)
    keys = spread(cells[:, 0]) | (spread(cells[:, 1]) << 1) | (spread(cells[:, 2]) << 2)
    return np.argsort(keys)


def centers_of(positions, triangles):
    total = np.take(positions, triangles[:, 0], axis=0)
    total += np.take(positions, triangles[:, 1], axis=0)
    total += np.take(positions, triangles[:, 2], axis=0)
    return total


def on_segments(point, first, second):
    edge = second - first
    along = np.einsum("ij,ij->i", point - first, edge) / np.maximum(
        np.einsum("ij,ij->i", edge, edge), TINY)
    return first + edge * np.clip(along, 0.0, 1.0)[:, None]


def on_planes(point, first, second, third):
    normal = np.cross(second - first, third - first)
    size = np.einsum("ij,ij->i", normal, normal)
    flat = size > TINY
    height = np.einsum("ij,ij->i", point - first, normal) / np.where(flat, size, 1.0)
    foot = point - normal * height[:, None]
    inside = flat
    for a, b in ((first, second), (second, third), (third, first)):
        inside = inside & (np.einsum("ij,ij->i", np.cross(b - a, foot - a), normal) >= -SLACK * size)
    return foot, inside


def closest_points(point, corners):
    first, second, third = corners[:, 0], corners[:, 1], corners[:, 2]
    foot, inside = on_planes(point, first, second, third)
    found = [on_segments(point, first, second), on_segments(point, second, third),
             on_segments(point, third, first), foot]
    gaps = [np.einsum("ij,ij->i", c - point, c - point) for c in found]
    gaps[3] = np.where(inside, gaps[3], np.inf)
    pick = np.argmin(np.stack(gaps), axis=0)
    return np.choose(pick[:, None], found)


class AimTree:
    def __init__(self):
        self.reset()

    def reset(self):
        self.triangles = np.empty((0, 3), dtype=np.int32)
        self.corner_index = ()
        self.positions = np.empty((0, 3), dtype=np.float32)
        self.starts = np.empty(0, dtype=np.intp)
        self.low = self.high = np.empty((0, 3), dtype=np.float32)

    def build(self, positions, triangles):
        if len(triangles) == 0:
            self.reset()
            return
        self.triangles = triangles[morton_order(centers_of(positions, triangles))]
        self.corner_index = tuple(np.ascontiguousarray(self.triangles[:, i]) for i in range(3))
        self.starts = np.arange(0, len(triangles), CHUNK)
        self.fit(positions)

    def fit(self, positions):
        if len(self.triangles) == 0:
            return
        low, high = [], []
        first, second, third = self.corner_index
        for axis in range(3):
            column = np.ascontiguousarray(positions[:, axis])
            a, b, c = column[first], column[second], column[third]
            low.append(np.minimum.reduceat(np.minimum(np.minimum(a, b), c), self.starts))
            high.append(np.maximum.reduceat(np.maximum(np.maximum(a, b), c), self.starts))
        self.low, self.high = np.stack(low, axis=1), np.stack(high, axis=1)
        self.positions = positions

    def cast(self, origin, direction):
        if len(self.triangles) == 0:
            return None
        start = np.asarray(origin, dtype=np.float64)
        heading = np.asarray(direction, dtype=np.float64)
        heading = np.where(np.abs(heading) < TINY, TINY, heading)
        inverse = 1.0 / heading
        first = (self.low - start) * inverse
        second = (self.high - start) * inverse
        near = np.minimum(first, second).max(axis=1)
        far = np.maximum(first, second).min(axis=1)
        reach = np.flatnonzero(far + SLACK >= np.maximum(near, 0.0))
        reach = reach[np.argsort(near[reach])]
        best = None
        for index in range(0, len(reach), BATCH):
            batch = reach[index:index + BATCH]
            if best is not None and near[batch[0]] > best[0]:
                break
            found = self.nearest(batch, start, heading)
            if found is not None and (best is None or found[0] < best[0]):
                best = found
        if best is None:
            return None
        return best[0], self.normal(best[1])

    def closest(self, point, radius):
        if len(self.triangles) == 0:
            return None
        center = np.asarray(point, dtype=np.float64)
        gap = np.maximum(np.maximum(self.low - center, center - self.high), 0.0)
        near = np.einsum("ij,ij->i", gap, gap)
        reach = np.flatnonzero(near <= radius * radius)
        reach = reach[np.argsort(near[reach])]
        best = None
        for index in range(0, len(reach), BATCH * 2):
            batch = reach[index:index + BATCH * 2]
            if best is not None and near[batch[0]] >= best[0]:
                break
            found = self.nearest_point(batch, center)
            if found is not None and (best is None or found[0] < best[0]):
                best = found
        if best is None or best[0] > radius * radius:
            return None
        return best[2], self.normal(best[1]), best[0] ** 0.5

    def nearest_point(self, chunks, center):
        rows = (chunks[:, None] * CHUNK + np.arange(CHUNK)).ravel()
        rows = rows[rows < len(self.triangles)]
        points = closest_points(center, self.corners(rows))
        offsets = points - center
        gaps = np.einsum("ij,ij->i", offsets, offsets)
        row = int(gaps.argmin())
        return float(gaps[row]), int(rows[row]), tuple(float(v) for v in points[row])

    def corners(self, rows):
        return np.take(self.positions, self.triangles[rows], axis=0).astype(np.float64)

    def nearest(self, chunks, start, heading):
        rows = (chunks[:, None] * CHUNK + np.arange(CHUNK)).ravel()
        rows = rows[rows < len(self.triangles)]
        corners = self.corners(rows)
        base = corners[:, 0]
        edge_a = corners[:, 1] - base
        edge_b = corners[:, 2] - base
        side = np.cross(heading, edge_b)
        det = np.einsum("ij,ij->i", edge_a, side)
        valid = np.abs(det) > TINY
        scale = np.where(valid, 1.0 / np.where(valid, det, 1.0), 0.0)
        offset = start - base
        u = np.einsum("ij,ij->i", offset, side) * scale
        up = np.cross(offset, edge_a)
        v = (up @ heading) * scale
        t = np.einsum("ij,ij->i", edge_b, up) * scale
        hit = valid & (u >= -SLACK) & (v >= -SLACK) & (u + v <= 1.0 + SLACK) & (t > 0.0)
        if not hit.any():
            return None
        times = np.where(hit, t, np.inf)
        row = int(times.argmin())
        return float(times[row]), int(rows[row])

    def normal(self, row):
        corners = self.corners([row])[0]
        vector = np.cross(corners[1] - corners[0], corners[2] - corners[0])
        length = float(np.linalg.norm(vector))
        return (0.0, 0.0, 1.0) if length < TINY else tuple(vector / length)
