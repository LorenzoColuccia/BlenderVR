from . import mathx, shape_path

SEED = (0.577, 0.357, 0.735)
ITERATIONS = 40
EMPTY = 1e-18


def centroid(points):
    total = (0.0, 0.0, 0.0)
    for point in points:
        total = mathx.add(total, point)
    return mathx.mul(total, 1.0 / len(points))


def covariance(points, center):
    rows = [[0.0] * 3 for _ in range(3)]
    for point in points:
        offset = mathx.sub(point, center)
        for i in range(3):
            for j in range(3):
                rows[i][j] += offset[i] * offset[j]
    return [[value / len(points) for value in row] for row in rows]


def product(matrix, vector):
    return tuple(sum(matrix[i][j] * vector[j] for j in range(3)) for i in range(3))


def dominant(matrix, seed):
    vector = mathx.normalize(seed)
    value = 0.0
    for _ in range(ITERATIONS):
        step = product(matrix, vector)
        value = mathx.length(step)
        if value < EMPTY:
            return vector, 0.0
        vector = mathx.mul(step, 1.0 / value)
    return vector, value


def deflate(matrix, vector, value):
    return [[matrix[i][j] - value * vector[i] * vector[j] for j in range(3)] for i in range(3)]


def fit(points, hint, straight):
    center = centroid(points)
    matrix = covariance(points, center)
    guide = mathx.sub(points[-1], points[0])
    first, big = dominant(matrix, guide if mathx.length(guide) > 1e-9 else SEED)
    seed = shape_path.perpendicular(first, hint)
    second, small = dominant(deflate(matrix, first, big), seed)
    spread = small ** 0.5
    if spread < straight or mathx.length(mathx.cross(first, second)) < 1e-6:
        normal = shape_path.perpendicular(first, hint)
    else:
        normal = mathx.normalize(mathx.cross(first, second))
    if mathx.dot(normal, hint) < 0.0:
        normal = mathx.mul(normal, -1.0)
    across = mathx.normalize(mathx.cross(normal, first))
    along = mathx.normalize(mathx.cross(across, normal))
    return center, normal, (along, across)


def flatten(points, center, axes):
    return [(mathx.dot(mathx.sub(p, center), axes[0]), mathx.dot(mathx.sub(p, center), axes[1]))
            for p in points]


def lift(point, center, axes):
    return mathx.add(center, mathx.add(mathx.mul(axes[0], point[0]), mathx.mul(axes[1], point[1])))
