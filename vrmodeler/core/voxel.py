from . import mathx
from .overlay import box_lines

RADIUS = 2
LATTICE_WIDTH = 1.5
CELL_WIDTH = 3.0
COLORS = {"lattice": (0.35, 0.9, 1.0, 0.7), "cell": (1.0, 0.95, 0.45, 1.0)}
CORNERS = ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))


def length_text(meters):
    if meters < 0.01:
        return f"{meters * 1000.0:.1f} mm"
    return f"{meters * 100.0:.1f} cm"


def faces_text(count):
    if count < 1000.0:
        return f"{count:.0f}"
    if count < 10000.0:
        return f"{count / 1000.0:.1f}k"
    if count < 1000000.0:
        return f"{count / 1000.0:.0f}k"
    return f"{count / 1000000.0:.1f}M"


def label(voxel, faces):
    text = f"Voxel {length_text(voxel)}"
    return text if faces is None else f"{text}  ~{faces_text(faces)} faces"


def grid_index(grid, point):
    offset = mathx.sub(point, grid["origin"])
    return tuple(round(mathx.dot(offset, edge) / max(mathx.dot(edge, edge), 1e-18))
                 for edge in grid["cell"])


def corner(grid, index):
    point = grid["origin"]
    for edge, value in zip(grid["cell"], index):
        point = mathx.add(point, mathx.mul(edge, value - 0.5))
    return point


def lattice_lines(grid, base):
    low = [value - RADIUS for value in base]
    high = [value + RADIUS + 1 for value in base]
    coords = []
    for axis in range(3):
        a, b = [i for i in range(3) if i != axis]
        for p in range(low[a], high[a] + 1):
            for q in range(low[b], high[b] + 1):
                start = [0, 0, 0]
                start[axis], start[a], start[b] = low[axis], p, q
                end = list(start)
                end[axis] = high[axis]
                coords += [corner(grid, start), corner(grid, end)]
    return coords


def segments(view):
    grid = {"origin": view["origin"], "cell": view["cell"]}
    base = grid_index(grid, view["center"])
    cell = [corner(grid, tuple(b + o for b, o in zip(base, offset))) for offset in CORNERS]
    return [(COLORS["lattice"], lattice_lines(grid, base), True, LATTICE_WIDTH),
            (COLORS["cell"], box_lines(cell), False, CELL_WIDTH)]
