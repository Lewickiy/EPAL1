"""Configuration module for the Euro Pallet generator.

Provides parameterized configuration with support for JSON/YAML files.
All dimensions in millimetres.
"""

import json
import os
from copy import deepcopy
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class PalletStandard(Enum):
    EPAL_1 = "EPAL_1"
    EPAL_2 = "EPAL_2"
    EPAL_3 = "EPAL_3"


class PalletState(Enum):
    NEW = "new"
    USED = "used"
    DAMAGED = "damaged"


class QualityLevel(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    ULTRA_LOW = "ultra_low"


# ── Default EPAL 1 dimensions (mm) ──────────────────────────────────────────

EPAL_1_DEFAULTS: Dict[str, Any] = {
    "name": "EPAL_1",
    "length": 1200.0,
    "width": 800.0,
    "height": 144.0,

    # Top deck boards (5 boards across the length)
    "top_boards": {
        "count": 5,
        "thickness": 22.0,
        "widths": [145.0, 100.0, 145.0, 100.0, 145.0],  # outer-inner-outer pattern
        "chamfer_top": 2.0,
    },

    # Intermediate stringers (3 boards along the length)
    "stringers": {
        "count": 3,
        "thickness": 22.0,
        "width": 145.0,
    },

    # Bottom deck boards (3 boards across the length)
    "bottom_boards": {
        "count": 3,
        "thickness": 22.0,
        "width": 145.0,
        "chamfer_bottom": 2.0,
    },

    # Support blocks (9 blocks, 3×3 grid)
    "blocks": {
        "count": 9,
        "height": 78.0,
        "width": 145.0,
        "depth": 100.0,
        "chamfer": 3.0,
        "rows": 3,
        "cols": 3,
    },

    # Material settings
    "material": {
        "base_color": [0.45, 0.30, 0.18, 1.0],
        "roughness": 0.65,
        "noise_scale": 25.0,
        "wood_grain_strength": 0.15,
        "color_variation": 0.08,
    },
}

EPAL_2_DEFAULTS: Dict[str, Any] = {
    "name": "EPAL_2",
    "length": 1200.0,
    "width": 1000.0,
    "height": 144.0,
    "top_boards": {
        "count": 6,
        "thickness": 22.0,
        "widths": [145.0, 100.0, 145.0, 100.0, 145.0, 100.0],
        "chamfer_top": 2.0,
    },
    "stringers": {
        "count": 3,
        "thickness": 22.0,
        "width": 145.0,
    },
    "bottom_boards": {
        "count": 3,
        "thickness": 22.0,
        "width": 145.0,
        "chamfer_bottom": 2.0,
    },
    "blocks": {
        "count": 9,
        "height": 78.0,
        "width": 145.0,
        "depth": 100.0,
        "chamfer": 3.0,
        "rows": 3,
        "cols": 3,
    },
    "material": {
        "base_color": [0.45, 0.30, 0.18, 1.0],
        "roughness": 0.65,
        "noise_scale": 25.0,
        "wood_grain_strength": 0.15,
        "color_variation": 0.08,
    },
}


@dataclass
class PalletConfig:
    """Configuration for a single pallet instance."""

    standard: PalletStandard = PalletStandard.EPAL_1
    quality: QualityLevel = QualityLevel.MEDIUM
    state: PalletState = PalletState.USED

    # Override dimensions (mm)
    length: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None

    # Sub-configurations
    top_boards: Dict[str, Any] = field(default_factory=dict)
    stringers: Dict[str, Any] = field(default_factory=dict)
    bottom_boards: Dict[str, Any] = field(default_factory=dict)
    blocks: Dict[str, Any] = field(default_factory=dict)
    material: Dict[str, Any] = field(default_factory=dict)

    # Export settings
    export_path: str = "exports"
    export_formats: list = field(default_factory=lambda: ["blend", "fbx", "obj"])

    # Scene settings
    clean_scene: bool = True
    verbose: bool = True

    def __post_init__(self):
        self._resolve_defaults()

    def _resolve_defaults(self):
        """Merge defaults for the selected standard with any overrides."""
        if self.standard == PalletStandard.EPAL_1:
            defaults = deepcopy(EPAL_1_DEFAULTS)
        elif self.standard == PalletStandard.EPAL_2:
            defaults = deepcopy(EPAL_2_DEFAULTS)
        else:
            defaults = deepcopy(EPAL_1_DEFAULTS)

        # Override dimensions if provided
        if self.length is not None:
            defaults["length"] = self.length
        if self.width is not None:
            defaults["width"] = self.width
        if self.height is not None:
            defaults["height"] = self.height

        # Merge sub-configs
        if self.top_boards:
            defaults["top_boards"].update(self.top_boards)
        if self.stringers:
            defaults["stringers"].update(self.stringers)
        if self.bottom_boards:
            defaults["bottom_boards"].update(self.bottom_boards)
        if self.blocks:
            defaults["blocks"].update(self.blocks)
        if self.material:
            defaults["material"].update(self.material)

        # Store resolved values
        self._resolved = defaults

    @property
    def dims(self) -> Dict[str, float]:
        """Resolved overall dimensions in mm."""
        r = self._resolved
        return {"length": r["length"], "width": r["width"], "height": r["height"]}

    @property
    def top_config(self) -> Dict[str, Any]:
        return self._resolved["top_boards"]

    @property
    def stringer_config(self) -> Dict[str, Any]:
        return self._resolved["stringers"]

    @property
    def bottom_config(self) -> Dict[str, Any]:
        return self._resolved["bottom_boards"]

    @property
    def block_config(self) -> Dict[str, Any]:
        return self._resolved["blocks"]

    @property
    def material_config(self) -> Dict[str, Any]:
        return self._resolved["material"]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "standard": self.standard.value,
            "quality": self.quality.value,
            "state": self.state.value,
            "dimensions": self.dims,
            "top_boards": self.top_config,
            "stringers": self.stringer_config,
            "bottom_boards": self.bottom_config,
            "blocks": self.block_config,
            "material": self.material_config,
            "export_path": self.export_path,
            "export_formats": self.export_formats,
            "clean_scene": self.clean_scene,
            "verbose": self.verbose,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PalletConfig":
        """Create config from a dictionary (e.g. from JSON/YAML)."""
        standard = PalletStandard(data.get("standard", "EPAL_1"))
        quality = QualityLevel(data.get("quality", "medium"))
        state = PalletState(data.get("state", "used"))

        dims = data.get("dimensions", {})
        return cls(
            standard=standard,
            quality=quality,
            state=state,
            length=dims.get("length"),
            width=dims.get("width"),
            height=dims.get("height"),
            top_boards=data.get("top_boards", {}),
            stringers=data.get("stringers", {}),
            bottom_boards=data.get("bottom_boards", {}),
            blocks=data.get("blocks", {}),
            material=data.get("material", {}),
            export_path=data.get("export_path", "exports"),
            export_formats=data.get("export_formats", ["blend", "fbx", "obj"]),
            clean_scene=data.get("clean_scene", True),
            verbose=data.get("verbose", True),
        )

    @classmethod
    def from_json(cls, filepath: str) -> "PalletConfig":
        """Load configuration from a JSON file."""
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        pallet_data = data.get("pallet", data)
        return cls.from_dict(pallet_data)

    @classmethod
    def from_yaml(cls, filepath: str) -> "PalletConfig":
        """Load configuration from a YAML file (requires PyYAML)."""
        try:
            import yaml
        except ImportError:
            raise ImportError(
                "PyYAML is required for YAML config files. "
                "Install with: pip install pyyaml"
            )
        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        pallet_data = data.get("pallet", data)
        return cls.from_dict(pallet_data)

    @classmethod
    def from_file(cls, filepath: str) -> "PalletConfig":
        """Auto-detect format and load configuration."""
        ext = os.path.splitext(filepath)[1].lower()
        if ext in (".yaml", ".yml"):
            return cls.from_yaml(filepath)
        elif ext == ".json":
            return cls.from_json(filepath)
        else:
            raise ValueError(f"Unsupported config format: {ext}. Use .json or .yaml")

    def validate(self) -> bool:
        """Validate configuration parameters."""
        errors = []
        dims = self.dims
        if dims["length"] <= 0:
            errors.append("length must be positive")
        if dims["width"] <= 0:
            errors.append("width must be positive")
        if dims["height"] <= 0:
            errors.append("height must be positive")

        tc = self.top_config
        if tc["count"] < 1:
            errors.append("top_boards count must be >= 1")
        if tc["thickness"] <= 0:
            errors.append("top_boards thickness must be positive")

        sc = self.stringer_config
        if sc["count"] < 1:
            errors.append("stringers count must be >= 1")

        bc = self.bottom_config
        if bc["count"] < 1:
            errors.append("bottom_boards count must be >= 1")

        blk = self.block_config
        if blk["count"] < 1:
            errors.append("blocks count must be >= 1")

        total_height = (
            tc["thickness"] + sc["thickness"] + bc["thickness"] + blk["height"]
        )
        if abs(total_height - dims["height"]) > 0.5:
            errors.append(
                f"Sum of component heights ({total_height:.1f} mm) "
                f"does not match configured height ({dims['height']:.1f} mm)"
            )

        if errors:
            raise ValueError("Configuration validation failed:\n  - " + "\n  - ".join(errors))
        return True


def create_default_config() -> PalletConfig:
    """Create a default EPAL 1 configuration."""
    return PalletConfig(
        standard=PalletStandard.EPAL_1,
        quality=QualityLevel.MEDIUM,
        state=PalletState.USED,
    )
