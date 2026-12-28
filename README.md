# printbed

3D models I have made and think are worth sharing. Mostly small parts for things old enough that nobody sells the part anymore.

## Models

| Model | What it is |
|---|---|
| [Mirror spacer](suzuki-samurai/mirror-spacer) | Spacer under the interior rearview mirror screw, [1986 Suzuki Samurai](suzuki-samurai) |
| [Instrument cluster bolt cap](suzuki-samurai/instrument-cluster-bolt-cap) | Cap over a bolt on the instrument cluster board, [1986 Suzuki Samurai](suzuki-samurai) |
| [Interior door pull](suzuki-samurai/interior-door-pull) | Door-closing pull with more finger room, [1986 Suzuki Samurai](suzuki-samurai). Designed with AI. |

## What is in a model folder

Each model gets a folder with the printable file, the source CAD, photos when available, and a README covering print settings, material, orientation and anything I got wrong the first time. Models that belong to the same vehicle or project sit together in one folder.

## Working with the files

- **`.3mf`** is the printable. It carries its own units, so it lands in your slicer at the right size. Every current slicer reads it.
- **`.step`** is the editable solid. Open it in Fusion, SolidWorks, Onshape or anything else if you want to change a dimension.
- **`.FCStd`** is the [FreeCAD](https://www.freecad.org) original for hand-drawn models, with the sketches and the history intact.
- **`.py`** is the [build123d](https://build123d.readthedocs.io/) source for AI-assisted models. The source generates the STEP and 3MF, and `check.py` checks the geometry and exports.

No slicer profiles here. Settings that work on my printer are settings for my printer; the per-model README tells you the things that actually transfer, like material and orientation.

## Using these on a vehicle

Some of these bolt onto things that move. I print and fit them myself, and each README says what I used, but I have no way to test what comes off your printer. Check your own work before you trust it.

## Elsewhere

Models get mirrored to [Printables](https://www.printables.com/@malkam03_5384339/models). This repo stays the source of truth, and each model's README links its listing once published.

## License

[CC BY-SA 4.0](LICENSE) unless a model folder says otherwise. Print it, sell prints of it, remix it; keep the attribution and keep your version open too.

## About the models and docs

I take all the photos and use AI to help write and edit documentation. If AI helped design a model's geometry, its README says **Designed with AI** and explains what I did and what the AI did.
