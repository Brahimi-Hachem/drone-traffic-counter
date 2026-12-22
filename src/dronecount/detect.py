"""Vehicle boxes from a pretrained detector (RF-DETR Small, trained on COCO, not fine-tuned)."""

import cv2
import numpy as np

# The model was trained on everyday photos. Its class numbers start at 1, not at 0.
COCO = {3: "car", 4: "motorcycle", 6: "bus", 8: "truck"}
TILE = 512


def tile_corners(width, height, tile=TILE, overlap=0.2):
    """Top left corners of overlapping tiles that cover the whole picture."""
    step = int(tile * (1 - overlap))

    def starts(length):
        return sorted({min(i, length - tile) for i in range(0, length - tile + step, step)})

    return [(x, y) for y in starts(height) for x in starts(width)]


def drop_duplicates(boxes, limit=0.5):
    """Non-maximum suppression: of two boxes that overlap a lot, keep the surer one.

    `boxes` is an (n, 6) array: x1, y1, x2, y2, confidence, class.
    """
    order = np.argsort(-boxes[:, 4])
    area = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
    keep = []
    while len(order):
        best, rest = order[0], order[1:]
        keep.append(best)
        w = np.minimum(boxes[best, 2], boxes[rest, 2]) - np.maximum(boxes[best, 0], boxes[rest, 0])
        h = np.minimum(boxes[best, 3], boxes[rest, 3]) - np.maximum(boxes[best, 1], boxes[rest, 1])
        shared = np.clip(w, 0, None) * np.clip(h, 0, None)
        order = rest[shared / (area[best] + area[rest] - shared) <= limit]
    return boxes[sorted(keep)]


def drop_nested(boxes, limit):
    """Drop a box that lies mostly inside a surer box: the cabin of a truck, half of a bus.

    Input: the boxes of one frame. "Mostly" means that more than `limit` of the smaller area is
    shared. Returns True for the boxes to keep.
    """
    x1, y1, x2, y2, confidence = boxes[:, :5].T
    area = (x2 - x1) * (y2 - y1)
    order, keep = np.argsort(-confidence), np.ones(len(boxes), bool)
    for place, best in enumerate(order):
        if not keep[best]:
            continue
        rest = order[place + 1 :]
        w = np.clip(np.minimum(x2[best], x2[rest]) - np.maximum(x1[best], x1[rest]), 0, None)
        h = np.clip(np.minimum(y2[best], y2[rest]) - np.maximum(y1[best], y1[rest]), 0, None)
        keep[rest[w * h / np.minimum(area[best], area[rest]) > limit]] = False
    return keep


class Detector:
    def __init__(self, scale=0.5, floor=0.1, batch=16):
        from rfdetr import RFDETRSmall  # here, because the tests do not need the model

        self.model = RFDETRSmall()
        self.scale, self.floor, self.batch = scale, floor, batch

    def __call__(self, frame):
        """One BGR frame -> (n, 6) boxes in the pixels of that frame."""
        small = cv2.resize(
            frame[:, :, ::-1], None, fx=self.scale, fy=self.scale, interpolation=cv2.INTER_AREA
        )
        corners = tile_corners(small.shape[1], small.shape[0])
        found = []
        for i in range(0, len(corners), self.batch):
            some = corners[i : i + self.batch]
            tiles = [np.ascontiguousarray(small[y : y + TILE, x : x + TILE]) for x, y in some]
            for (x, y), result in zip(
                some, self.model.predict(tiles, threshold=self.floor), strict=True
            ):
                vehicle = np.isin(result.class_id, list(COCO))
                box = (result.xyxy[vehicle] + [x, y, x, y]) / self.scale
                found.append(np.c_[box, result.confidence[vehicle], result.class_id[vehicle]])
        return drop_duplicates(np.concatenate(found).astype(np.float32))
