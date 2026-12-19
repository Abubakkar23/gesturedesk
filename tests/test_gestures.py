import pytest

from hand_control.filters import OneEuroFilter
from hand_control.gestures import POSES, GestureInterpreter, classify
from tests.hands import POSE_HANDS, hand


@pytest.mark.parametrize("pose", POSES)
@pytest.mark.parametrize("angle", [-60, -30, 0, 30, 60])
@pytest.mark.parametrize("size", [0.08, 0.25])
def test_pose_at_any_angle_and_distance(pose, angle, size):
    assert classify(hand(angle=angle, size=size, **POSE_HANDS[pose]))[0] == pose


@pytest.mark.parametrize("aspect", [4 / 3, 16 / 9])
def test_camera_shape(aspect):
    landmarks = hand(aspect=aspect, angle=45, **POSE_HANDS["pinch"])
    assert classify(landmarks, aspect=aspect)[0] == "pinch"


def play(interpreter, frames, start=0.0, step=0.05):
    """frames: list of (pose, how many frames)."""
    actions, now = [], start
    for pose, count in frames:
        for _ in range(count):
            actions.append(interpreter.interpret(hand(**POSE_HANDS[pose]), now).action)
            now += step
    return actions


def test_short_pinch_is_exactly_one_click():
    actions = play(GestureInterpreter(), [("palm", 4), ("pinch", 4), ("palm", 10)])
    assert actions.count("click") == 1 and "drag" not in actions


def test_long_pinch_drags_and_releases_without_clicking():
    actions = play(GestureInterpreter(), [("palm", 4), ("pinch", 20), ("palm", 4)])
    assert "drag" in actions and actions.count("drag_end") == 1 and "click" not in actions


def test_holding_a_right_pinch_clicks_once():
    actions = play(GestureInterpreter(), [("palm", 4), ("right", 40)])
    assert actions.count("right_click") == 1


def test_one_bad_frame_is_ignored():
    actions = play(GestureInterpreter(), [("palm", 5), ("pinch", 1), ("palm", 5)])
    assert "click" not in actions


def test_double_tap_toggles_media_once():
    frames = [("two_together", 3), ("fist", 3), ("two_together", 8)]
    assert play(GestureInterpreter(), frames).count("media_toggle") == 1


def test_single_tap_does_nothing():
    assert "media_toggle" not in play(GestureInterpreter(), [("two_together", 20)])


def test_scroll_direction():
    interpreter = GestureInterpreter()
    total = sum(interpreter.interpret(hand(centre=(0.5, 0.8 - i * 0.02), **POSE_HANDS["two_apart"]),
                                      i * 0.05).scroll_delta for i in range(10))
    assert total > 0


def test_losing_the_hand_releases_a_drag():
    interpreter = GestureInterpreter()
    play(interpreter, [("pinch", 20)])
    assert interpreter.reset() is True
    assert interpreter.reset() is False


def test_filter_removes_jitter_but_follows_movement():
    still = OneEuroFilter()
    values = [still(0.5 + (0.004 if i % 2 else -0.004), i / 30) for i in range(60)]
    assert max(values[20:]) - min(values[20:]) < 0.004
    moving = OneEuroFilter()
    for i in range(30):
        value = moving(i / 30, i / 30)
    assert abs(value - 29 / 30) < 0.08
