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


@dataclass
class SevenSegmentDisplay(PartModel):
    """Through-hole 7-segment block in the common 0.36"/0.56" packages.

    Digits are only engraved as shallow pads on top, enough to tell a 1-digit from a 4-digit part
    in the viewer; a full segment layout would cost triangles without helping anyone find a drawer.
    """

    model_key: str
    model_title: str
    body_width_mm: float
    body_height_mm: float
    body_depth_mm: float
    digit_count: int
    pins_per_side: int
    pin_length_mm: float = 6.0

    def build(self) -> Mesh:
        body_mesh = Primitives.box(self.body_width_mm, self.body_height_mm, self.body_depth_mm).translate(offset_z=self.pin_length_mm)
        digit_pitch = self.body_width_mm / self.digit_count
        digit_pads = Mesh()
        for digit_index in range(self.digit_count):
            digit_center = -self.body_width_mm / 2 + digit_pitch * (digit_index + 0.5)
            digit_pads.add(Primitives.box(digit_pitch * 0.55, self.body_height_mm * 0.7, 0.3)
                           .translate(digit_center, 0, self.pin_length_mm + self.body_depth_mm))
        pin_mesh = Mesh()
        row_offset = self.body_height_mm / 2 - 2.0
        first_pin_x = -(self.pins_per_side - 1) * 2.54 / 2
        for pin_index in range(self.pins_per_side):
            for pin_row_y in (-row_offset, row_offset):
                pin_mesh.add(Primitives.box(0.5, 0.5, self.pin_length_mm).translate(first_pin_x + pin_index * 2.54, pin_row_y, 0))
        return Mesh().add(body_mesh, digit_pads, pin_mesh)


@dataclass
class CharacterLcd1602(PartModel):
    """HD44780 1602A module: 80 x 36 mm PCB, 71 x 24 mm bezel, 16-pin header soldered on the back."""

    model_key: str = "lcd_1602a"
    model_title: str = "LCD 1602A 16x2 (HD44780)"
    board_width_mm: float = 80.0
    board_height_mm: float = 36.0
    board_thickness_mm: float = 1.6
    bezel_width_mm: float = 71.2
    bezel_height_mm: float = 24.2
    bezel_thickness_mm: float = 7.0
    header_length_mm: float = 8.5

    def build(self) -> Mesh:
        pcb_z = self.header_length_mm
        board_mesh = Primitives.box(self.board_width_mm, self.board_height_mm, self.board_thickness_mm).translate(offset_z=pcb_z)
        bezel_mesh = Primitives.box(self.bezel_width_mm, self.bezel_height_mm, self.bezel_thickness_mm).translate(
            offset_z=pcb_z + self.board_thickness_mm)
        # Header runs along the top edge, pin 1 left, as on the module silkscreen.
        header_mesh = Primitives.box(16 * 2.54, 2.5, 2.5).translate(-self.board_width_mm / 2 + 8 + 8 * 2.54, self.board_height_mm / 2 - 2.5, pcb_z - 2.5)
        pin_mesh = Mesh()
        for pin_index in range(16):
            pin_mesh.add(Primitives.box(0.64, 0.64, pcb_z - 2.5).translate(
                -self.board_width_mm / 2 + 8 + 2.54 / 2 + pin_index * 2.54, self.board_height_mm / 2 - 2.5, 0))
        return Mesh().add(board_mesh, bezel_mesh, header_mesh, pin_mesh)


