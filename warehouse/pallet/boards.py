"""Board geometry generators for the Euro Pallet.

Generates top deck boards, intermediate stringers, and bottom deck boards
as Blender mesh primitives positioned according to EPAL standards.
"""

import bpy
import math
from typing import Dict, Any, List, Tuple


def _mm(millimetres: float) -> float:
    """Convert millimetres to Blender units (metres)."""
    return millimetres / 1000.0


def create_board(
    name: str,
    length: float,
    width: float,
    thickness: float,
    location: Tuple[float, float, float],
    chamfer_size: float = 0.0,
    chamfer_segments: int = 1,
) -> bpy.types.Object:
    """Create a single board as a scaled cube.

    Args:
        name: Object name.
        length: Board length in mm (X-axis).
        width: Board width in mm (Y-axis).
        thickness: Board thickness in mm (Z-axis).
        location: (x, y, z) centre position in mm.
        chamfer_size: Edge chamfer in mm (0 = none).
        chamfer_segments: Number of bevel segments (1 = simple chamfer).

    Returns:
        The created Blender object.
    """
    x, y, z = location
    bpy.ops.mesh.primitive_cube_add(
        size=1.0,
        location=(_mm(x), _mm(y), _mm(z)),
    )
    obj = bpy.context.active_object
    obj.name = name

    # Scale from default cube (size=1.0, half-extent 0.5) to target dimensions
    obj.scale = (
        _mm(length),
        _mm(width),
        _mm(thickness),
    )

    # Apply scale to avoid modifier issues
    bpy.ops.object.transform_apply(scale=True)

    # Apply bevel modifier for chamfers
    if chamfer_size > 0:
        mod = obj.modifiers.new(name="Chamfer", type="BEVEL")
        mod.width = _mm(chamfer_size)
        mod.segments = chamfer_segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(30)
        bpy.ops.object.modifier_apply(modifier=mod.name)

    return obj


def create_top_boards(
    config: Dict[str, Any],
    pallet_length: float,
    pallet_width: float,
    pallet_height: float,
) -> List[bpy.types.Object]:
    """Create the top deck boards.

    Board long dimension runs along pallet width (Y-axis).
    Boards are distributed along the pallet length (X-axis).

    Args:
        config: Top boards configuration dict.
        pallet_length: Overall pallet length in mm.
        pallet_width: Overall pallet width in mm.
        pallet_height: Overall pallet height in mm.

    Returns:
        List of created Blender objects.
    """
    count = config["count"]
    thickness = config["thickness"]
    widths = config.get("widths", [config.get("width", 145.0)] * count)
    chamfer = config.get("chamfer_top", 0.0)

    # Ensure widths list matches count
    if len(widths) < count:
        widths = widths + [widths[-1]] * (count - len(widths))

    boards = []

    # Calculate positions along pallet length (X-axis)
    # Centre of pallet is at X=0, Y=0
    half_length = pallet_length / 2.0

    # Total board width along X
    total_board_width = sum(widths)
    total_gap = pallet_length - total_board_width
    gap_count = count + 1  # gaps between boards + outer gaps
    gap = total_gap / gap_count if gap_count > 0 else 0.0

    # Z position: top of pallet minus half thickness
    # pallet_height is from Z=0 upward
    z_pos = pallet_height - thickness / 2.0

    x_cursor = -half_length + gap
    for i in range(count):
        w = widths[i]
        x_center = x_cursor + w / 2.0

        board = create_board(
            name=f"TopBoard_{i:02d}",
            length=w,        # X-axis — board width
            width=pallet_width,  # Y-axis — board span across pallet width
            thickness=thickness,  # Z-axis
            location=(x_center, 0.0, z_pos),
            chamfer_size=chamfer,
        )
        boards.append(board)
        x_cursor += w + gap

    return boards


def create_stringers(
    config: Dict[str, Any],
    pallet_length: float,
    pallet_width: float,
    pallet_height: float,
    bottom_thickness: float = 22.0,
    block_height: float = 78.0,
) -> List[bpy.types.Object]:
    """Create intermediate longitudinal stringers.

    Stringers run along the pallet length (X-axis).
    Distributed along the pallet width (Y-axis).

    Args:
        config: Stringers configuration dict.
        pallet_length: Overall pallet length in mm.
        pallet_width: Overall pallet width in mm.
        pallet_height: Overall pallet height in mm.
        bottom_thickness: Thickness of bottom boards in mm.
        block_height: Height of support blocks in mm.

    Returns:
        List of created Blender objects.
    """
    count = config["count"]
    thickness = config["thickness"]
    board_width = config["width"]

    stringers = []

    half_width = pallet_width / 2.0

    # Z position: bottom_boards + blocks + stringer/2
    z_pos = bottom_thickness + block_height + thickness / 2.0

    # Distribute stringers evenly along Y
    if count == 1:
        y_positions = [0.0]
    else:
        spacing = (pallet_width - board_width) / (count - 1)
        y_positions = [-half_width + board_width / 2.0 + i * spacing for i in range(count)]

    for i, y_pos in enumerate(y_positions):
        stringer = create_board(
            name=f"Stringer_{i:02d}",
            length=pallet_length,   # X-axis — full pallet length
            width=board_width,      # Y-axis
            thickness=thickness,    # Z-axis
            location=(0.0, y_pos, z_pos),
            chamfer_size=0.0,
        )
        stringers.append(stringer)

    return stringers


def create_bottom_boards(
    config: Dict[str, Any],
    pallet_length: float,
    pallet_width: float,
    pallet_height: float,
) -> List[bpy.types.Object]:
    """Create the bottom deck boards.

    Bottom boards run along pallet width (Y-axis).
    Distributed along the pallet length (X-axis).

    Args:
        config: Bottom boards configuration dict.
        pallet_length: Overall pallet length in mm.
        pallet_width: Overall pallet width in mm.
        pallet_height: Overall pallet height in mm.

    Returns:
        List of created Blender objects.
    """
    count = config["count"]
    thickness = config["thickness"]
    board_width = config.get("width", 145.0)
    chamfer = config.get("chamfer_bottom", 0.0)

    boards = []

    half_length = pallet_length / 2.0

    # Z position: bottom of pallet (Z=0) + half thickness
    z_pos = thickness / 2.0

    # Distribute boards evenly along X
    if count == 1:
        x_positions = [0.0]
    else:
        spacing = (pallet_length - board_width) / (count - 1)
        x_positions = [-half_length + board_width / 2.0 + i * spacing for i in range(count)]

    for i, x_pos in enumerate(x_positions):
        board = create_board(
            name=f"BottomBoard_{i:02d}",
            length=board_width,     # X-axis
            width=pallet_width,     # Y-axis — full pallet width
            thickness=thickness,    # Z-axis
            location=(x_pos, 0.0, z_pos),
            chamfer_size=chamfer,
        )
        boards.append(board)

    return boards
