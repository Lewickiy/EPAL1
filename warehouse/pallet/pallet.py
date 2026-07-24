"""Main Euro Pallet generator module.

Orchestrates the full pallet generation pipeline:
1. Load configuration
2. Validate parameters
3. Generate geometry (boards + blocks)
4. Validate geometry
5. Generate materials
6. Validate materials
7. Generate LOD variants
8. Export
9. Validate export
10. Clean scene
"""

import bpy
import os
import time
from typing import Dict, Any, List, Optional

from warehouse.pallet.config import PalletConfig, create_default_config
from warehouse.pallet.boards import create_top_boards, create_stringers, create_bottom_boards
from warehouse.pallet.blocks import create_blocks
from warehouse.pallet.materials import create_wood_material
from warehouse.pallet.lod import apply_lod_to_objects, get_polygon_targets
from warehouse.pallet.optimizer import optimize_for_mass_generation
from warehouse.pallet.exporter import export_all_formats, render_preview, validate_export


class EuroPallet:
    """Procedural EPAL Euro Pallet generator.

    Generates a complete, realistic 3D model of a standard EPAL pallet
    with configurable dimensions, material states, and LOD levels.

    Usage:
        pallet = EuroPallet(config)
        pallet.generate()
    """

    def __init__(self, config: Optional[PalletConfig] = None):
        """Initialise the pallet generator.

        Args:
            config: PalletConfig instance. Uses defaults if None.
        """
        self.config = config or create_default_config()
        self.all_objects: List[bpy.types.Object] = []
        self.material: Optional[bpy.types.Material] = None

        # Logging
        self.verbose = self.config.verbose
        self._log_lines: List[str] = []

    # ── Logging helpers ──────────────────────────────────────────────────────

    def _log(self, message: str, level: str = "INFO"):
        """Log a message."""
        line = f"[{level}] {message}"
        self._log_lines.append(line)
        if self.verbose:
            print(f"  {message}")

    def _log_header(self, title: str):
        """Print a section header."""
        sep = "=" * 48
        print(sep)
        print(f"  {title}")
        print(sep)

    def _log_separator(self):
        """Print a separator line."""
        print("-" * 48)

    def _log_success(self, message: str = "SUCCESS"):
        """Print a success indicator."""
        print(f"  {message}")

    # ── Pipeline steps ───────────────────────────────────────────────────────

    def step_load_config(self) -> PalletConfig:
        """Step 1: Load and resolve configuration."""
        self._log("Loading configuration...")
        config = self.config
        config.validate()
        self._log(f"  Standard: {config.standard.value}")
        self._log(f"  Dimensions: {config.dims['length']}×{config.dims['width']}×{config.dims['height']} mm")
        self._log(f"  Quality: {config.quality.value}")
        self._log(f"  State: {config.state.value}")
        self._log_success()
        return config

    def step_validate_params(self):
        """Step 2: Validate parameters."""
        self._log("Validating parameters...")
        self.config.validate()
        self._log_success()

    def step_generate_geometry(self) -> List[bpy.types.Object]:
        """Step 3: Generate all pallet geometry."""
        self._log("Generating geometry...")

        cfg = self.config
        dims = cfg.dims

        # Clear scene
        _clear_scene()

        objects = []

        # 1. Bottom boards
        self._log("  Creating bottom boards...")
        bottom = create_bottom_boards(
            cfg.bottom_config, dims["length"], dims["width"], dims["height"]
        )
        objects.extend(bottom)

        # 2. Support blocks
        self._log("  Creating support blocks...")
        blocks = create_blocks(
            cfg.block_config,
            dims["length"],
            dims["width"],
            dims["height"],
            cfg.bottom_config["thickness"],
        )
        objects.extend(blocks)

        # 3. Intermediate stringers
        self._log("  Creating stringers...")
        stringers = create_stringers(
            cfg.stringer_config,
            dims["length"],
            dims["width"],
            dims["height"],
            bottom_thickness=cfg.bottom_config["thickness"],
            block_height=cfg.block_config["height"],
        )
        objects.extend(stringers)

        # 4. Top boards
        self._log("  Creating top boards...")
        top = create_top_boards(
            cfg.top_config, dims["length"], dims["width"], dims["height"]
        )
        objects.extend(top)

        self.all_objects = objects
        poly_count = sum(len(obj.data.polygons) for obj in objects if obj.type == "MESH")
        self._log(f"  Total objects: {len(objects)}")
        self._log(f"  Total polygons: {poly_count}")
        self._log_success()
        return objects

    def step_validate_geometry(self):
        """Step 4: Validate generated geometry."""
        self._log("Validating geometry...")

        assert len(self.all_objects) > 0, "No geometry generated"

        for obj in self.all_objects:
            assert obj.type == "MESH", f"Object {obj.name} is not a mesh"
            assert len(obj.data.vertices) >= 8, f"Object {obj.name} has too few vertices"

        # Verify bottom of pallet is at Z=0
        min_z = float("inf")
        for obj in self.all_objects:
            for v in obj.data.vertices:
                world_co = obj.matrix_world @ v.co
                if world_co.z < min_z:
                    min_z = world_co.z

        # min_z should be very close to 0 (within tolerance)
        min_z_mm = min_z * 1000.0
        assert abs(min_z_mm) < 1.0, (
            f"Pallet bottom is not at Z=0 (found at Z={min_z_mm:.2f} mm)"
        )
        self._log(f"  Bottom surface Z = {min_z_mm:.2f} mm (expected 0)")
        self._log_success()

    def step_generate_materials(self):
        """Step 5: Generate and assign materials."""
        self._log("Generating materials...")

        cfg = self.config
        state = cfg.state.value

        # Create main wood material
        mat = create_wood_material(
            name="PalletWood",
            config=cfg.material_config,
            state=state,
            seed=hash(cfg.standard.value) % 10000,
        )
        self.material = mat

        # Assign material to all objects
        for obj in self.all_objects:
            if obj.type == "MESH" and obj.data.materials:
                obj.data.materials[0] = mat
            elif obj.type == "MESH":
                obj.data.materials.append(mat)

        self._log(f"  Material: {mat.name}")
        self._log(f"  State: {state}")
        self._log_success()

    def step_validate_materials(self):
        """Step 6: Validate materials."""
        self._log("Validating materials...")

        assert self.material is not None, "No material generated"
        assert self.material.use_nodes, "Material does not use nodes"

        # Check that all objects have the material
        for obj in self.all_objects:
            if obj.type == "MESH":
                assert len(obj.data.materials) > 0, f"Object {obj.name} has no material"
                mat_slot = obj.data.materials[0]
                assert mat_slot is not None, f"Object {obj.name} has empty material slot"

        self._log_success()

    def step_generate_lod(self) -> Dict[str, List[bpy.types.Object]]:
        """Step 7: Generate LOD variants.

        Duplicates materialized objects so all LOD levels retain materials.
        """
        self._log("Generating LOD...")

        lod_variants = {}

        for quality in ["high", "medium", "low", "ultra_low"]:
            if quality == "high":
                # HIGH uses current objects (already materialized)
                poly_count = apply_lod_to_objects(self.all_objects, quality, apply_modifiers=True)
                lod_variants[quality] = list(self.all_objects)
            else:
                # Duplicate materialized objects for this LOD level
                dupes = _duplicate_objects(self.all_objects)
                poly_count = apply_lod_to_objects(dupes, quality, apply_modifiers=True)
                # _lod_ultra_low may join objects — refresh the list after join
                dupes = [obj for obj in dupes if obj.name in bpy.data.objects]
                lod_variants[quality] = dupes

            targets = get_polygon_targets()
            min_t, max_t = targets[quality]
            self._log(f"  {quality.upper()}: {poly_count} polygons (target: {min_t}–{max_t})")

        self._log_success()
        return lod_variants

    def step_export(self, lod_variants: Dict[str, List[bpy.types.Object]]) -> List[str]:
        """Step 8: Export — maps each quality level to its required format.

        Spec-mandated mapping:
            HIGH      → pallet_high.blend
            MEDIUM    → pallet_medium.fbx
            LOW       → pallet_low.obj
            ULTRA_LOW → pallet_ultra_low.obj
        """
        self._log("Exporting model...")

        export_dir = self.config.export_path

        # Quality → format mapping per specification
        quality_format_map = {
            "high": ["blend"],
            "medium": ["fbx"],
            "low": ["obj"],
            "ultra_low": ["obj"],
        }

        exported = []

        for quality, objects in lod_variants.items():
            formats = quality_format_map.get(quality, ["obj"])
            paths = export_all_formats(
                objects,
                export_dir=export_dir,
                formats=formats,
                quality_suffix=quality,
            )
            exported.extend(paths)
            for p in paths:
                self._log(f"  Exported: {p}")

        self._log_success()
        return exported

    def step_render(self, objects: List[bpy.types.Object]) -> str:
        """Render a preview image to the root renders directory."""
        self._log("Rendering preview...")
        filepath = render_preview(objects, render_dir="renders")
        self._log(f"  Rendered: {filepath}")
        self._log_success()
        return filepath

    def step_validate_export(self, exported_files: List[str]):
        """Step 9: Validate exported files."""
        self._log("Export validation...")

        for filepath in exported_files:
            if not validate_export(filepath):
                raise RuntimeError(f"Export validation failed: {filepath}")
            size_kb = os.path.getsize(filepath) / 1024.0
            self._log(f"  Validated: {os.path.basename(filepath)} ({size_kb:.1f} KB)")

        self._log_success()

    def step_clean_scene(self):
        """Step 10: Clean the Blender scene."""
        self._log("Cleaning scene...")
        _clear_scene()
        self._log_success()

    # ── Main pipeline ────────────────────────────────────────────────────────

    def generate(self) -> Dict[str, Any]:
        """Run the full pallet generation pipeline.

        Returns:
            Dict containing generation results and statistics.
        """
        self._log_header("EURO PALLET GENERATOR")
        start_time = time.time()

        try:
            # Step 1: Load config
            self._log_separator()
            self.step_load_config()

            # Step 2: Validate parameters
            self._log_separator()
            self.step_validate_params()

            # Step 3: Generate geometry
            self._log_separator()
            self.step_generate_geometry()

            # Step 4: Validate geometry
            self._log_separator()
            self.step_validate_geometry()

            # Step 5: Generate materials
            self._log_separator()
            self.step_generate_materials()

            # Step 6: Validate materials
            self._log_separator()
            self.step_validate_materials()

            # Step 7: Generate LOD
            self._log_separator()
            lod_variants = self.step_generate_lod()

            # Step 8: Export
            self._log_separator()
            exported_files = self.step_export(lod_variants)

            # Step 9: Validate export
            self._log_separator()
            self.step_validate_export(exported_files)

            # Render preview to root renders/ directory
            self._log_separator()
            render_file = self.step_render(lod_variants["high"])

            # Step 10: Clean scene
            self._log_separator()
            self.step_clean_scene()

            elapsed = time.time() - start_time
            self._log_header("PROJECT COMPLETED SUCCESSFULLY")
            print(f"  Time: {elapsed:.2f}s")
            print()

            return {
                "success": True,
                "objects": len(self.all_objects),
                "lod_variants": list(lod_variants.keys()),
                "exported": exported_files,
                "rendered": render_file,
                "elapsed": elapsed,
            }

        except Exception as e:
            self._log(f"ERROR: {e}", level="ERROR")
            self._log_header("PROJECT FAILED")
            raise

    def generate_mass(
        self,
        count: int = 100,
        spacing_x: float = 1.5,
        spacing_y: float = 1.1,
    ) -> List[bpy.types.Object]:
        """Generate a massive number of pallet instances.

        Args:
            count: Number of pallets to generate.
            spacing_x: Spacing between pallets along X (metres).
            spacing_y: Spacing between pallets along Y (metres).

        Returns:
            List of instance objects.
        """
        from warehouse.pallet.optimizer import (
            create_pallet_collection,
            grid_instance_pallets,
        )

        # Generate template geometry
        self.step_generate_geometry()

        # Optimise for mass generation
        quality = self.config.quality.value
        from warehouse.pallet.optimizer import optimize_for_mass_generation
        optimize_for_mass_generation(self.all_objects, quality)

        # Create template collection
        coll = create_pallet_collection(self.all_objects, "PalletTemplate")

        # Calculate grid dimensions
        import math
        cols = int(math.sqrt(count))
        rows = int(math.ceil(count / cols))

        instances = grid_instance_pallets(
            coll,
            rows=rows,
            cols=cols,
            spacing_x=spacing_x,
            spacing_y=spacing_y,
        )

        return instances


# ── Scene helpers ────────────────────────────────────────────────────────────

def _clear_scene():
    """Remove all objects from the current scene."""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def _duplicate_objects(objects: List[bpy.types.Object]) -> List[bpy.types.Object]:
    """Create full duplicates of objects (not linked).

    Args:
        objects: Objects to duplicate.

    Returns:
        List of duplicated objects.
    """
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)

    bpy.ops.object.duplicate(linked=False)
    dupes = list(bpy.context.selected_objects)
    bpy.ops.object.select_all(action="DESELECT")
    return dupes
