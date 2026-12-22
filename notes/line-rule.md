# Where the lines go

Written on 22 December 2026, before any test clip was opened. The lines are drawn on the median image
of a clip only (`scripts/prepare_clip.py`). No boxes, no published paths, no counts are looked at.

1. A line crosses all lanes of **one** direction of one arm, at a right angle to the lanes, from the
   kerb line to the line in the middle of the road.
2. **Two free-flow lines.** They cross lanes that leave the junction, where no red light holds the
   traffic. Take the two arms where the exit lanes are visible for the longest distance between the
   crosswalk and the edge of the picture. The line goes in the middle of that distance. The longest
   one is `free_1`, the other `free_2`.
3. **One queue line.** It crosses lanes that wait at a red light. Take the arm where the median image
   shows the most standing vehicles. The line goes 20 m behind the stop line (370 pixels).
4. If a tree, sign or bridge covers part of a line, move the line along the road, away from the
   junction, until it is free. If that is not possible, toward the junction. Write it down.
   *Added at the first test clip, when only its median image had been seen: a parked vehicle on a
   free-flow line counts as covering it.*
5. In a tie, take the first arm clockwise from the top of the picture.

Lines are written from a to b so that the normal driving direction is always "+1".

The human count uses `free_1` and `queue`.
