from dataclasses import dataclass

from warehome.models3d.mesh import Mesh, Primitives


class PartModel:
    """A standard part that can describe itself as a mesh. Subclasses only hold dimensions.

    Subclasses are dataclasses that declare model_key and model_title themselves,
    so their field order stays under their control.
    """

    model_key: str
    model_title: str

    def build(self) -> Mesh:
        raise NotImplementedError

    def to_stl(self) -> bytes:
        return self.build().to_stl(self.model_title)


@dataclass
class CoinCell(PartModel):
    """IEC 60086 coin cell: the minus cap is a slightly smaller disc on the bottom."""

    model_key: str
    model_title: str
    cell_diameter_mm: float
    cell_height_mm: float

    def build(self) -> Mesh:
        cap_height = min(0.4, self.cell_height_mm * 0.15)
        cap_mesh = Primitives.prism(self.cell_diameter_mm / 2 * 0.82, cap_height, 64)
        can_mesh = Primitives.prism(self.cell_diameter_mm / 2, self.cell_height_mm - cap_height, 96).translate(offset_z=cap_height)
        return Mesh().add(cap_mesh, can_mesh)


@dataclass
class NineVoltBlock(PartModel):
    """6F22 / PP3 block. Body 48.5 x 26.5 x 17.5 mm overall, snap terminals 12.7 mm apart."""

    model_key: str = "battery_9v_6f22"
    model_title: str = "9V block 6F22"
    block_width_mm: float = 26.5
    block_depth_mm: float = 17.5
    block_height_mm: float = 48.5
    terminal_height_mm: float = 2.6
    terminal_pitch_mm: float = 12.7

    def build(self) -> Mesh:
        body_height = self.block_height_mm - self.terminal_height_mm
        body_mesh = Primitives.rounded_box(self.block_width_mm, self.block_depth_mm, body_height, 1.5)
        positive_stud = Primitives.prism(2.9, self.terminal_height_mm, 32).translate(-self.terminal_pitch_mm / 2, 0, body_height)
        negative_socket = Primitives.prism(4.2, self.terminal_height_mm, 8, phase_deg=22.5).translate(self.terminal_pitch_mm / 2, 0, body_height)
        return Mesh().add(body_mesh, positive_stud, negative_socket)


@dataclass
class NineVoltClipBarrel(PartModel):
    """9V snap clip with a 5.5 x 2.1 mm barrel plug. Wires are drawn straight so the length reads at a glance."""

    model_key: str = "clip_9v_barrel_5521"
    model_title: str = "9V clip with 5.5x2.1 barrel plug"
    cable_length_mm: float = 130

    def build(self) -> Mesh:
        clip_body = Primitives.rounded_box(26.0, 14.5, 8.0, 3.0)
        clip_snaps = Mesh().add(
            Primitives.prism(4.0, 2.5, 8, phase_deg=22.5).translate(-6.35, 0, 8.0),
            Primitives.prism(3.2, 2.5, 32).translate(6.35, 0, 8.0),
        )
        wires = Mesh().add(
            Primitives.box(1.6, self.cable_length_mm, 1.6).translate(-1.2, 7.25 + self.cable_length_mm / 2, 3.2),
            Primitives.box(1.6, self.cable_length_mm, 1.6).translate(1.2, 7.25 + self.cable_length_mm / 2, 3.2),
        )
        plug_start = 7.25 + self.cable_length_mm
        plug_grip = Primitives.prism(4.5, 24.0, 32).rotate_x(-90).translate(0, plug_start, 4.0)
        plug_barrel = Primitives.prism(2.75, 9.5, 32).rotate_x(-90).translate(0, plug_start + 24.0, 4.0)
        return Mesh().add(clip_body, clip_snaps, wires, plug_grip, plug_barrel)


STANDARD_MODELS: tuple[PartModel, ...] = (
    CoinCell("coin_cell_cr2032", "CR2032 coin cell", 20.0, 3.2),
    CoinCell("coin_cell_cr2025", "CR2025 coin cell", 20.0, 2.5),
    CoinCell("coin_cell_cr2016", "CR2016 coin cell", 20.0, 1.6),
    CoinCell("coin_cell_cr1220", "CR1220 coin cell", 12.5, 2.0),
    CoinCell("coin_cell_lr44", "LR44 / AG13 coin cell", 11.6, 5.4),
    NineVoltBlock(),
    NineVoltClipBarrel(),
)
