# Cube application: pilot acceptance criteria

**Challenge:** I want a browser application where I can draw 3D cubes with the mouse, then select and rotate them.

| Work item | Acceptance criteria |
|---|---|
| Interactive scene | Open a preview without installing software. Drag on the drawing surface to define a cube's footprint; releasing over a non-zero area creates one cube. A click without a drag does not create one. |
| Selection and rotation | With two cubes present, selecting either one highlights that cube. In rotation mode, dragging rotates only the selected cube. |
| Browser acceptance test | Create two cubes, select and rotate one, then verify the other cube is unchanged. |

Use the approved React/Python profile, with a browser 3D library only after its version is approved. No application database is needed for this exercise. Saving scenes across sessions, importing models and collaboration are out of scope.
