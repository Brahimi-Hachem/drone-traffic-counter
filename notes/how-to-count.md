# How to count by hand

**What it is for.** Your count is the only human answer in this project. The program is compared with it.
Do not open `data/` or `results/` of a clip before you have locked it.

## Start

In PowerShell, in the project folder:

```powershell
py scripts\count_tool.py
```

The browser opens http://127.0.0.1:8137. Stop with Ctrl+C in PowerShell. Nothing to install.

## Do

1. **Practice** first: two buttons, 15 seconds of video each. Nothing from practice is used.
2. Then **C_D1**, moving line and queue line. Then lock it. Then **A_D1**, then **M_D8**.
   You may stop after any locked clip. Please keep this order: it was fixed before anybody looked.
3. Play at 0.5 or 0.25. Click on the orange line, in the lane, when the **middle** of a vehicle passes.
   Unsure of the moment? Pause and use the arrow keys. A few frames early or late do not matter.
4. At the last frame, check the line once more. Then watch a second time and look for missed vehicles.
5. **Lock this clip** when both lines are finished. This saves the count with a fingerprint.
   It cannot be changed after that.

## The rule

- One click per car, van, bus, truck or motorcycle. Not bicycles, scooters or people.
- Motorcycle: click, then **M**. Against the arrow: click, then **D**. Not sure: click, then **U**.
- A vehicle that **stops on the line** counts once, and only if it later leaves the line completely on the
  far side. Rocking or creeping back does not count again.
- First frame: the middle is already past the line? Do not count it.
- Last frame: any part still touches the line? Do not count it. Remove the click with **x**.

## Good to know

- Every change is saved at once. Close the page when you like and go on later.
- The small number in the picture is the frame number. It must be the same as the one under the video.
- A clip has two lines of 60 seconds. A guess: 10 to 15 minutes per clip, more if the queue is busy.
