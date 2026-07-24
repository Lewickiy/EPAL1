"""Procedural wood material generator for the Euro Pallet.

Creates fully procedural wood materials using ONLY Blender Shader Nodes:
- Noise Texture
- Voronoi Texture
- Noise Texture detail layers
- Color Ramp
- Bump
- Principled BSDF

No external textures or images are used. Materials vary based on pallet state
(NEW, USED, DAMAGED).
"""

import bpy
import random
from typing import Dict, Any, Optional, Tuple


def create_wood_material(
    name: str = "PalletWood",
    config: Optional[Dict[str, Any]] = None,
    state: str = "used",
    seed: int = 0,
) -> bpy.types.Material:
    """Create a fully procedural wood material.

    Args:
        name: Material name.
        config: Material configuration dict with keys:
            - base_color: [r, g, b, a] default colour.
            - roughness: float.
            - noise_scale: float.
            - wood_grain_strength: float.
            - color_variation: float.
        state: Pallet state — 'new', 'used', 'damaged'.
        seed: Random seed for texture variation.

    Returns:
        The created Blender material.
    """
    if config is None:
        config = {}

    rng = random.Random(seed)

    # ── Base colour ────────────────────────────────────────────────────────
    base_color = config.get("base_color", [0.45, 0.30, 0.18, 1.0])
    roughness_base = config.get("roughness", 0.65)
    noise_scale = config.get("noise_scale", 25.0)
    grain_strength = config.get("wood_grain_strength", 0.15)
    color_variation = config.get("color_variation", 0.08)

    # State-based adjustments
    if state == "new":
        roughness_base = max(0.35, roughness_base - 0.15)
        color_variation *= 0.3
    elif state == "damaged":
        roughness_base = min(0.9, roughness_base + 0.15)
        color_variation *= 1.5

    # ── Create material and node tree ────────────────────────────────────────
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    # Clear default nodes
    nodes.clear()

    # ── Output ──────────────────────────────────────────────────────────────
    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (800, 300)

    # ── Principled BSDF ─────────────────────────────────────────────────────
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 300)
    bsdf.inputs["Roughness"].default_value = roughness_base
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

    # ── Wood grain — stretched noise for grain lines ────────────────────────
    grain_noise = nodes.new("ShaderNodeTexNoise")
    grain_noise.location = (-400, 500)
    grain_noise.inputs["Scale"].default_value = noise_scale
    grain_noise.inputs["Detail"].default_value = 6.0
    grain_noise.inputs["Roughness"].default_value = 0.45
    # Blender 4.0+ removed the "W" input — use Mapping offset for seed
    grain_noise.inputs["Lacunarity"].default_value = 2.0 + (seed % 7) * 0.1
    grain_noise.inputs["Distortion"].default_value = 0.0

    # Stretch along X for grain effect via mapping node
    mapping_grain = nodes.new("ShaderNodeMapping")
    mapping_grain.location = (-600, 500)
    mapping_grain.inputs["Scale"].default_value = (1.0, 15.0, 1.0)  # stretch Y for grain lines

    tex_coord_grain = nodes.new("ShaderNodeTexCoord")
    tex_coord_grain.location = (-800, 500)
    links.new(tex_coord_grain.outputs["Object"], mapping_grain.inputs["Vector"])
    links.new(mapping_grain.outputs["Vector"], grain_noise.inputs["Vector"])

    # ── Surface detail noise ────────────────────────────────────────────────
    detail_noise = nodes.new("ShaderNodeTexNoise")
    detail_noise.location = (-400, 200)
    detail_noise.inputs["Scale"].default_value = noise_scale * 2.5
    detail_noise.inputs["Detail"].default_value = 4.0
    detail_noise.inputs["Roughness"].default_value = 0.6
    detail_noise.inputs["Lacunarity"].default_value = 2.0 + (seed % 5) * 0.15
    detail_noise.inputs["Distortion"].default_value = 0.0

    tex_coord_detail = nodes.new("ShaderNodeTexCoord")
    tex_coord_detail.location = (-600, 200)
    links.new(tex_coord_detail.outputs["Object"], detail_noise.inputs["Vector"])

    # ── Voronoi for wood pores ─────────────────────────────────────────────
    voronoi = nodes.new("ShaderNodeTexVoronoi")
    voronoi.location = (-400, 0)
    voronoi.inputs["Scale"].default_value = noise_scale * 0.8
    voronoi.inputs["Randomness"].default_value = 1.0 + (seed % 10) * 0.02
    voronoi.feature = "DISTANCE_TO_EDGE"

    tex_coord_voronoi = nodes.new("ShaderNodeTexCoord")
    tex_coord_voronoi.location = (-600, 0)
    links.new(tex_coord_voronoi.outputs["Object"], voronoi.inputs["Vector"])

    # ── Combine: mix grain + detail ────────────────────────────────────────
    mix_grain = nodes.new("ShaderNodeMix")
    mix_grain.location = (-100, 400)
    mix_grain.data_type = "FLOAT"
    mix_grain.inputs["Factor"].default_value = grain_strength * 0.5
    links.new(grain_noise.outputs["Fac"], mix_grain.inputs["A"])
    links.new(detail_noise.outputs["Fac"], mix_grain.inputs["B"])

    # ── Color Ramp for wood tones ───────────────────────────────────────────
    color_ramp = nodes.new("ShaderNodeValToRGB")
    color_ramp.location = (100, 400)
    color_ramp.color_ramp.interpolation = "EASE"

    # Set up colour stops based on base colour
    stops = color_ramp.color_ramp.elements

    # Remove default second stop and add custom ones
    # Element 0 is at position 0.0 (dark)
    stops[0].position = 0.0
    r, g, b, a = base_color
    dark_factor = 0.55
    stops[0].color = (
        max(0.0, r * dark_factor),
        max(0.0, g * dark_factor),
        max(0.0, b * dark_factor),
        a,
    )

    # Middle stop
    mid = color_ramp.color_ramp.elements.new(0.45)
    mid_factor = 0.85
    mid.color = (
        min(1.0, r * mid_factor),
        min(1.0, g * mid_factor),
        min(1.0, b * mid_factor),
        a,
    )

    # Light stop
    light = color_ramp.color_ramp.elements.new(0.85)
    light_factor = 1.08
    light.color = (
        min(1.0, r * light_factor),
        min(1.0, g * light_factor),
        min(1.0, b * light_factor),
        a,
    )

    links.new(mix_grain.outputs["Result"], color_ramp.inputs["Fac"])
    links.new(color_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # ── Colour variation via Hue/Saturation ─────────────────────────────────
    hue_sat = nodes.new("ShaderNodeHueSaturation")
    hue_sat.location = (300, 400)
    hue_sat.inputs["Hue"].default_value = 0.5 + rng.uniform(-color_variation, color_variation)
    hue_sat.inputs["Saturation"].default_value = 1.0 + rng.uniform(-color_variation * 0.5, color_variation * 0.5)
    hue_sat.inputs["Value"].default_value = 1.0 + rng.uniform(-color_variation * 0.3, color_variation * 0.3)

    # Re-route: mix_grain → color_ramp → hue_sat → bsdf
    # Break existing link and re-route
    for link in list(links):
        if link.to_socket == bsdf.inputs["Base Color"]:
            links.remove(link)

    links.new(color_ramp.outputs["Color"], hue_sat.inputs["Color"])
    links.new(hue_sat.outputs["Color"], bsdf.inputs["Base Color"])

    # ── Bump mapping ────────────────────────────────────────────────────────
    bump = nodes.new("ShaderNodeBump")
    bump.location = (300, 100)
    bump.inputs["Strength"].default_value = 0.12 if state != "new" else 0.05
    bump.inputs["Distance"].default_value = 0.5

    # Combine grain + voronoi for bump
    mix_bump = nodes.new("ShaderNodeMix")
    mix_bump.location = (100, 100)
    mix_bump.data_type = "FLOAT"
    mix_bump.inputs["Factor"].default_value = 0.6
    links.new(grain_noise.outputs["Fac"], mix_bump.inputs["A"])
    links.new(voronoi.outputs["Distance"], mix_bump.inputs["B"])

    links.new(mix_bump.outputs["Result"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # ── Additional surface detail ───────────────────────────────────────────
    # Blender 5.x no longer exposes ShaderNodeTexMusgrave.  A high-detail Noise
    # Texture provides the same role here: deterministic fine variation that is
    # mixed into roughness so used/damaged pallets do not look uniformly flat.
    surface_detail = nodes.new("ShaderNodeTexNoise")
    surface_detail.location = (-400, -200)
    surface_detail.inputs["Scale"].default_value = noise_scale * 3.0
    surface_detail.inputs["Detail"].default_value = 10.0
    surface_detail.inputs["Roughness"].default_value = 0.55
    surface_detail.inputs["Lacunarity"].default_value = 1.8 + (seed % 6) * 0.1
    surface_detail.inputs["Distortion"].default_value = 0.2 + (seed % 8) * 0.03

    tex_coord_surface_detail = nodes.new("ShaderNodeTexCoord")
    tex_coord_surface_detail.location = (-600, -200)
    links.new(tex_coord_surface_detail.outputs["Object"], surface_detail.inputs["Vector"])

    # Mix detail into roughness for subtle variation.
    mix_rough = nodes.new("ShaderNodeMix")
    mix_rough.location = (300, 0)
    mix_rough.data_type = "FLOAT"
    mix_rough.inputs["A"].default_value = roughness_base
    mix_rough.inputs["B"].default_value = min(1.0, roughness_base + 0.1)
    mix_rough.inputs["Factor"].default_value = 0.0
    links.new(surface_detail.outputs["Fac"], mix_rough.inputs["Factor"])
    links.new(mix_rough.outputs["Result"], bsdf.inputs["Roughness"])

    return mat


def create_epal_marking_material() -> bpy.types.Material:
    """Create a dark marking material for EPAL stamps/brands."""
    mat = bpy.data.materials.new(name="EPAL_Marking")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (400, 300)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 300)
    bsdf.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.8
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

    return mat
