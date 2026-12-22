"""Join the boxes of all frames into paths, with ByteTrack from the `trackers` package."""

import cv2
import numpy as np

from dronecount.camera import to_first_frame
from dronecount.clips import FPS
from dronecount.detect import drop_nested
from dronecount.lines import load
from dronecount.paths import WORK


def on_road(boxes, road, tables):
    """True for boxes (frame, x1, y1, x2, y2, ...) whose middle lies in one of the road shapes."""
    middle = np.c_[(boxes[:, 1] + boxes[:, 3]) / 2, (boxes[:, 2] + boxes[:, 4]) / 2]
    keep = np.zeros(len(boxes), bool)
    shapes = [np.float32(shape) for shape in road]
    for frame in np.unique(boxes[:, 0]).astype(int):
        here = np.flatnonzero(boxes[:, 0] == frame)
        for i, (x, y) in zip(here, to_first_frame(middle[here], frame, tables), strict=True):
            point = (float(x), float(y))
            keep[i] = any(cv2.pointPolygonTest(shape, point, False) >= 0 for shape in shapes)
    return keep


def clean_boxes(clip_name, nested_limit):
    """Saved boxes of a clip, on the road only, without boxes inside boxes.

    Returns (boxes, camera tables, number of frames).
    """
    saved = np.load(WORK / clip_name / "boxes.npz")
    tables, frames = np.load(WORK / clip_name / "camera.npz")["tables"], int(saved["frames"])
    _, road = load(clip_name)
    boxes = saved["boxes"][on_road(saved["boxes"], road, tables)]
    split = np.searchsorted(boxes[:, 0], np.arange(frames + 1))
    keep = [
        drop_nested(boxes[i:j, 1:], nested_limit) for i, j in zip(split, split[1:], strict=False)
    ]
    return boxes[np.concatenate(keep)], tables, frames


def make_tracks(boxes, tables, frames, settings):
    """Returns rows of frame, path number, x, y, width, height, confidence, class.

    x and y are the middle of the box in frame 0 pixels.
    """
    import supervision as sv  # here, because the tests do not need these packages
    from trackers import ByteTrackTracker

    tracker = ByteTrackTracker(
        frame_rate=FPS,
        track_activation_threshold=settings["start_confidence"],
        high_conf_det_threshold=settings["start_confidence"],
        lost_track_buffer=settings["lost_frames"],
    )
    boxes = boxes[boxes[:, 5] >= settings["lowest_confidence"]]
    split = np.searchsorted(boxes[:, 0], np.arange(frames + 1))
    rows = []
    for frame in range(frames):
        b = boxes[split[frame] : split[frame + 1]]
        found = tracker.update(
            sv.Detections(
                xyxy=b[:, 1:5].astype(np.float32),
                confidence=b[:, 5].astype(np.float32),
                class_id=b[:, 6].astype(int),
            )
        )
        if len(found) == 0 or found.tracker_id is None:
            continue
        box = found.xyxy
        middle = np.c_[(box[:, 0] + box[:, 2]) / 2, (box[:, 1] + box[:, 3]) / 2]
        size = np.c_[box[:, 2] - box[:, 0], box[:, 3] - box[:, 1]]
        rows.append(
            np.c_[
                np.full(len(box), frame),
                found.tracker_id,
                to_first_frame(middle, frame, tables),
                size,
                found.confidence,
                found.class_id,
            ][found.tracker_id >= 0]
        )
    return np.concatenate(rows)


def as_paths(rows):
    """Rows -> {path number: array of frame, x, y, width, height, confidence, class}."""
    rows = rows[np.lexsort((rows[:, 0], rows[:, 1]))]
    numbers, starts = np.unique(rows[:, 1], return_index=True)
    pieces = np.split(np.delete(rows, 1, axis=1), starts[1:])
    return {int(n): piece for n, piece in zip(numbers, pieces, strict=True)}
