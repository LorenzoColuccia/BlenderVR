import numpy as np

AMBIENT = 0.42
LIGHT = np.array([0.3, -0.4, 0.85], dtype=np.float32) / np.linalg.norm([0.3, -0.4, 0.85])
RGB = np.array([0.82, 0.8, 0.76], dtype=np.float32)


def colors(normal):
    lit = np.clip(normal @ LIGHT * 0.5 + 0.5, 0.0, 1.0)
    shade = AMBIENT + (1.0 - AMBIENT) * lit
    out = np.ones((len(normal), 4), dtype=np.float32)
    out[:, :3] = RGB * shade[:, None]
    return out
