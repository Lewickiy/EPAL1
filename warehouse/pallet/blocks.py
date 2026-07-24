"""Support block geometry generators for the Euro Pallet.

Generates the 9 support blocks arranged in a 3×3 grid,
with optional chamfered edges for forklift access.
"""

import bpy
import math
from typing import Dict, Any, List, Tuple


def _mm(millimetres: float) -> float:
    """Convert millimetres to Blender units (metres)."""
    return millimetres / 1000.0


def create_single_block(
    name: str,
    length: float,
    width: float,
    height: float,
    location: Tuple[float, float, float],
    chamfer_size: float = 0.0,
    chamfer_edges: str = "all",
) -> bpy.types.Object:
    """Create a single support block.

    Args:
        name: Object name.
        length: Block dimension along pallet length (X) in mm.
        width: Block dimension along pallet width (Y) in mm.
        height: Block height (Z) in mm.
        location: (x, y, z) centre position in mm.
        chamfer_size: Chamfer size in mm (0 = none).
        chamfer_edges: Which edges to chamfer — 'all', 'outer', 'inner'.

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

    obj.scale = (
        _mm(length),
        _mm(width),
        _mm(height),
    )
    bpy.ops.object.transform_apply(scale=True)

    # Apply bevel modifier for chamfers
    if chamfer_size > 0:
        mod = obj.modifiers.new(name="BlockChamfer", type="BEVEL")
        mod.width = _mm(chamfer_size)
        mod.segments = 1
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(45)
        bpy.ops.object.modifier_apply(modifier=mod.name)

    return obj


def create_blocks(
    config: Dict[str, Any],
    pallet_length: float,
    pallet_width: float,
    pallet_height: float,
    bottom_thickness: float,
) -> List[bpy.types.Object]:
    """Create all support blocks in a 3×3 grid arrangement.

    Blocks are positioned between bottom and intermediate boards.
    Three blocks per stringer position.

          ■      ■      ■
          ■      ■      ■
          ■      ■      ■

    Args:
        config: Blocks configuration dict.
        pallet_length: Overall pallet length in mm.
        pallet_width: Overall pallet width in mm.
        pallet_height: Overall pallet height in mm.
        bottom_thickness: Thickness of bottom boards in mm.

    Returns:
        List of created Blender objects.
    """
    block_length = config["width"]   # along pallet length (X) — 145mm
    block_width = config["depth"]    # along pallet width (Y) — 100mm
    block_height = config["height"]  # vertical (Z) — 78mm
    chamfer = config.get("chamfer", 0.0)
    rows = config.get("rows", 3)
    cols = config.get("cols", 3)

    blocks = []

    half_length = pallet_length / 2.0
    half_width = pallet_width / 2.0

    # Z position: bottom_thickness + block_height/2
    z_pos = bottom_thickness + block_height / 2.0

    # Calculate block positions
    # X positions (along length): 3 positions
    if rows == 1:
        x_positions = [0.0]
    else:
        # Blocks are placed at the three transverse stringer positions.
        x_spacing = (pallet_length - block_length) / (rows - 1)
        x_positions = [-half_length + block_length / 2.0 + i * x_spacing for i in range(rows)]

    # Y positions (along width): 3 positions matching stringer positions
    if cols == 1:
        y_positions = [0.0]
    else:
        y_spacing = (pallet_width - block_width) / (cols - 1)
        y_positions = [-half_width + block_width / 2.0 + i * y_spacing for i in range(cols)]

    idx = 0
    for row in range(rows):
        for col in range(cols):
            block = create_single_block(
                name=f"Block_{idx:02d}",
                length=block_length,
                width=block_width,
                height=block_height,
                location=(x_positions[row], y_positions[col], z_pos),
                chamfer_size=chamfer,
            )
            blocks.append(block)
            idx += 1

    return blocks
