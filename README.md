# Drone traffic counting, checked against a hand count

A pretrained detector, not fine-tuned, counts line crossings in drone video. On three test clips, two
lines per clip are compared with one person's count by hand. A third line is compared only with the
dataset authors' published vehicle paths. Those are software-made, so that part measures agreement,
not accuracy.

![Nine seconds of a test clip with running counters](docs/demo.gif)

White circle: a vehicle was counted. Red circle: counted twice. Our number rises a moment after the
human one, because the program waits until the vehicle is half a car past the line. On the queue line,
the human number also includes one vehicle that already stood on the line at the start (see below).
[Longer film, 24 seconds](docs/demo.mp4). Video: Songdo Traffic v3, CC BY 4.0, cropped, drift removed,
boxes and counters added.

## Results

Three clips of 60 seconds, scored once, with everything frozen before. Motorcycles are listed apart.

| Clip, line | Human count | Our counter: missed / extra against the human | Published paths: missed / extra against the human | Our counter: missed / extra against the published paths | Motorcycles, all found |
|---|---|---|---|---|---|
| C_D1, moving 1 | 25 | 0 / 0 | 0 / 0 | 0 / 0 | 1 |
| C_D1, queue | 23 | 1 / 1 | 1 / 0 | 0 / 1 | 1 |
| A_D1, moving 1 | 8 | 0 / 0 | 0 / 0 | 0 / 0 | 0 |
| A_D1, queue | 16 | 1 / 0 | 1 / 0 | 0 / 0 | 0 |
| M_D8, moving 1 | 6 | 0 / 0 | 0 / 0 | 0 / 0 | 0 |
| M_D8, queue | 2 | 0 / 0 | 0 / 0 | 0 / 0 | 1 |
| **Six lines** | **80** | **2 / 1** | **2 / 0** | **0 / 1** | **3** |
| C_D1, moving 2 | not counted | | | 0 / 0 of 5 | 0 |
| A_D1, moving 2 | not counted | | | 0 / 0 of 27 | 0 |
| M_D8, moving 2 | not counted | | | 0 / 0 of 14 | 1 |

![Human count, our counter and the published paths on six lines](docs/results.png)

(The figure includes the motorcycles.)

**What the pictures show.** With so few cases we looked at every one
([pictures](docs/disagreements)). This is our reading. It changed no number above.

- **The extra vehicle** is a camper with a red cab and a white body. For some frames each part had its
  own box, so it was counted twice. This is a real mistake of our counter. The rule calls it "detector"
  in one comparison and "tracker" in the other: the same event, two names.
- **The two "missed" vehicles** already stood on their line in the first frame, with the middle about 30
  and 45 cm past it. The counting rule says not to count those. So these are possibly two vehicles too
  many in the human count, not two mistakes of the program. The rule calls them "tracker", and the
  pictures do not support that name.
- We found no vehicle that the person clearly overlooked among these cases.

**What this does not show**

- **It does not show which step causes most of the errors.** Three disagreements are too few to say where errors
  come from. The test is too easy for that: daylight, a view from straight above, few vehicles.
- **The queue problem hardly appeared.** The margin was built for waiting cars that are counted again
  and again. On the three queue lines of the test the result is the same with and without it. It only
  helped on one moving line, where a long bus was counted several times: 4 extra without, 0 with.
- The queue line of M_D8 saw two cars and one motorcycle in a minute. It proves almost nothing.
- **One person, one count, no repeat.** It was quick, mostly close to a single pass (minutes for moving
  line / queue: C_D1 8.1 / 4.7, A_D1 2.4 / 3.9, M_D8 2.0 / 1.3). We do not know how often this person errs.

**Two side questions, on the same three clips**

| | Crossings on the published paths | Missed without AI | Missed by our counter |
|---|---|---|---|
| Six moving lines | 87 | 14 | 0 |
| Three queue lines | 41 | 25 | 0 |

- "Without AI" subtracts the empty road from each picture and uses the same tracker and line rule. It also
  counted 6 vehicles too many, ours 1. So the detector earns its place mainly where cars stand still.
  Motorcycles are included here, and the published paths are the measure.
- Speeds agree with the published ones: the typical difference is 0.3 to 0.6 km/h per clip, and 95% of the
  moments differ by less than about 2.5 to 4 km/h (263 vehicles). Both use the same video and the same scale, so
  this is agreement, not accuracy.

## The question

A counter can miss five cars, count five others twice, and still show the right total. So this project
lists missed and extra vehicles apart, and gives every disagreement one cause:

| Cause | What it means |
|---|---|
| Detector | No usable box, a box on half a vehicle, two boxes on one vehicle, or a box where no vehicle is known |
| Tracker | The boxes are good, but the path breaks, jumps or starts again |
| Line rule | A good path on both sides, and still counted differently |
| Reference suspect | The published path itself starts, ends or jumps there |
| Unclear | No rule fits cleanly |

The causes are assigned by a written rule in `src/dronecount/causes.py`. They are not verified by a person,
and on two of the three test cases the pictures do not support the name the rule gave (see above).

## How it works

