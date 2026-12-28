# /// script
# requires-python = ">=3.13,<3.14"
# dependencies = ["build123d==0.13.0", "cadquery-ocp-novtk==8.0.1.1.0", "lib3mf==2.5.0"]
# ///
"""Generate the reinforced swept pull and its side-laid print mesh."""

import argparse
from ctypes import c_float, c_uint
from pathlib import Path

from build123d import Axis, Edge, Face, Mesher, Plane, Solid, Wire, export_step
from lib3mf import Lib3MF
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.IMeshTools import IMeshTools_Parameters
from OCP.TopAbs import TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location


STEM = "interior-door-pull"
PITCH = 118.0
BORE = 8.0
RECESS = 13.0
SEAT = 10.0
GAP = 21.0
ROUND = 1.8
# Right halves of the two silhouettes, in millimeters relative to the door plane.
SIDE_TOP = (
    ((0, 30.5), (14, 30.5), (26, 30.5), (35, 29.8)),
    ((35, 29.8), (40.4, 29.38), (45.2, 25.5), (49, 22)),
    ((49, 22), (52.8, 18.5), (55, 16), (59.5, 16)),
    ((59.5, 16), (69, 16), (75.7, 11), (77.7, 0)),
)
SIDE_GAP = (
    ((24, GAP), (31, GAP), (39, GAP), (41.7, 17.7)),
    ((41.7, 17.7), (44.4, 14.4), (45.8, 5.9), (46.6, 0)),
)
CABIN = (
    ((0, 10.75), (16, 10.75), (31, 10.15), (43, 11.8)),
    ((43, 11.8), (51, 12.9), (55, 13), (61, 13)),
    ((61, 13), (69, 13), (76.6, 10.6), (76.6, 0)),
)


def reverse(segments):
    return tuple(tuple(reversed(segment)) for segment in reversed(segments))


def mirror(segments, sx=1, sy=1):
    return tuple(tuple((sx * x, sy * y) for x, y in segment) for segment in segments)


def full_width(right):
    return reverse(mirror(right, sx=-1)) + right


def profile(segments, to_xyz):
    edges = []
    for segment in segments:
        points = [to_xyz(x, y) for x, y in segment]
        edges.append(Edge.make_line(*points) if len(points) == 2 else Edge.make_bezier(*points))
    return Face(Wire(edges))


def one_solid(shape, label):
    solids = shape.solids()
    if len(solids) != 1 or not solids[0].is_valid:
        raise ValueError(f"{label} must be one valid solid")
    return solids[0]


def build():
    top = full_width(SIDE_TOP)
    gap = reverse(mirror(SIDE_GAP, sx=-1)) + (((-24, GAP), (24, GAP)),) + SIDE_GAP
    side = profile(
        top + ((top[-1][-1], gap[-1][-1]),) + reverse(gap) + ((gap[0][0], top[0][0]),),
        lambda x, z: (x, -15, z),
    )
    cabin = full_width(CABIN)
    front = profile(cabin + reverse(mirror(cabin, sy=-1)), lambda x, y: (x, y, -1))
    blank = one_solid(Solid.extrude(side, (0, 30, 0)) & Solid.extrude(front, (0, 0, 34)), "Swept blank")

    # One seed per grip edge chain, all on the same half of the part.
    grip_edges = []
    for edge in blank.edges():
        p = edge.position_at(0.5)
        if -24 < p.X < -1 and abs(p.Y) > 9 and p.Z > 19:
            grip_edges.append(edge)
    if len(grip_edges) != 4:
        raise ValueError(f"Expected four grip edges to round, found {len(grip_edges)}")
    grip = one_solid(blank.fillet(ROUND, grip_edges), "Rounded grip")

    cutters = [
        Solid.make_cylinder(radius, 36, Plane(origin=(x, 0, z)))
        for x in (-PITCH / 2, PITCH / 2)
        for radius, z in ((BORE / 2, -1), (RECESS / 2, SEAT))
    ]
    result = one_solid(grip.cut(*cutters), "Door pull")
    result.label = "Suzuki Samurai interior door pull"
    return result


def print_orientation(shape):
    laid = shape.rotate(Axis.X, -90)
    return laid.translate((0, 0, -laid.bounding_box().min.Z))


def export_print(shape, path):
    laid = print_orientation(shape)
    # Relative deflection in the default Mesher is too coarse on the long finger opening.
    params = IMeshTools_Parameters()
    params.Relative = False
    params.Deflection = params.DeflectionInterior = 0.018
    params.Angle = params.AngleInterior = 0.12
    params.EnableControlSurfaceDeflectionAllSurfaces = True
    params.ForceFaceDeflection = True
    params.InParallel = True
    if not BRepMesh_IncrementalMesh(laid.wrapped, params).IsDone():
        raise RuntimeError("Door pull tessellation did not finish")

    nodes, triangles = {}, []
    for face in laid.faces():
        loc = TopLoc_Location()
        poly = BRep_Tool.Triangulation_s(face.wrapped, loc)
        if poly is None:
            raise RuntimeError("Door pull has an unmeshed face")
        transform = loc.Transformation()
        ids = {}
        for i in range(1, poly.NbNodes() + 1):
            point = poly.Node(i).Transformed(transform)
            key = tuple(round(v, 6) for v in point.Coord())
            ids[i] = nodes.setdefault(key, len(nodes))
        order = (1, 3, 2) if face.wrapped.Orientation() == TopAbs_REVERSED else (1, 2, 3)
        for element in poly.Triangles():
            tri = tuple(ids[element.Value(i)] for i in order)
            if len(set(tri)) == 3:
                triangles.append(Lib3MF.Triangle((c_uint * 3)(*tri)))

    writer = Mesher()
    mesh = writer.model.AddMeshObject()
    mesh.SetName(shape.label)
    mesh.SetGeometry([Lib3MF.Position((c_float * 3)(*v)) for v in nodes], triangles)
    if not mesh.IsValid() or not mesh.IsManifoldAndOriented():
        raise RuntimeError("Door pull print mesh is not a closed, oriented solid")
    writer.model.AddBuildItem(mesh, writer.wrapper.GetIdentityTransform())
    writer.write(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    shape = build()
    step = args.output_dir / f"{STEM}.step"
    if not export_step(shape, step):
        raise RuntimeError("Door pull STEP export failed")
    # Open CASCADE pads continuation lines in the STEP text.
    step.write_bytes(b"\n".join(line.rstrip() for line in step.read_bytes().splitlines()).rstrip() + b"\n")
    export_print(shape, args.output_dir / f"{STEM}.3mf")


if __name__ == "__main__":
    main()
