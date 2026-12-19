"""Measure gesture accuracy with your own hand.

    python evaluate.py              record from the camera, then score
    python evaluate.py --replay     score the last recording again, no camera

Only hand landmark positions are saved (data/recording.json), never pictures.
"""
import argparse
import json
import time
from pathlib import Path

from hand_control.gestures import POSES, classify

RECORDING = Path(__file__).parent / "data" / "recording.json"
INSTRUCTIONS = {
    "palm": "Open hand, all four fingers up",
    "point": "Only the index finger up",
    "pinch": "Touch thumb and index finger",
    "right": "Touch thumb and middle finger",
    "precision": "Touch thumb and ring finger",
    "two_apart": "Index and middle up, spread apart",
    "two_together": "Index and middle up, touching",
    "fist": "Closed fist",
}
SECONDS_TO_GET_READY, FRAMES_PER_POSE = 3, 90


def record():
    """Returns {pose: [[aspect, landmarks], ...]}. Press Q to stop early."""
    import cv2

    from hand_control.config import load_settings
    from hand_control.hand_tracking import HandTracker

    print("The camera will turn on. Move your hand slowly closer, further and tilted while recording.")
    if input("Type yes to start: ").strip().lower() != "yes":
        raise SystemExit("Cancelled. The camera was not turned on.")
    tracker = HandTracker(load_settings())
    if not tracker.is_ready():
        raise SystemExit("Could not open the camera.")
    recording = {}
    try:
        for pose in POSES:
            frames, ready_at = [], time.monotonic() + SECONDS_TO_GET_READY
            while len(frames) < FRAMES_PER_POSE:
                success, frame, hands, _ = tracker.read()
                if not success:
                    raise SystemExit("The camera stopped sending frames.")
                wait = ready_at - time.monotonic()
                text = f"{INSTRUCTIONS[pose]}: " + (f"get ready {wait:.0f}" if wait > 0
                                                    else f"{len(frames)}/{FRAMES_PER_POSE}")
                cv2.putText(frame, text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                cv2.imshow("GestureDesk accuracy test (Q to stop)", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    return recording
                hand = tracker.select_dominant_hand(hands)
                if wait <= 0 and hand is not None:
                    frames.append([frame.shape[1] / frame.shape[0], hand])
            recording[pose] = frames
    finally:
        tracker.close()
        cv2.destroyAllWindows()
    return recording


def score(recording):
    """Return (overall accuracy, {pose: {predicted: count}})."""
    table, right, total = {}, 0, 0
    for pose, frames in recording.items():
        counts, previous = {}, "tracking"
        for aspect, landmarks in frames:
            previous = classify(landmarks, previous, aspect)[0]
            counts[previous] = counts.get(previous, 0) + 1
        table[pose] = counts
        right += counts.get(pose, 0)
        total += len(frames)
    return (right / total if total else 0.0), table


def report(recording):
    overall, table = score(recording)
    print(f"\n{'gesture':14} accuracy   most often mistaken for")
    for pose, counts in table.items():
        total = sum(counts.values())
        wrong = {k: v for k, v in counts.items() if k != pose}
        mistake = f"{max(wrong, key=wrong.get)} ({max(wrong.values())})" if wrong else "-"
        print(f"{pose:14} {counts.get(pose, 0) / total:7.1%}   {mistake}")
    print(f"\nOverall: {overall:.1%} of {sum(len(f) for f in recording.values())} frames")


def main():
    parser = argparse.ArgumentParser(description="Measure gesture accuracy.")
    parser.add_argument("--replay", action="store_true", help="score the last recording, no camera")
    if parser.parse_args().replay:
        if not RECORDING.exists():
            raise SystemExit("No recording yet. Run without --replay first.")
        recording = json.loads(RECORDING.read_text(encoding="utf-8"))
    else:
        recording = record()
        if not recording:
            raise SystemExit("Nothing was recorded.")
        RECORDING.parent.mkdir(exist_ok=True)
        RECORDING.write_text(json.dumps(recording), encoding="utf-8")
    report(recording)


if __name__ == "__main__":
    main()
