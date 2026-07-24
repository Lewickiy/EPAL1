"""Level of Detail (LOD) module for the Euro Pallet.

Generates multiple quality levels of the pallet geometry:
- HIGH:   10,000–30,000 polygons (presentations, renders)
- MEDIUM: 2,000–5,000 polygons (demonstration scenes)
- LOW:    300–1,000 polygons (large warehouses)
- ULTRA_LOW: 50–300 polygons (massive simulations)
"""

import bpy
from typing import Dict, List, Tuple


def apply_lod_to_objects(
    objects: List[bpy.types.Object],
    quality: str,
    apply_modifiers: bool = True,
) -> int:
    """Apply LOD reduction to a list of objects.

    Uses decimate modifiers, edge collapse, and simplification
    to achieve target polygon counts.

    Args:
        objects: List of Blender objects to process.
        quality: Quality level — 'high', 'medium', 'low', 'ultra_low'.
        apply_modifiers: Whether to apply modifiers after adding them.

    Returns:
        Total polygon count after LOD processing.
    """
    if quality == "high":
        return _lod_high(objects, apply_modifiers)
    elif quality == "medium":
        return _lod_medium(objects, apply_modifiers)
    elif quality == "low":
        return _lod_low(objects, apply_modifiers)
    elif quality == "ultra_low":
        return _lod_ultra_low(objects, apply_modifiers)
    else:
        raise ValueError(f"Unknown quality level: {quality}")


def _lod_high(objects: List[bpy.types.Object], apply: bool) -> int:
    """HIGH quality: subdivision for smooth, detailed geometry.

    Applies a Subdivision Surface modifier (Simple mode, level 3)
    to increase polygon count into the 10k–30k range while
    preserving hard edges for industrial realism.
    """
    for obj in objects:
        if obj.type != "MESH":
            continue
        bpy.context.view_layer.objects.active = obj

        # Subdivision surface — Simple mode keeps sharp edges
        mod = obj.modifiers.new(name="LOD_Subdiv", type="SUBSURF")
        mod.subdivision_type = "SIMPLE"
        mod.levels = 3
        mod.render_levels = 3

        if apply:
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except RuntimeError:
                pass

    return _count_polygons(objects)


def _lod_medium(objects: List[bpy.types.Object], apply: bool) -> int:
    """MEDIUM quality: moderate decimation."""
    ratio = 0.35  # keep 35% of faces
    _apply_decimate(objects, ratio, apply)
    return _count_polygons(objects)


def _lod_low(objects: List[bpy.types.Object], apply: bool) -> int:
    """LOW quality: aggressive decimation."""
    ratio = 0.10  # keep 10% of faces
    _apply_decimate(objects, ratio, apply)
    return _count_polygons(objects)


def _lod_ultra_low(objects: List[bpy.types.Object], apply: bool) -> int:
    """ULTRA LOW quality: extreme simplification — merge into a single mesh."""
    ratio = 0.03  # keep 3% of faces
    _apply_decimate(objects, ratio, apply)

    # For ultra low, merge all objects into one for minimal draw calls
    if len(objects) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            if obj.name in bpy.data.objects:
                obj.select_set(True)

        # Find a valid active object
        selected = [o for o in objects if o.name in bpy.data.objects]
        if len(selected) > 1:
            bpy.context.view_layer.objects.active = selected[0]
            bpy.ops.object.join()

            # After join, selected[0] is the merged result; other objects are gone
            # Clean up stale references
            objects[:] = [selected[0]]

            # Remove interior faces after joining
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.mesh.remove_doubles(threshold=0.002)
            bpy.ops.object.mode_set(mode="OBJECT")

    return _count_polygons(objects)


def _apply_decimate(
    objects: List[bpy.types.Object],
    ratio: float,
    apply: bool,
):
    """Apply a decimate modifier to each object.

    Args:
        objects: Objects to decimate.
        ratio: Fraction of faces to keep (0.0–1.0).
        apply: Whether to apply the modifier immediately.
    """
    for obj in objects:
        if obj.type != "MESH":
            continue

        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new(name="LOD_Decimate", type="DECIMATE")
        mod.ratio = ratio
        mod.use_collapse_triangulate = True

        if apply:
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except RuntimeError:
                pass  # Modifier may fail on very simple geometry


def _count_polygons(objects: List[bpy.types.Object]) -> int:
    """Count total polygons across all objects."""
    total = 0
    for obj in objects:
        if obj.type == "MESH":
            total += len(obj.data.polygons)
    return total


def get_polygon_targets() -> Dict[str, Tuple[int, int]]:
    """Return target polygon ranges for each quality level.

    Returns:
        Dict mapping quality level to (min, max) polygon count.
    """
    return {
        "high": (10000, 30000),
        "medium": (2000, 5000),
        "low": (300, 1000),
        "ultra_low": (50, 300),
    }
