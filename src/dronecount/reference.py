"""The published vehicle paths of the dataset authors. Made by their software, not by people."""

import cv2
import numpy as np
import pandas as pd

from dronecount.clips import DATE, FPS, HEIGHT, SESSION, WIDTH
from dronecount.paths import RAW

TYPES = ["car", "bus", "truck", "motorcycle"]


def seconds(text):
    return pd.to_timedelta(text).total_seconds()


def cut_of(clip, cuts=None):
    """The row of cuts.csv that belongs to the start of this clip."""
    cuts = pd.read_csv(RAW / "cuts.csv") if cuts is None else cuts
    rows = cuts[
        (cuts.date == DATE)
        & (cuts.intersection == clip.intersection)
        & (cuts.session == SESSION)
        & (cuts.Drone_ID == clip.drone)
        & (cuts.hover == 1)
    ]
    assert len(rows) == 1, f"{clip.name}: {len(rows)} rows in cuts.csv"
    return rows.iloc[0]


def ground_to_frame(cut):
    """Homography from the authors' map pixels to the pixels of the first video frame."""
    frame = np.float32([[0, 0], [WIDTH, 0], [WIDTH, HEIGHT], [0, HEIGHT]])
    ground = np.float32(
        [[cut[f"footprint_{c}_ortho_{axis}"] for axis in "xy"] for c in ("tl", "tr", "br", "bl")]
    )
    return cv2.getPerspectiveTransform(ground, frame)


def load_paths(clip, frames):
    """{vehicle number: array of frame, x, y, speed in km/h, type}. Positions in frame 0 pixels."""
    cut = cut_of(clip)
    table = pd.read_csv(RAW / clip.paths_csv)
    table = table[table.Drone_ID == clip.drone]
    clock = pd.to_timedelta(table.Local_Time).dt.total_seconds() - seconds(cut.start_time)
    table = table.assign(frame=(clock * FPS).round())
    table = table[(table.frame >= 0) & (table.frame < frames)].sort_values(["Vehicle_ID", "frame"])
    spots = table[["Ortho_X", "Ortho_Y"]].to_numpy(float)
    spots = cv2.perspectiveTransform(spots[None], ground_to_frame(cut))[0]
    rows = np.c_[table.frame, spots, table.Vehicle_Speed, table.Vehicle_Class]
    return {
        int(number): rows[places]
        for number, places in table.reset_index(drop=True).groupby("Vehicle_ID").indices.items()
    }
