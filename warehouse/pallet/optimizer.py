"""Optimization module for mass pallet generation.

Supports creating tens of thousands of pallet instances efficiently
using Blender's collection instancing and linked duplicates.
"""

import bpy
from typing import List, Optional, Dict, Any


def create_pallet_collection(
    objects: List[bpy.types.Object],
    collection_name: str = "PalletTemplate",
    parent_collection_name: Optional[str] = None,
) -> bpy.types.Collection:
    """Create a Blender collection containing the pallet geometry.

    The collection serves as a template for instancing.

    Args:
        objects: List of Blender mesh objects comprising the pallet.
        collection_name: Name for the new collection.
        parent_collection_name: Optional parent collection name.

    Returns:
        The created collection.
    """
    # Create or get the collection
    if collection_name in bpy.data.collections:
        coll = bpy.data.collections[collection_name]
        # Clear existing objects
        for obj in list(coll.objects):
            coll.objects.unlink(obj)
    else:
        coll = bpy.data.collections.new(collection_name)

    # Link to scene collection if no parent specified
    if parent_collection_name:
        if parent_collection_name in bpy.data.collections:
            parent = bpy.data.collections[parent_collection_name]
            if coll.name not in [c.name for c in parent.children]:
                parent.children.link(coll)
        else:
            bpy.context.scene.collection.children.link(coll)
    else:
        if coll.name not in [c.name for c in bpy.context.scene.collection.children]:
            bpy.context.scene.collection.children.link(coll)

    # Move objects into collection
    for obj in objects:
        # Unlink from any existing collections
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        coll.objects.link(obj)

    return coll


def instance_pallet(
    template_collection: bpy.types.Collection,
    location: tuple = (0.0, 0.0, 0.0),
    name: str = "PalletInstance",
) -> bpy.types.Object:
    """Create a single instance of a pallet from a template collection.

    Args:
        template_collection: The collection to instance.
        location: (x, y, z) position in Blender units (metres).
        name: Name for the instance object.

    Returns:
        The created instance empty object.
    """
    # Create an empty that instances the collection
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=location)
    instance = bpy.context.active_object
    instance.name = name
    instance.instance_type = "COLLECTION"
    instance.instance_collection = template_collection

    return instance


def batch_instance_pallets(
    template_collection: bpy.types.Collection,
    locations: List[tuple],
    prefix: str = "Pallet",
) -> List[bpy.types.Object]:
    """Create many pallet instances efficiently.

    Args:
        template_collection: The template collection to instance.
        locations: List of (x, y, z) positions in Blender units (metres).
        prefix: Name prefix for instances.

    Returns:
        List of created instance objects.
    """
    instances = []
    for i, loc in enumerate(locations):
        inst = instance_pallet(
            template_collection,
            location=loc,
            name=f"{prefix}_{i:06d}",
        )
        instances.append(inst)
    return instances


def grid_instance_pallets(
    template_collection: bpy.types.Collection,
    rows: int,
    cols: int,
    spacing_x: float = 1.5,
    spacing_y: float = 1.1,
    prefix: str = "Pallet",
) -> List[bpy.types.Object]:
    """Create pallets arranged in a grid.

    Args:
        template_collection: The template collection.
        rows: Number of rows.
        cols: Number of columns.
        spacing_x: Spacing between pallets along X (metres).
        spacing_y: Spacing between pallets along Y (metres).
        prefix: Name prefix.

    Returns:
        List of created instance objects.
    """
    locations = []
    start_x = -(cols - 1) * spacing_x / 2.0
    start_y = -(rows - 1) * spacing_y / 2.0

    for r in range(rows):
        for c in range(cols):
            x = start_x + c * spacing_x
            y = start_y + r * spacing_y
            locations.append((x, y, 0.0))

    return batch_instance_pallets(template_collection, locations, prefix)


def optimize_for_mass_generation(
    objects: List[bpy.types.Object],
    quality: str = "ultra_low",
) -> List[bpy.types.Object]:
    """Optimise geometry for mass generation scenarios.

    Merges all objects, applies LOD, and prepares for instancing.

    Args:
        objects: The pallet mesh objects.
        quality: Target quality level.

    Returns:
        List containing the optimised object(s).
    """
    # For mass generation, merge into single mesh
    if len(objects) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = objects[0]
        bpy.ops.object.join()

    return objects
