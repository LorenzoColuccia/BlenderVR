def quad(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y0), (x1, y1), (x0, y1)]


def bar(ax, ay, bx, by, half):
    dx, dy = bx - ax, by - ay
    size = (dx * dx + dy * dy) ** 0.5 or 1.0
    nx, ny = -dy / size * half, dx / size * half
    return [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny),
            (ax + nx, ay + ny), (bx - nx, by - ny), (ax - nx, ay - ny)]


GLYPHS = {
    "vert": quad(0.38, 0.38, 0.62, 0.62),
    "edge": bar(0.22, 0.22, 0.78, 0.78, 0.07),
    "face": quad(0.24, 0.24, 0.76, 0.76),
    "eye": [(0.1, 0.5), (0.5, 0.78), (0.9, 0.5), (0.1, 0.5), (0.9, 0.5), (0.5, 0.22)],
    "eye_off": bar(0.12, 0.45, 0.88, 0.45, 0.05) + bar(0.3, 0.45, 0.24, 0.3, 0.04)
               + bar(0.5, 0.45, 0.5, 0.28, 0.04) + bar(0.7, 0.45, 0.76, 0.3, 0.04),
    "up": [(0.25, 0.35), (0.75, 0.35), (0.5, 0.7)],
    "down": [(0.25, 0.65), (0.5, 0.3), (0.75, 0.65)],
    "right": [(0.35, 0.25), (0.7, 0.5), (0.35, 0.75)],
    "remove": bar(0.28, 0.28, 0.72, 0.72, 0.06) + bar(0.28, 0.72, 0.72, 0.28, 0.06),
    "apply": bar(0.22, 0.5, 0.42, 0.3, 0.06) + bar(0.42, 0.3, 0.8, 0.72, 0.06),
    "plus": quad(0.45, 0.22, 0.55, 0.78) + quad(0.22, 0.45, 0.78, 0.55),
    "grid": [p for i in range(3) for j in range(3)
             for p in quad(0.12 + i * 0.27, 0.12 + j * 0.27, 0.32 + i * 0.27, 0.32 + j * 0.27)],
}


def triangles(name):
    return GLYPHS.get(name, [])
