# /// script
# requires-python = ">=3.13,<3.14"
# dependencies = ["build123d==0.13.0", "cadquery-ocp-novtk==8.0.1.1.0", "lib3mf==2.5.0"]
# ///
"""Check the door pull's fit dimensions, STEP and print mesh."""

import argparse
from collections import Counter, defaultdict
from math import isclose
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from build123d import Edge, GeomType, Plane, Solid, Vector, import_step

from door_pull import STEM, build, one_solid, print_orientation


FIT_TOL = 0.005
MESH_TOL = 0.035


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(actual, expected):
    return isclose(actual, expected, abs_tol=FIT_TOL)


def bounds(shape):
    box = shape.bounding_box()
    return (*box.min, *box.max)


def section(shape, x, y):
    line = Edge.make_line((x, y, -1), (x, y, 34))
    return sorted(v.Z for span in shape.intersect(line) or () for v in span.vertices())


def check_fit(shape):
    expected = (-76.6, -13, 0, 76.6, 13, 30.5)
    require(all(map(close, bounds(shape), expected)), "Door footprint or projection changed")
    for x in (-24, 0, 24):
        hits = section(shape, x, 0)
        require(len(hits) == 2 and close(hits[0], 21), f"Expected a 21 mm finger gap at x={x}")
    for x in (-40, 40):
        hits = section(shape, x, 0)
        require(len(hits) == 2 and hits[1] - hits[0] >= 8.9, f"Insufficient shoulder depth at x={x}")

    circles = [edge for edge in shape.edges() if edge.geom_type == GeomType.CIRCLE and edge.is_closed]
    for x in (-59, 59):
        require(not section(shape, x, 0), f"Through-hole is blocked at x={x}")
        for z, radius in ((0, 4), (10, 4), (10, 6.5)):
            require(
                any(
                    (edge.arc_center - Vector(x, 0, z)).length < FIT_TOL and close(edge.radius, radius)
                    for edge in circles
                ),
                f"Expected a {2 * radius:g} mm circular screw edge at x={x}, z={z}",
            )
        axis = Plane(origin=(x, 0, 10))
        stock = Solid.make_cylinder(11.5, 0.75, axis).cut(Solid.make_cylinder(6.5, 0.75, axis))
        require(stock.cut(shape).volume < 0.001, f"Less than 5 mm of radial stock around screw seat at x={x}")


def read_mesh(path):
    with ZipFile(path) as archive:
        model = ET.fromstring(archive.read("3D/3dmodel.model"))
    require(model.get("unit") == "millimeter", "Print file does not use millimeters")
    items = model.findall("{*}build/{*}item")
    require(len(items) == 1 and items[0].get("transform") is None, "Expected one mesh with its orientation baked in")
    obj = model.find(f'{{*}}resources/{{*}}object[@id="{items[0].get("objectid")}"]/{{*}}mesh')
    require(obj is not None, "Missing printable mesh")
    pts = [tuple(float(v.attrib[a]) for a in "xyz") for v in obj.findall("{*}vertices/{*}vertex")]
    tris = [tuple(int(t.attrib[a]) for a in ("v1", "v2", "v3")) for t in obj.findall("{*}triangles/{*}triangle")]
    require(pts and tris, "Print mesh is empty")
    return pts, tris


def mesh_section(pts, tris, x, z):
    """Intersect the side-laid print mesh along its door-normal axis."""
    heights = []
    for i, j, k in tris:
        ax, ay, az = pts[i]
        bx, by, bz = pts[j]
        cx, cy, cz = pts[k]
        if not (min(ax, bx, cx) <= x <= max(ax, bx, cx) and min(az, bz, cz) <= z <= max(az, bz, cz)):
            continue
        det = (bx - ax) * (cz - az) - (cx - ax) * (bz - az)
        if abs(det) < 1e-10:
            continue
        u = ((x - ax) * (cz - az) - (z - az) * (cx - ax)) / det
        v = ((bx - ax) * (z - az) - (bz - az) * (x - ax)) / det
        if min(u, v) >= -1e-8 and u + v <= 1 + 1e-8:
            heights.append(round(ay + u * (by - ay) + v * (cy - ay), 6))
    return sorted(set(heights))


def check_mesh(path, shape):
    pts, tris = read_mesh(path)
    axes = tuple(zip(*pts))
    actual = (*map(min, axes), *map(max, axes))
    require(all(map(close, actual, bounds(print_orientation(shape)))), "Print mesh is not side-laid at the correct size")

    edges = Counter()
    winding = Counter()
    neighbors = defaultdict(set)
    volume6 = 0.0
    for face in tris:
        require(len(set(face)) == 3 and all(0 <= i < len(pts) for i in face), "Invalid triangle indices")
        a, b, c = (Vector(pts[i]) for i in face)
        volume6 += a.dot(b.cross(c))
        for i, j in zip(face, (*face[1:], face[0])):
            edge = (min(i, j), max(i, j))
            edges[edge] += 1
            winding[edge] += 1 if i < j else -1
            neighbors[i].add(j)
            neighbors[j].add(i)
    require(set(edges.values()) == {2} and set(winding.values()) == {0}, "Print mesh is not a closed oriented surface")
    visited, stack = set(), [0]
    while stack:
        vertex = stack.pop()
        if vertex not in visited:
            visited.add(vertex)
            stack.extend(neighbors[vertex] - visited)
    require(len(visited) == len(pts), "Print mesh contains disconnected pieces")
    require(len(pts) - len(edges) + len(tris) == -2, "Print mesh must have two through-holes")
    volume = volume6 / 6
    require(
        volume > 0 and abs(volume - shape.volume) < shape.area * MESH_TOL,
        "Print mesh volume differs from CAD beyond the tessellation allowance",
    )
    # Side sections catch coarse tessellation where the finger opening starts to taper.
    for x, y in ((-59, 5), (-40, 0), (-34.5, 0), (0, 0), (35.35, -1.11), (40, 0), (59, 5)):
        expected = section(shape, x, y)
        actual = mesh_section(pts, tris, x, 13 - y)
        require(
            len(actual) == len(expected) and all(abs(a - b) <= MESH_TOL for a, b in zip(actual, expected)),
            f"Print mesh differs from the CAD section at x={x}, y={y}",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    shape = build()
    check_fit(shape)
    step = one_solid(import_step(args.output_dir / f"{STEM}.step"), "Saved STEP")
    check_fit(step)
    require(
        shape.cut(step).volume + step.cut(shape).volume < 0.1,
        "Saved STEP does not match the source geometry",
    )
    check_mesh(args.output_dir / f"{STEM}.3mf", shape)
    print("Door pull fit, STEP equivalence, and side-laid 3MF checks passed.")


if __name__ == "__main__":
    main()
