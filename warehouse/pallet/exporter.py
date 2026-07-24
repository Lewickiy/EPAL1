"""Export module for the Euro Pallet.

Exports pallet geometry in multiple formats:
- .blend (all quality levels)
- .fbx (medium)
- .obj (low, ultra_low)
"""

import bpy
import os
from typing import List, Optional


def ensure_export_dir(path: str) -> str:
    """Ensure export directory exists and return absolute path."""
    abs_path = os.path.abspath(path)
    os.makedirs(abs_path, exist_ok=True)
    return abs_path


def export_blend(
    objects: List[bpy.types.Object],
    filepath: str,
):
    """Export to .blend format — only the specified objects.

    Temporarily unlinks all non-target objects from the scene collection,
    saves the file, then restores them. This ensures the .blend contains
    ONLY the pallet geometry and opens correctly with objects visible.

    Args:
        objects: Objects to include in export.
        filepath: Output .blend file path.
    """
    scene = bpy.context.scene

    # Remember which objects are in the scene
    all_scene_objects = list(scene.objects)
    target_set = set(objects)

    # Temporarily unlink non-target objects
    unlinked = []
    for obj in all_scene_objects:
        if obj not in target_set and obj.name in bpy.data.objects:
            unlinked.append(obj)
            for coll in list(obj.users_collection):
                coll.objects.unlink(obj)

    # Save
    bpy.ops.wm.save_as_mainfile(filepath=filepath)

    # Restore unlinked objects to the scene collection
    for obj in unlinked:
        if obj.name in bpy.data.objects:
            scene.collection.objects.link(obj)


def export_fbx(
    objects: List[bpy.types.Object],
    filepath: str,
    apply_modifiers: bool = True,
):
    """Export to .fbx format.

    Args:
        objects: Objects to export.
        filepath: Output .fbx file path.
        apply_modifiers: Whether to apply modifiers before export.
    """
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)

    bpy.ops.export_scene.fbx(
        filepath=filepath,
        use_selection=True,
        apply_scale_options="FBX_SCALE_NONE",
        use_mesh_modifiers=apply_modifiers,
        mesh_smooth_type="FACE",
        axis_forward="-Z",
        axis_up="Y",
    )


def export_obj(
    objects: List[bpy.types.Object],
    filepath: str,
    apply_modifiers: bool = True,
):
    """Export to .obj format.

    Args:
        objects: Objects to export.
        filepath: Output .obj file path.
        apply_modifiers: Whether to apply modifiers before export.
    """
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)

    bpy.ops.wm.obj_export(
        filepath=filepath,
        export_selected_objects=True,
        export_materials=True,
        apply_modifiers=apply_modifiers,
        forward_axis="NEGATIVE_Z",
        up_axis="Y",
    )


def export_all_formats(
    objects: List[bpy.types.Object],
    export_dir: str = "output",
    formats: Optional[List[str]] = None,
    quality_suffix: str = "",
) -> List[str]:
    """Export pallet geometry in all requested formats.

    Args:
        objects: Objects to export.
        export_dir: Output directory.
        formats: List of formats — 'blend', 'fbx', 'obj'.
        quality_suffix: Quality level name for filename (e.g., 'high', 'low').

    Returns:
        List of exported file paths.
    """
    if formats is None:
        formats = ["blend", "fbx", "obj"]

    export_dir = ensure_export_dir(export_dir)
    exported = []

    suffix = f"_{quality_suffix}" if quality_suffix else ""

    for fmt in formats:
        if fmt == "blend":
            path = os.path.join(export_dir, f"pallet{suffix}.blend")
            export_blend(objects, path)
            exported.append(path)

        elif fmt == "fbx":
            path = os.path.join(export_dir, f"pallet{suffix}.fbx")
            export_fbx(objects, path)
            exported.append(path)

        elif fmt == "obj":
            path = os.path.join(export_dir, f"pallet{suffix}.obj")
            export_obj(objects, path)
            exported.append(path)

    return exported


def validate_export(filepath: str) -> bool:
    """Validate that an exported file exists and is non-empty.

    Args:
        filepath: Path to the exported file.

    Returns:
        True if file exists and has non-zero size.
    """
    if not os.path.exists(filepath):
        return False
    return os.path.getsize(filepath) > 0
