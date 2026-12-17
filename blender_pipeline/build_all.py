"""
Master Headless Blender Build Entrypoint (`blender --background --python blender_pipeline/build_all.py`).

Ensures PBR textures exist, builds `public/models/chaoshi_campus.glb`,
and (once Subtask 3 adds `build_classroom.py`) builds `public/models/chaoshi_classroom.glb`.
"""

from __future__ import annotations

import sys
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from build_campus import PUBLIC_MODELS_DIR, build_phase1_campus  # noqa: E402
import generate_textures  # noqa: E402


def main() -> None:
    manifest = PIPELINE_DIR / ".cache" / "textures" / "manifest.json"
    if not manifest.exists():
        print("[build_all] Texture cache missing; baking PBR textures first...")
        generate_textures.generate_all_textures()

    campus_glb = PUBLIC_MODELS_DIR / "chaoshi_campus.glb"
    slot = build_phase1_campus(campus_glb)
    print(f"[build_all] Successfully built {campus_glb} ({campus_glb.stat().st_size / (1024 * 1024):.2f} MB)")
    print(f"[build_all] Showcase classroom slot reserved at: {slot}")

    classroom_script = PIPELINE_DIR / "build_classroom.py"
    if classroom_script.exists():
        import build_classroom  # type: ignore

        classroom_glb = PUBLIC_MODELS_DIR / "chaoshi_classroom.glb"
        build_classroom.build_standard_classroom(classroom_glb)
        print(f"[build_all] Successfully built {classroom_glb} ({classroom_glb.stat().st_size / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    main()
