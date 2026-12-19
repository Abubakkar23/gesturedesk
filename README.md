# GestureDesk

Control your Windows PC with hand gestures in front of a webcam: move the cursor, click, drag, scroll and pause media.

Built with Python, MediaPipe, OpenCV and PySide6.

## Setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python download_model.py
python app.py
```

Press **Start Tracking**. The camera is used only while tracking runs, and video is not saved.

## Gestures

| Gesture | Action |
| --- | --- |
| Open hand, or index finger only | Move the cursor |
| Quick thumb + index pinch | Left click |
| Hold that pinch, or move while pinching | Drag |
| Thumb + middle pinch | Right click |
| Index and middle up and apart, moved up or down | Scroll |
| Index and middle together, twice | Play or pause |
| Thumb + ring pinch | Hold still |
| Closed fist | Pause |

## Safety

- **Emergency Stop** button, or `Ctrl+Alt+X` from anywhere
- Moving the real mouse into a screen corner also stops tracking
- A drag is released if your hand leaves the picture
- Turn off **Enable OS Control** to practise without moving the cursor

## Accuracy

Measure it with your own hand, camera and lighting:

```bash
python evaluate.py            # records each gesture, then reports accuracy
python evaluate.py --replay   # re-score the same recording after changing thresholds
```

It asks before turning on the camera, and saves hand landmark positions only, never pictures. It reports how often each pose is recognised and what it is mistaken for. It does not measure cursor precision or the timing of clicks.

No accuracy figure is published here yet: it has to be measured on a real camera. Thresholds are at the top of `hand_control/gestures.py`.

## How recognition works

- Distances are measured in palm lengths and corrected for the camera's shape, so hand size and distance matter less
- Fingers are judged from the wrist, so a tilted hand still works
- A pose must last two frames before it counts, and pinches use different on and off thresholds to stop flicker
- The cursor follows the index knuckle, which stays put while you pinch, and is smoothed with a One Euro filter

## Tests

```bash
pip install pytest
pytest
```

The tests use made-up hand positions and a fake mouse. They do not need a camera and do not move your cursor.
