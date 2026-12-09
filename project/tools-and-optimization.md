# Tool notes

Updated November 9, 2026.

## CAD

I’m using Rhino, Grasshopper and Blender for geometry, with [git-cad](https://github.com/range-et/git-cad) for CAD management.
git-cad is initialized for the Love Park environment, with separate render and wind branches.
The history contains Blender USD exports. Live save hooks remain disconnected.
Reference revision: [97b8143](https://github.com/range-et/git-cad/tree/97b81437a5142bcb9dba4cdee71a97eb93bab12c).

## Print preparation

I’m using Orca Slicer to prepare prints for the Bambu A1 mini.
Print settings and orientations will be recorded with the build notes.

## CFD

[Hawa](https://github.com/range-et/hawa-cfd) is the selected flow tool.
The pond wind setup now uses Hawa 0.5 inside Rhino, with PyTorch MPS.
Reference revision: [d3a5793](https://github.com/range-et/hawa-cfd/tree/d3a579366fd0b5778b1066d3e5d10210ad0d571a).
Hawa's current original code uses GPL-3.0-only. Its code is not included here.

Two west-wind setup trials ran. They do not establish usable pond wind results.
The completed pilot failed the pond-resolution and local Mach checks.
See the [wind study record](../studies/love-park/wind-study/README.md).

The proposed next method links city, neighbourhood and whole-pond domains.
The latest development build adds experimental neutral external flow with rough ground and cropped buildings.
The [November 9 feasibility report](../studies/love-park/wind-study/feasibility-2026-11-09/README.md) records the current limits and exact source hashes.
A fresh preflight accepts the neutral cropped-building fixture but rejects imported parent flow in that mode.
The linked pond study remains blocked on atmospheric boundary-series coupling and its qualification.
No Hawa solver changes were made for the trials.

Future hull, keel and rudder studies remain planned.
Submerged cases exclude free-surface waves and sail-driven motion.
Physical tests will provide more information about the completed boat.

## Website

The site uses [Monad System](https://github.com/range-et/monad_system) for its UI.
The CSS, JavaScript and MIT license are stored in `docs/assets/monad/`.
Vendored revision: [dd6dd26](https://github.com/range-et/monad_system/tree/dd6dd263c9cc2c8afc8d2575fcd61f0b3545c747).
Project CSS adds the page layout and responsive behaviour.

For updates, copy both build files and the license from one upstream revision.
Keep generated Monad files unchanged and update this version record.