```text
4K video -> undo drone drift -> boxes per frame -> paths -> line crossings -> compare -> cause
```

- **Detector:** RF-DETR Small, trained on COCO photos, not on drone video. The frame is halved and cut
  into overlapping tiles.
- **Tracker:** ByteTrack, with thresholds set for views from above.
- **Line rule:** a vehicle counts when its middle is more than 45 pixels past the line, about half a car.
  Without this margin, the shaking box of a waiting car crosses the line again and again.
- **Three lines per clip:** two where traffic flows, one where cars queue on purpose.
- The same line rule runs on our paths and on the published paths.

![On the tuning clip a margin removes most double counts](docs/margin_sweep.png)

The figure is from the tuning clip only. 76 parallel lines were laid over the waiting lanes, because one
line holds too few waiting cars to choose a setting. The same vehicles cross many of these lines, so the
numbers help to choose. They are not a result.

## How the test stays fair

- All settings come from one tuning clip, B_D1. Three clips of other intersections are for the test:
  C_D1, A_D1 and M_D8, chosen because they are the smallest downloads.
- The lines follow a written rule ([notes/line-rule.md](notes/line-rule.md)) and were drawn on the median
  image, without looking at boxes, paths or counts.
- Settings, rules and lines are stored with fingerprints in `config/frozen.json`. The scorer refuses a
  test clip if one of them changed, and refuses to score it twice.
- Two things about the lines changed after a test image was seen, both before any count:
  - The rule that a **parked car** counts as an obstacle was added after seeing the median image of C_D1.
    It moved one free-flow line by 48 half-size pixels, about 5 m.
  - On A_D1 a road sign covers the planned place of the **queue line** and the picture ends behind it.
    The line stands 17 m behind the stop line, not 20 m.
- The rules for the causes were written later than the counting rules. They were tuned on B_D1 and frozen
  before any test clip was scored.

## Run it

### Tests and a made-up example, on any computer

No download and no graphics card needed.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install --no-deps -e .
python -m pytest -q
python scripts/demo.py
```

### The whole project

Linux or WSL2, Python 3.12, an NVIDIA card. Tested on Ubuntu 24.04 with an RTX 5060 Ti (16 GB).
The four clips are 2.8 GB. The server is sometimes slow, and the download continues after a break.

```bash
python -m pip install -r requirements.txt -r requirements-detect.txt
python -m pip install --no-deps -e .
python scripts/download.py
python scripts/prepare_clip.py all          # drone drift and median image
python scripts/draw_lines.py all            # look at the lines
python scripts/detect.py all                # about 4 minutes per clip
python scripts/sweep_margin.py              # choose settings on the tuning clip
python scripts/score.py tuning
python scripts/extras.py tuning             # a counter without AI, and speeds
python scripts/report.py tuning
```

The test clips are already scored, and the scorer refuses to do it again. `python scripts/report.py test`
prints the saved results. `scripts/plot_results.py`, `scripts/make_crops.py test` and
`scripts/make_video.py C_D1 960 1680` make the figure, the pictures and the film.

`scripts/make_count_views.py` and `scripts/count_tool.py` make a page to count by hand
([notes/how-to-count.md](notes/how-to-count.md)). The page never shows results of the program.

## How it is organised

| Path | Content |
|---|---|
| `src/dronecount/` | The library: download, camera drift, boxes, paths, line rule, matching, causes |
| `scripts/` | One small program per step |
| `config/` | Settings, lines and their fingerprints |
| `notes/` | How the lines were chosen, how to count, decisions |
| `results/` | Counts as JSON. Totals and single moments, never the path of a vehicle |
| `tests/` | Small examples with known answers |
| `web/` | The page for counting by hand |

## Limits

- One session on one afternoon, 7 October 2022, in one city. Nothing here is about other cities, night or rain.
- The published paths were made by software. A mistake that both programs share is invisible here.
- Each disagreement gets one cause, the first rule that fits. A vehicle can have two problems.
- Known weakness, found on the tuning clip after the settings were frozen: a car on the seam of two tiles
  sometimes gets a box on one half only. It was left as it is, so that the test stays honest.
- Two hand counts per clip are the only human answer. The third line has none.
- The detector often misses motorcycles and long buses from above. On the tuning clip, 7 of 10 motorcycles
  and 2 of 4 buses had a sure box in less than half of the frames. Motorcycles are listed apart.
- For learning and research. Not for traffic control, safety or fines.

## Credits and licence

Videos and vehicle paths: Songdo Traffic v3 by Robert Fonod, Haechan Cho, Hwasoo Yeo and Nikolas
Geroliminis, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), https://zenodo.org/records/24528900.
Changes: camera drift removed, pictures cropped, lines, boxes and counters added.
Paper: Fonod et al. (2025), Transportation Research Part C, https://doi.org/10.1016/j.trc.2025.105205.
Detector: [RF-DETR](https://github.com/roboflow/rf-detr) Small, Apache 2.0.
Tracker: ByteTrack from [trackers](https://github.com/roboflow/trackers), Apache 2.0.
The code of this repository: MIT, see [LICENSE](LICENSE).