@dataclass
class OledModule091(PartModel):
    """0.91" 128x32 SSD1306 I2C module: 38 x 12 mm board, glass on top, four pads GND/VCC/SCL/SDA."""

    model_key: str = "oled_091_128x32"
    model_title: str = "OLED 0.91 inch 128x32 I2C (SSD1306)"
    board_width_mm: float = 38.0
    board_height_mm: float = 12.0
    board_thickness_mm: float = 1.2
    glass_width_mm: float = 30.0
    glass_height_mm: float = 11.5
    glass_thickness_mm: float = 1.6

    def build(self) -> Mesh:
        board_mesh = Primitives.box(self.board_width_mm, self.board_height_mm, self.board_thickness_mm)
        glass_mesh = Primitives.box(self.glass_width_mm, self.glass_height_mm, self.glass_thickness_mm).translate(
            (self.board_width_mm - self.glass_width_mm) / 2 - 1.0, 0, self.board_thickness_mm)
        pad_mesh = Mesh()
        for pad_index in range(4):
            pad_mesh.add(Primitives.prism(0.9, 0.2, 16).translate(-self.board_width_mm / 2 + 2.0, (pad_index - 1.5) * 2.54, self.board_thickness_mm))
        return Mesh().add(board_mesh, glass_mesh, pad_mesh)


@dataclass
class Stepper28BYJ48(PartModel):
    """28BYJ-48: 28 mm can, 19 mm tall, tabs 35 mm apart, 5 mm shaft 8 mm off centre."""

    model_key: str = "stepper_28byj48"
    model_title: str = "Stepper motor 28BYJ-48 5V"

    def build(self) -> Mesh:
        can_mesh = Primitives.prism(14.0, 19.0, 64)
        tab_mesh = Primitives.rounded_box(42.0, 7.0, 0.8, 3.4).translate(offset_z=18.2)
        boss_mesh = Primitives.prism(4.5, 1.5, 32).translate(0, 8.0, 19.0)
        shaft_mesh = Primitives.prism(2.5, 10.0, 24).translate(0, 8.0, 20.5)
        wire_cover = Primitives.box(17.0, 6.0, 16.5).translate(0, -16.5, 0)
        return Mesh().add(can_mesh, tab_mesh, boss_mesh, shaft_mesh, wire_cover)


@dataclass
class Uln2003Board(PartModel):
    """The ULN2003 driver board that ships with the 28BYJ-48: 35 x 32 mm, DIP-16, 5-pin motor socket, four LEDs."""

    model_key: str = "driver_uln2003_board"
    model_title: str = "ULN2003 stepper driver board"

    def build(self) -> Mesh:
        board_mesh = Primitives.box(35.0, 32.0, 1.6)
        chip_mesh = Primitives.box(19.5, 6.5, 4.5).translate(-2.0, -2.0, 1.6)
        socket_mesh = Primitives.box(14.0, 6.0, 7.0).translate(-4.0, 8.0, 1.6)
        led_mesh = Mesh()
        for led_index in range(4):
            led_mesh.add(Primitives.prism(1.5, 5.0, 16).translate(-13.0 + led_index * 4.0, 13.5, 1.6))
        header_mesh = Primitives.box(2.5, 10.2, 8.5).translate(14.5, -2.0, 1.6)
        return Mesh().add(board_mesh, chip_mesh, socket_mesh, led_mesh, header_mesh)


@dataclass
class DcMotor130(PartModel):
    """Toy motor size 130: 20 mm round with 15 mm flats, 25 mm can, 2 mm shaft. Shown standing on its end cap."""

    model_key: str = "dc_motor_130"
    model_title: str = "DC motor type 130"

    def build(self) -> Mesh:
        can_mesh = Primitives.rounded_box(20.0, 15.0, 25.0, 6.0)
        bushing_mesh = Primitives.prism(3.0, 1.5, 24).translate(offset_z=25.0)
        shaft_mesh = Primitives.prism(1.0, 8.0, 12).translate(offset_z=26.5)
        terminal_mesh = Mesh().add(
            Primitives.box(2.0, 0.5, 3.0).translate(-6.0, 0, -3.0),
            Primitives.box(2.0, 0.5, 3.0).translate(6.0, 0, -3.0),
        )
        return Mesh().add(can_mesh, bushing_mesh, shaft_mesh, terminal_mesh)


