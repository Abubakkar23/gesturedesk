from unittest.mock import MagicMock

import pytest

from hand_control import desktop_control
from hand_control.config import AppSettings
from hand_control.gestures import GestureDecision


@pytest.fixture
def mouse(monkeypatch):
    fake = MagicMock()
    fake.size.return_value = (1920, 1080)
    monkeypatch.setattr(desktop_control, "pyautogui", fake)
    return fake


def apply(controller, action, **extra):
    decision = GestureDecision("test", 0.5, 0.5, action, **extra)
    return controller.apply_gesture(decision, AppSettings(), (0, 5000))


def test_cursor_stays_out_of_the_corners(mouse):
    apply(desktop_control.DesktopController(), "move", move_enabled=True)
    mouse.moveTo.assert_called_once_with(2, 1077, _pause=False)


def test_drag_is_released_by_any_other_action(mouse):
    controller = desktop_control.DesktopController()
    apply(controller, "drag")
    apply(controller, "drag")
    apply(controller, "drag_end")
    assert mouse.mouseDown.call_count == 1 and mouse.mouseUp.call_count == 1


def test_emergency_stop_blocks_everything(mouse):
    controller = desktop_control.DesktopController()
    apply(controller, "drag")
    controller.toggle_emergency_stop()
    apply(controller, "click")
    assert mouse.mouseUp.call_count == 1 and mouse.click.call_count == 0
