"""The four clips. All were filmed on 7 October 2022 in the same afternoon session (PM5)."""

from typing import NamedTuple

FPS = 30000 / 1001  # 29.97 frames per second
WIDTH, HEIGHT = 3840, 2160
DATE, SESSION = "2022-10-07", "PM5"
ZENODO = "https://zenodo.org/api/records/24528900/files"


class Clip(NamedTuple):
    name: str  # intersection and drone
    role: str  # "tuning" or "test"

    @property
    def intersection(self):
        return self.name.split("_")[0]

    @property
    def drone(self):
        return int(self.name.split("_D")[1])

    @property
    def video(self):
        return f"{self.name}_{DATE}_{SESSION}_60s.mp4"

    @property
    def paths_csv(self):
        return f"{DATE}_{self.intersection}_{SESSION}.csv"

    @property
    def paths_zip(self):
        return f"{DATE}_{self.intersection}.zip"


# The test clips are the smallest downloads of three other intersections, smallest first.
# Size was the only reason. This is also the order of the human count.
CLIPS = {
    c.name: c
    for c in (
        Clip("B_D1", "tuning"),
        Clip("C_D1", "test"),
        Clip("A_D1", "test"),
        Clip("M_D8", "test"),
    )
}
TUNING = [c.name for c in CLIPS.values() if c.role == "tuning"]
TEST = [c.name for c in CLIPS.values() if c.role == "test"]


def pick(names):
    """'tuning', 'test', 'all' or clip names -> list of clips."""
    chosen = []
    for name in names:
        group = {"tuning": TUNING, "test": TEST, "all": list(CLIPS)}.get(name, [name])
        chosen += [CLIPS[n] for n in group]
    return chosen
