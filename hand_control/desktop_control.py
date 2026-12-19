"""Send gesture decisions to the mouse and keyboard, with safety stops."""
import threading

import pyautogui

try:
    from pynput import keyboard
except ImportError:
    keyboard = None

# Moving the real mouse into a screen corner still aborts, as an escape hatch
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.0


class DesktopController:
    def __init__(self) -> None:
        self.drag_active = False
        self.emergency_stop = False
        self.last_output = "Idle"
        self.hotkey_listener = None
        self.scroll_remainder = 0.0
        self.screen = None
        # the hotkey arrives on another thread
        self.lock = threading.RLock()

    def start_hotkey(self) -> None:
        if keyboard is None:
            self.last_output = "Global Hotkey Unavailable"
            return
        if self.hotkey_listener is None:
            self.hotkey_listener = keyboard.GlobalHotKeys({"<ctrl>+<alt>+x": self.toggle_emergency_stop})
            self.hotkey_listener.start()

    def stop_hotkey(self) -> None:
        if self.hotkey_listener is not None:
            self.hotkey_listener.stop()
            self.hotkey_listener = None

    def toggle_emergency_stop(self) -> None:
        with self.lock:
            self.emergency_stop = not self.emergency_stop
            self.last_output = "Emergency Stop Enabled" if self.emergency_stop else "Emergency Stop Cleared"
            if self.emergency_stop:
                self.release_drag()

    def release_drag(self) -> None:
        with self.lock:
            if self.drag_active:
                self.drag_active = False
                pyautogui.mouseUp()

    def move(self, point) -> None:
        if self.screen is None:
            self.screen = pyautogui.size()
        # staying 2 pixels inside stops a gesture from triggering the corner fail-safe
        x = max(2, min(int(point[0]), self.screen[0] - 3))
        y = max(2, min(int(point[1]), self.screen[1] - 3))
        pyautogui.moveTo(x, y, _pause=False)

    def apply_gesture(self, decision, settings, screen_point) -> str:
        with self.lock:
            if self.emergency_stop:
                self.last_output = "Emergency Stop Active"
                return self.last_output
            action = decision.action
            if action != "drag":
                self.release_drag()
            if decision.move_enabled:
                self.move(screen_point)
            if action == "click":
                pyautogui.click(button="left")
                self.last_output = "Left Click"
            elif action == "right_click":
                pyautogui.click(button="right")
                self.last_output = "Right Click"
            elif action == "drag":
                if not self.drag_active:
                    pyautogui.mouseDown()
                    self.drag_active = True
                self.last_output = "Dragging"
            elif action == "drag_end":
                self.last_output = "Drag Released"
            elif action == "scroll":
                self.scroll_remainder += decision.scroll_delta * settings.scroll_sensitivity
                amount = int(self.scroll_remainder)
                if amount:
                    self.scroll_remainder -= amount
                    pyautogui.scroll(amount)
                    self.last_output = f"Scrolling {amount}"
            elif action == "media_toggle":
                pyautogui.press("playpause")
                self.last_output = "Play Or Pause"
            elif action == "pause":
                self.last_output = "Movement Paused"
            elif action == "move":
                self.last_output = "Moving"
            return self.last_output
