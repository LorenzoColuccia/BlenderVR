MAGIC = b"VCO"
HEADER = 8
PER_TRIANGLE = 18


def parse_triangles(data):
    if len(data) < HEADER or data[:3] != MAGIC:
        return None
    count = (len(data) - HEADER) // PER_TRIANGLE
    coords = data[HEADER:HEADER + count * 6]
    colors = data[HEADER + count * 6:HEADER + count * 18]
    points = [(coords[i] / 255.0, coords[i + 1] / 255.0) for i in range(0, len(coords), 2)]
    rgba = [tuple(colors[i + k] / 255.0 for k in range(4)) for i in range(0, len(colors), 4)]
    return points, rgba
