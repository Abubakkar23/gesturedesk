"""Window and tracking loop with a fake camera, mouse and keyboard."""
import os
from unittest.mock import MagicMock

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from hand_control import config, desktop_control, main_window
from tests.hands import POSE_HANDS, hand


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SETTINGS_PATH", tmp_path / "settings.json")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    fake = MagicMock()
    fake.size.return_value = (1920, 1080)
    monkeypatch.setattr(desktop_control, "pyautogui", fake)
    monkeypatch.setattr(desktop_control, "keyboard", None)
    QApplication.instance() or QApplication([])
    return fake


def test_saved_settings_survive_startup(app):
    config.save_settings(config.AppSettings(control_profile="Fast", smoothing=0.81, drag_hold=0.6,
                                            scroll_sensitivity=900.0, camera_index=2))
    main_window.MainWindow()
    saved = config.load_settings()
    assert (saved.smoothing, saved.drag_hold, saved.scroll_sensitivity, saved.camera_index) == (0.81, 0.6, 900.0, 2)


def test_tracking_loop_releases_drag_when_the_hand_leaves(app, monkeypatch):
    worker = main_window.TrackingWorker(config.AppSettings(), desktop_control.DesktopController())
    seen = [hand(**POSE_HANDS["pinch"])] * 20 + [None] * 3

    class FakeCamera:
        def __init__(self, settings):
            self.frames = iter(seen)

        def is_ready(self):
            return True

        def read(self):
            landmarks = next(self.frames, "end")
            if isinstance(landmarks, str):
                worker.stop()
                landmarks = None
            return True, np.zeros((450, 800, 3), np.uint8), [landmarks] if landmarks else [], 30.0

        def select_dominant_hand(self, hands):
            return hands[0] if hands else None

        def draw_dominant_overlay(self, *args):
            pass

        def to_rgb_image(self, frame):
            return frame

        def close(self):
            pass

    monkeypatch.setattr(main_window, "HandTracker", FakeCamera)
    clock = iter(i * 0.05 for i in range(1000))
    monkeypatch.setattr("hand_control.gestures.time.monotonic", lambda: next(clock))
    errors = []
    worker.error_ready.connect(errors.append)
    worker.run()
    assert not errors
    assert app.mouseDown.call_count == 1 and app.mouseUp.call_count == 1 and app.click.call_count == 0