@dataclass
class MicroServoSG90(PartModel):
    """SG90 9 g servo: 22.5 x 11.8 x 22.7 mm case, 32.5 mm flange at 15.9 mm, output spline off centre."""

    model_key: str = "servo_sg90"
    model_title: str = "Micro servo SG90 9g"

    def build(self) -> Mesh:
        case_mesh = Primitives.box(22.5, 11.8, 22.7)
        flange_mesh = Primitives.box(32.5, 11.8, 2.5).translate(offset_z=15.9)
        gear_tower = Primitives.prism(5.9, 4.0, 32).translate(22.5 / 2 - 5.9, 0, 22.7)
        spline_mesh = Primitives.prism(2.4, 3.2, 20).translate(22.5 / 2 - 5.9, 0, 26.7)
        return Mesh().add(case_mesh, flange_mesh, gear_tower, spline_mesh)


@dataclass
class RelaySrd05(PartModel):
    """Songle SRD-05VDC-SL-C cube relay, 19.0 x 15.5 x 15.3 mm, five pins underneath."""

    model_key: str = "relay_srd_05vdc"
    model_title: str = "Relay Songle SRD-05VDC-SL-C"
    pin_length_mm: float = 3.5

    def build(self) -> Mesh:
        body_mesh = Primitives.box(19.0, 15.5, 15.3).translate(offset_z=self.pin_length_mm)
        pin_mesh = Mesh()
        for pin_x, pin_y in ((-7.5, 0), (4.5, -6.0), (4.5, 6.0), (6.5, -6.0), (6.5, 6.0)):
            pin_mesh.add(Primitives.box(0.8, 0.5, self.pin_length_mm).translate(pin_x, pin_y, 0))
        return Mesh().add(body_mesh, pin_mesh)


@dataclass
class RelayModule1Ch(PartModel):
    """One-channel 5V relay module (KY-019 style): 34 x 26 mm board, screw terminal and 3-pin header at opposite ends."""

    model_key: str = "relay_module_1ch"
    model_title: str = "Relay module 1 channel 5V"

    def build(self) -> Mesh:
        board_mesh = Primitives.box(34.0, 26.0, 1.6)
        relay_mesh = Primitives.box(19.0, 15.5, 15.3).translate(0.5, 2.0, 1.6)
        terminal_mesh = Primitives.box(7.5, 15.0, 10.0).translate(-13.0, 2.0, 1.6)
        header_mesh = Primitives.box(8.0, 7.6, 2.5).translate(15.0, 2.0, 1.6)
        return Mesh().add(board_mesh, relay_mesh, terminal_mesh, header_mesh)


STANDARD_MODELS: tuple[PartModel, ...] = (
    CoinCell("coin_cell_cr2032", "CR2032 coin cell", 20.0, 3.2),
    CoinCell("coin_cell_cr2025", "CR2025 coin cell", 20.0, 2.5),
    CoinCell("coin_cell_cr2016", "CR2016 coin cell", 20.0, 1.6),
    CoinCell("coin_cell_cr1220", "CR1220 coin cell", 12.5, 2.0),
    CoinCell("coin_cell_lr44", "LR44 / AG13 coin cell", 11.6, 5.4),
    NineVoltBlock(),
    NineVoltClipBarrel(),
    CharacterLcd1602(),
    OledModule091(),
    SevenSegmentDisplay("seven_segment_5461as", "7-segment 4-digit 0.56 inch (5461AS)", 50.4, 19.0, 8.0, 4, 6),
    SevenSegmentDisplay("seven_segment_3461as", "7-segment 4-digit 0.36 inch (3461AS)", 30.0, 14.0, 7.2, 4, 6),
    SevenSegmentDisplay("seven_segment_5011as", "7-segment 1-digit 0.56 inch (5011AS)", 12.6, 19.0, 8.0, 1, 5),
    SevenSegmentDisplay("seven_segment_5161as", "7-segment 1-digit 0.56 inch (5161AS)", 12.6, 19.0, 8.0, 1, 5),
    Stepper28BYJ48(),
    Uln2003Board(),
    DcMotor130(),
    MicroServoSG90(),
    RelaySrd05(),
    RelayModule1Ch(),
)
