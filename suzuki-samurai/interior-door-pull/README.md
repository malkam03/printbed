# Suzuki Samurai interior door pull

A fixed pull for closing the door from inside, with more room for fingers behind the grip. It does not operate the latch.

![CAD render of the swept Samurai door pull with two recessed screw holes](images/interior-door-pull-cad-render.jpg)

*CAD render of the model, not an installed photo.*

## The part

My hand was too tight in the opening of a pull I previously tried. This version keeps the underside flatter across the middle and blends the thicker shoulders into the screw pads.

**Designed with AI.** I set the fit goal, chose the swept shape and checked the printed part on my door. AI drew the concept sketches, built the CAD and checked the exports.

| | |
|---|---|
| Overall size | 153.2 x 26 x 30.5 mm |
| Finger clearance | 21 mm from the mounting plane to the grip at the center |
| Mounting | 118 mm screw centers; 8 mm through-holes and 13 mm head recesses |
| Fitment | Printed and fitted on my 1986 Samurai. My hand now fits behind the grip. |

The mounting dimensions are from the model. Check them against your door and screws before printing, especially on a different year or market.

## Printing

| | |
|---|---|
| Material | PETG |
| Orientation | On its side as supplied in the 3MF |
| Supports | Tree supports in OrcaSlicer |
| Other settings | Slicer defaults |

The rounded side has little flat bed contact, and the horizontal screw holes have overhangs. Keep tree supports enabled as on the fitted print. Clear any support material from the holes and recesses before checking fit.

## Fitting

Hold the pull against the trim and start both screws before tightening either one. Make sure both feet sit flush, the heads seat in the recesses, and the window crank clears the pull throughout its travel.

![PETG door pull mounted on my Samurai door](images/interior-door-pull-fitted.jpg)

*Shown as printed, without sanding or paint. Sanding and painting could give the pull a smoother finish.*

[Finger clearance](images/interior-door-pull-clearance.jpg) and [recessed screw](images/interior-door-pull-screw-recess.jpg) detail photos.

## Files

| File | What it is |
|---|---|
| [`interior-door-pull.3mf`](interior-door-pull.3mf) | Printable mesh in millimeters, already oriented on its side |
| [`interior-door-pull.step`](interior-door-pull.step) | Editable CAD solid |
| [`door_pull.py`](door_pull.py) | build123d source that regenerates both exports |
| [`check.py`](check.py) | Checks fit dimensions, shoulder and screw-pad material, and the exported geometry |

From this folder, run `uv run --script door_pull.py` to regenerate the files and `uv run --script check.py` to check them. Both scripts pin build123d and the export dependencies. When using the `cad` CLI for diagnostics, use version `0.11.30` with telemetry off.

## License and warning

[CC BY-SA 4.0](../../LICENSE). Attribution to Malcolm Davis Steele; keep derivatives under the same license.

No warranty. I checked the fit on my own door, not long-term strength. Check your print before relying on it, and do not use the pull to support body weight.
