# Decisions

| Decision | Why |
|---|---|
| Songdo Traffic, not VisDrone-MOT | VisDrone has tracks made by people, but its official page states no licence, copies on other sites contradict each other, and its cameras move |
| Pretrained detector, no training | The question is where errors come from, not how low they can get |
| Small model at half size | On three labelled pictures of the same data set: 93% found, 80% right. The full size did worse, because tiles cut the cars |
| Boxes inside a surer box are dropped | On the tuning lines it cut extra crossings from 84 to 18 (missed: 64 to 67) |
| ByteTrack start threshold 0.4 | The default is made for street photos and is too strict from above |
| Margin 45 pixels | Fewest disagreements in the tuning sweep, and about the same as "the car has left the line" |
| The middle of the vehicle, not its front | Both programs only know the middle. A person has to use the same rule |
| Seam cuts are not repaired | Found after the freeze. Repairing now would mean changing a frozen test |
| Under 30 disagreements: no percentages | A share of so few cases says more than we know |
