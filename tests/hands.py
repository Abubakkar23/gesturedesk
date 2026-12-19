"""Made-up hands for testing: an upright right hand in real (square) units."""
import math

import numpy as np

KNUCKLES = {"index": (-0.35, -0.95), "middle": (0.0, -1.0), "ring": (0.3, -0.93), "pinky": (0.55, -0.8)}
FIRST = {"index": 5, "middle": 9, "ring": 13, "pinky": 17}


def hand(up=(), pinch=None, spread=0.2, angle=0.0, size=0.18, centre=(0.5, 0.6), aspect=16 / 9):
    """up: straight fingers. pinch: finger touching the thumb. spread: index-middle gap."""
    points = np.zeros((21, 2))
    for name, knuckle in KNUCKLES.items():
        base = np.array(knuckle)
        start = FIRST[name]
        side = {"index": -spread / 2, "middle": spread / 2}.get(name, 0.0)
        points[start] = base
        if name in up:
            tip = np.array([side if name in ("index", "middle") else base[0] * 1.3, base[1] - 0.9])
        elif name == pinch:
            tip = np.array([base[0] - 0.25, base[1] - 0.35])
        else:
            tip = base * 0.7
        joint = base + (tip - base) * 0.5
        if name not in up and name != pinch:
            joint = base + np.array([0.0, -0.35])
        points[start + 1] = joint
        points[start + 2] = (joint + tip) / 2
        points[start + 3] = tip
    thumb = points[FIRST[pinch] + 3] + [-0.08, 0.05] if pinch else np.array([-1.1, -0.55])
    for i in range(1, 5):
        points[i] = thumb * i / 4
    turn = math.radians(angle)
    rotation = np.array([[math.cos(turn), -math.sin(turn)], [math.sin(turn), math.cos(turn)]])
    points = points @ rotation.T * size
    # to the camera's 0..1 coordinates, where x is divided by the frame width
    return [(centre[0] + x / aspect, centre[1] + y) for x, y in points]


POSE_HANDS = {
    "palm": dict(up=("index", "middle", "ring", "pinky")),
    "point": dict(up=("index",)),
    "pinch": dict(pinch="index"),
    "right": dict(pinch="middle"),
    "precision": dict(pinch="ring"),
    "two_apart": dict(up=("index", "middle"), spread=0.9),
    "two_together": dict(up=("index", "middle"), spread=0.1),
    "fist": dict(),
}
