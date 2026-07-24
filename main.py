#!/usr/bin/env python3
"""Euro Pallet Generator — Entry Point.

Usage:
    blender --background --python main.py

This script generates a complete EPAL 1 Euro Pallet 3D model
with configurable quality levels, material states, and export formats.

All parameters are controlled via config/pallet_config.json
or through environment variables.
"""

import os
import sys
import json

# Ensure the project root is on the Python path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Keep relative config/export/render paths anchored to the project root.
os.chdir(PROJECT_ROOT)

# Import Blender's Python API
try:
    import bpy
except ImportError as e:
    print("=" * 48)
    print("  ERROR: Blender's bpy module not found.")
    print("  This script must be run inside Blender:")
    print("    blender --background --python main.py")
    print("=" * 48)
    raise


def find_config_file() -> str:
    """Find the configuration file.

    Search order:
    1. Environment variable PALLET_CONFIG
    2. config/pallet_config.json
    3. config/pallet_config.yaml

    Returns:
        Path to the config file, or None if not found.
    """
    env_path = os.environ.get("PALLET_CONFIG")
    if env_path and os.path.exists(env_path):
        return env_path

    json_path = os.path.join(PROJECT_ROOT, "config", "pallet_config.json")
    if os.path.exists(json_path):
        return json_path

    yaml_path = os.path.join(PROJECT_ROOT, "config", "pallet_config.yaml")
    if os.path.exists(yaml_path):
        return yaml_path

    return None


def main():
    """Main entry point — run the pallet generator."""

    from warehouse.pallet.config import PalletConfig, PalletStandard, QualityLevel, PalletState
    from warehouse.pallet.pallet import EuroPallet

    # ── Load configuration ───────────────────────────────────────────────────
    config_path = find_config_file()

    if config_path:
        print(f"  Loading config from: {config_path}")
        config = PalletConfig.from_file(config_path)
    else:
        print("  Using default configuration (EPAL 1, medium quality, used state)")
        config = PalletConfig(
            standard=PalletStandard.EPAL_1,
            quality=QualityLevel.MEDIUM,
            state=PalletState.USED,
        )

    # ── Generate pallet ──────────────────────────────────────────────────────
    pallet = EuroPallet(config)
    result = pallet.generate()

    return result


if __name__ == "__main__":
    main()
