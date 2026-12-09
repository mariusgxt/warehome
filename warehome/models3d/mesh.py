import math
import struct

Vector = tuple[float, float, float]


class Mesh:
    """A triangle soup in millimetres, Z up.

    No shared vertices or indices: STL stores raw triangles anyway, and keeping
    it that simple makes every primitive a few lines long.
    """

    def __init__(self, mesh_triangles: list[tuple[Vector, Vector, Vector]] | None = None):
        self.mesh_triangles = mesh_triangles or []

    def add(self, *other_meshes: "Mesh") -> "Mesh":
        for other_mesh in other_meshes:
            self.mesh_triangles.extend(other_mesh.mesh_triangles)
        return self

    def _map(self, point_fn) -> "Mesh":
        return Mesh([tuple(point_fn(point) for point in triangle) for triangle in self.mesh_triangles])

    def translate(self, offset_x: float = 0, offset_y: float = 0, offset_z: float = 0) -> "Mesh":
        return self._map(lambda point: (point[0] + offset_x, point[1] + offset_y, point[2] + offset_z))

    def rotate_x(self, angle_deg: float) -> "Mesh":
        angle_cos, angle_sin = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
        return self._map(lambda point: (point[0], point[1] * angle_cos - point[2] * angle_sin, point[1] * angle_sin + point[2] * angle_cos))

    @staticmethod
    def _normal(triangle) -> Vector:
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = triangle
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        return nx / length, ny / length, nz / length

    def to_stl(self, stl_name: str = "warehome") -> bytes:
        stl_header = stl_name.encode("ascii", "replace")[:80].ljust(80, b" ")
        stl_parts = [stl_header, struct.pack("<I", len(self.mesh_triangles))]
        for triangle in self.mesh_triangles:
            stl_parts.append(struct.pack("<12fH", *self._normal(triangle), *triangle[0], *triangle[1], *triangle[2], 0))
        return b"".join(stl_parts)


class Primitives:
    """Closed solids with outward facing triangles, all standing on z = 0."""

    @staticmethod
    def box(size_x: float, size_y: float, size_z: float) -> Mesh:
        hx, hy = size_x / 2, size_y / 2
        corners = [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0),
                   (-hx, -hy, size_z), (hx, -hy, size_z), (hx, hy, size_z), (-hx, hy, size_z)]
        face_quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        box_mesh = Mesh()
        for qa, qb, qc, qd in face_quads:
            box_mesh.mesh_triangles += [(corners[qa], corners[qb], corners[qc]), (corners[qa], corners[qc], corners[qd])]
        return box_mesh

    @staticmethod
    def prism(radius: float, height: float, segment_count: int = 48, phase_deg: float = 0) -> Mesh:
        """Cylinder for many segments, hexagon or octagon for few; snap terminals need both."""
        ring = [
            (radius * math.cos(math.radians(phase_deg) + 2 * math.pi * index / segment_count),
             radius * math.sin(math.radians(phase_deg) + 2 * math.pi * index / segment_count))
            for index in range(segment_count)
        ]
        prism_mesh = Mesh()
        for index in range(segment_count):
            (x0, y0), (x1, y1) = ring[index], ring[(index + 1) % segment_count]
            prism_mesh.mesh_triangles += [
                ((0, 0, 0), (x1, y1, 0), (x0, y0, 0)),
                ((0, 0, height), (x0, y0, height), (x1, y1, height)),
                ((x0, y0, 0), (x1, y1, 0), (x1, y1, height)),
                ((x0, y0, 0), (x1, y1, height), (x0, y0, height)),
            ]
        return prism_mesh

    @classmethod
    def rounded_box(cls, size_x: float, size_y: float, size_z: float, corner_radius: float, corner_segments: int = 6) -> Mesh:
        """Box with rounded vertical edges, built as a convex prism of the rounded outline."""
        hx, hy = size_x / 2 - corner_radius, size_y / 2 - corner_radius
        outline = []
        for corner_index, (cx, cy) in enumerate([(hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy)]):
            for step in range(corner_segments + 1):
                angle = math.pi / 2 * corner_index + math.pi / 2 * step / corner_segments
                outline.append((cx + corner_radius * math.cos(angle), cy + corner_radius * math.sin(angle)))
        box_mesh = Mesh()
        for index in range(len(outline)):
            (x0, y0), (x1, y1) = outline[index], outline[(index + 1) % len(outline)]
            box_mesh.mesh_triangles += [
                ((0, 0, 0), (x1, y1, 0), (x0, y0, 0)),
                ((0, 0, size_z), (x0, y0, size_z), (x1, y1, size_z)),
                ((x0, y0, 0), (x1, y1, 0), (x1, y1, size_z)),
                ((x0, y0, 0), (x1, y1, size_z), (x0, y0, size_z)),
            ]
        return box_mesh
