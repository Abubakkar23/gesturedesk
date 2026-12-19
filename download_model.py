"""Download Google's hand landmark model, which is too large to keep in the repository."""
import urllib.request
from pathlib import Path

URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
       "hand_landmarker/float16/1/hand_landmarker.task")
TARGET = Path(__file__).parent / "models" / "hand_landmarker.task"

if TARGET.exists():
    print("The model is already there.")
else:
    TARGET.parent.mkdir(exist_ok=True)
    print("Downloading the hand model...")
    with urllib.request.urlopen(URL, timeout=120) as response:
        TARGET.write_bytes(response.read())
    print(f"Saved to {TARGET}")
