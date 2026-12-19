"""Turn 21 hand landmarks into gestures and then into mouse and media actions.

Nothing here touches the camera or the mouse, so all of it can be tested.
"""
import math
import time
from dataclasses import dataclass

# MediaPipe landmark numbers
WRIST, THUMB_TIP, INDEX_MCP, MIDDLE_MCP = 0, 4, 5, 9
# finger name -> (knuckle, middle joint, tip)
FINGERS = {"index": (5, 6, 8), "middle": (9, 10, 12), "ring": (13, 14, 16), "pinky": (17, 18, 20)}

# All distances are measured in "palm lengths" (wrist to middle knuckle)
PINCH_ON, PINCH_OFF = 0.38, 0.55
TOGETHER_ON, TOGETHER_OFF = 0.26, 0.34
APART = 0.45

# A new pose must be seen for this long, and this many frames, before it counts
CONFIRM_SECONDS, CONFIRM_FRAMES = 0.06, 2
# A pinch released sooner than this without moving is a click, otherwise a drag
DRAG_HOLD_SECONDS = 0.35
DRAG_MOVE = 0.04
DOUBLE_TAP_SECONDS = 0.6

POSES = ("palm", "point", "pinch", "right", "precision", "two_apart", "two_together", "fist")


def classify(landmarks, previous: str = "tracking", aspect: float = 16 / 9):
    """Return (pose name, confidence from 0 to 1) for one frame.

    aspect is the frame width divided by height: without it, horizontal and
    vertical distances are on different scales and pinches are misread.
    """
    points = [(x * aspect, y) for x, y in landmarks]

    def dist(a, b):
        return math.dist(points[a], points[b])

    palm = max(dist(WRIST, MIDDLE_MCP), 1e-6)
    # measured from the wrist, so it works at any rotation of the hand
    extended = {name: dist(WRIST, tip) > dist(WRIST, pip) * 1.12
                for name, (_, pip, tip) in FINGERS.items()}
    # a curled finger in a fist lies near the thumb but must not count as a pinch
    reach = {name: dist(WRIST, tip) > dist(WRIST, mcp) * 1.10
             for name, (mcp, _, tip) in FINGERS.items()}
    pinch = {name: dist(THUMB_TIP, FINGERS[name][2]) / palm for name in ("index", "middle", "ring")}

    closest = min(pinch, key=pinch.get)
    for finger, pose in (("index", "pinch"), ("middle", "right"), ("ring", "precision")):
        limit = PINCH_OFF if previous == pose else PINCH_ON
        if finger == closest and pinch[finger] < limit and reach[finger]:
            return pose, max(0.0, min(1.0, 1.0 - pinch[finger]))

    up = [name for name, is_up in extended.items() if is_up]
    if not up:
        return "fist", 1.0
    if len(up) == 4:
        return "palm", 1.0
    if up == ["index"]:
        return "point", 1.0
    if up == ["index", "middle"]:
        spacing = dist(8, 12) / palm
        if spacing < (TOGETHER_OFF if previous == "two_together" else TOGETHER_ON):
            return "two_together", 1.0
        if spacing > APART or previous == "two_apart" and spacing > TOGETHER_OFF:
            return "two_apart", min(1.0, spacing)
    return "tracking", 0.4


@dataclass
class GestureDecision:
    name: str
    pointer_x: float
    pointer_y: float
    action: str
    scroll_delta: float = 0.0
    move_enabled: bool = False
    strength: float = 0.0


NAMES = {"palm": "Open Palm", "point": "Point", "pinch": "Index Pinch", "right": "Middle Pinch",
         "precision": "Ring Pinch Hold", "two_apart": "Two Finger Scroll",
         "two_together": "Fingers Together", "fist": "Closed Fist", "tracking": "Tracking"}


class GestureInterpreter:
    """Keeps state between frames, so actions fire once and do not flicker."""

    def __init__(self) -> None:
        self.drag_hold = DRAG_HOLD_SECONDS
        self.reset()
        self.last_tap = None

    def reset(self) -> bool:
        """Forget the current hand. Returns True if a drag has to be released."""
        was_dragging = getattr(self, "dragging", False)
        self.pose = "tracking"
        self.candidate, self.candidate_since, self.candidate_frames = None, 0.0, 0
        self.pinch_started = None
        self.pinch_origin = None
        self.dragging = False
        self.scroll_y = None
        return was_dragging

    def stable_pose(self, raw: str, now: float):
        """Return (current pose, whether it changed on this frame)."""
        if raw == self.pose:
            self.candidate = None
            return self.pose, False
        if raw != self.candidate:
            self.candidate, self.candidate_since, self.candidate_frames = raw, now, 0
        self.candidate_frames += 1
        if self.candidate_frames >= CONFIRM_FRAMES and now - self.candidate_since >= CONFIRM_SECONDS:
            self.pose, self.candidate = raw, None
            return self.pose, True
        return self.pose, False

    def interpret(self, landmarks, now: float | None = None, aspect: float = 16 / 9) -> GestureDecision:
        now = time.monotonic() if now is None else now
        raw, strength = classify(landmarks, self.pose, aspect)
        previous = self.pose
        pose, entered = self.stable_pose(raw, now)
        # the knuckle moves far less than the fingertips while pinching
        x, y = landmarks[INDEX_MCP]

        def decision(action, name=None, **extra):
            return GestureDecision(name or NAMES[pose], x, y, action, strength=strength, **extra)

        if previous == "pinch" and pose != "pinch":
            was_dragging, self.dragging = self.dragging, False
            self.pinch_started = None
            return decision("drag_end" if was_dragging else "click", "Pinch Released")

        if raw != pose:
            # between two poses: hold still so the cursor does not drift
            return decision("drag" if self.dragging else "none", move_enabled=self.dragging)

        if pose != "two_apart":
            self.scroll_y = None

        if pose == "pinch":
            if entered:
                self.pinch_started, self.pinch_origin = now, (x, y)
            if not self.dragging and (now - self.pinch_started >= self.drag_hold
                                      or math.dist((x, y), self.pinch_origin) > DRAG_MOVE):
                self.dragging = True
            if self.dragging:
                return decision("drag", "Drag", move_enabled=True)
            return decision("none")
        if pose == "right":
            return decision("right_click" if entered else "none")
        if pose == "two_together":
            if entered:
                if self.last_tap is not None and now - self.last_tap <= DOUBLE_TAP_SECONDS:
                    self.last_tap = None
                    return decision("media_toggle", "Double Tap Media")
                self.last_tap = now
            return decision("pause")
        if pose == "two_apart":
            current = (landmarks[8][1] + landmarks[12][1]) / 2
            delta = 0.0
            if self.scroll_y is None:
                self.scroll_y = current
            elif abs(self.scroll_y - current) >= 0.008:
                delta, self.scroll_y = self.scroll_y - current, current
            return decision("scroll", scroll_delta=delta)
        if pose in ("palm", "point"):
            return decision("move", move_enabled=True)
        return decision("pause")
