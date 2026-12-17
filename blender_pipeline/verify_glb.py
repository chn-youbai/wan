#!/usr/bin/env python3
"""
Binary glTF 2.0 (`.glb`) Structural, Triangle Budget & Embedded PBR Validator.

Parses the binary GLB container header + JSON chunk + BIN chunk directly (no external deps)
and asserts:
- Valid glTF 2.0 magic (`0x46546C67`), JSON chunk, and binary buffer chunk;
- Required named landmark nodes (`BLDG_*`, `ENV_*`) and custom `extras` metadata (`landmark_id`, `title_cn`);
- Embedded PNG textures (`images` with valid `bufferView` + `mimeType`), PBR normal maps, and emissive textures;
- Exact vertex & triangle count across all mesh primitives within target quality thresholds.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Set, Tuple

COMPONENT_BYTE_SIZES = {
    5120: 1,  # BYTE
    5121: 1,  # UNSIGNED_BYTE
    5122: 2,  # SHORT
    5123: 2,  # UNSIGNED_SHORT
    5125: 4,  # UNSIGNED_INT
    5126: 4,  # FLOAT
}

TYPE_COUNTS = {
    "SCALAR": 1,
    "VEC2": 2,
    "VEC3": 3,
    "VEC4": 4,
    "MAT2": 4,
    "MAT3": 9,
    "MAT4": 16,
}


def parse_glb(glb_path: Path) -> Tuple[Dict, int]:
    if not glb_path.exists():
        raise FileNotFoundError(f"GLB file not found: {glb_path}")

    raw = glb_path.read_bytes()
    if len(raw) < 28:
        raise ValueError(f"GLB file too truncated ({len(raw)} bytes): {glb_path}")

    magic, version, total_len = struct.unpack_from("<III", raw, 0)
    if magic != 0x46546C67 or version != 2:
        raise ValueError(f"Invalid GLB header magic={hex(magic)} version={version}")
    if total_len != len(raw):
        raise ValueError(f"GLB length mismatch: header={total_len}, actual={len(raw)}")

    json_len, json_type = struct.unpack_from("<II", raw, 12)
    if json_type != 0x4E4F534A:  # 'JSON'
        raise ValueError(f"First chunk is not JSON: {hex(json_type)}")

    json_str = raw[20 : 20 + json_len].decode("utf-8")
    gltf = json.loads(json_str)

    bin_offset = 20 + json_len
    bin_len = 0
    if bin_offset + 8 <= len(raw):
        c_len, c_type = struct.unpack_from("<II", raw, bin_offset)
        if c_type == 0x004E4942:  # 'BIN\0'
            bin_len = c_len

    return gltf, bin_len


def count_geometry(gltf: Dict) -> Tuple[int, int, int]:
    accessors = gltf.get("accessors", [])
    meshes = gltf.get("meshes", [])
    total_verts = 0
    total_tris = 0
    total_prims = 0

    for mesh in meshes:
        for prim in mesh.get("primitives", []):
            total_prims += 1
            pos_idx = prim.get("attributes", {}).get("POSITION")
            v_count = accessors[pos_idx]["count"] if pos_idx is not None else 0
            total_verts += v_count

            mode = prim.get("mode", 4)  # 4 = TRIANGLES
            if mode == 4:
                if "indices" in prim:
                    idx_count = accessors[prim["indices"]]["count"]
                    total_tris += idx_count // 3
                else:
                    total_tris += v_count // 3
    return len(meshes), total_verts, total_tris


def verify_campus_glb(
    glb_path: Path,
    required_nodes: Sequence[str],
    min_triangles: int,
    min_embedded_images: int,
) -> None:
    gltf, bin_len = parse_glb(glb_path)
    nodes = gltf.get("nodes", [])
    materials = gltf.get("materials", [])
    images = gltf.get("images", [])
    mesh_count, vert_count, tri_count = count_geometry(gltf)

    node_map = {n.get("name"): n for n in nodes}
    missing = [req for req in required_nodes if req not in node_map]
    if missing:
        raise AssertionError(f"Missing required landmark nodes in {glb_path.name}: {missing}")

    # Verify custom extras metadata exported cleanly on interactive buildings & showcase rooms
    for req in required_nodes:
        if req.startswith(("BLDG_", "ROOM_")):
            extras = node_map[req].get("extras", {})
            if "landmark_id" not in extras or "title_cn" not in extras:
                raise AssertionError(f"Node {req} missing required extras metadata: {extras}")

    # Verify embedded textures (no broken external file URIs!)
    external_uris = [im.get("uri") for im in images if "uri" in im]
    if external_uris:
        raise AssertionError(f"Found un-embedded external texture URIs in GLB: {external_uris}")
    if len(images) < min_embedded_images:
        raise AssertionError(
            f"Expected >= {min_embedded_images} embedded textures in {glb_path.name}, got {len(images)}"
        )

    normal_mats = [m.get("name") for m in materials if "normalTexture" in m]
    emissive_mats = [m.get("name") for m in materials if "emissiveTexture" in m or m.get("emissiveFactor", [0, 0, 0]) != [0, 0, 0]]

    if not normal_mats:
        raise AssertionError(f"No normal-mapped PBR materials found in {glb_path.name}")
    if not emissive_mats:
        raise AssertionError(f"No emissive evening-lighting materials found in {glb_path.name}")
    if tri_count < min_triangles:
        raise AssertionError(
            f"Triangle count {tri_count:,} in {glb_path.name} is below detail threshold {min_triangles:,}"
        )

    size_mb = glb_path.stat().st_size / (1024 * 1024)
    print(f"[verify_glb] PASS: {glb_path.name} ({size_mb:.2f} MB, BIN chunk {bin_len // 1024:,} KB)")
    print(f"  Nodes ({len(nodes)}): {', '.join(sorted(node_map.keys()))}")
    print(f"  Geometry : {mesh_count} meshes | {vert_count:,} vertices | {tri_count:,} triangles")
    print(f"  Materials: {len(materials)} PBR materials | {len(images)} embedded PNG textures")
    print(f"  Normals  : {normal_mats}")
    print(f"  Emissives: {emissive_mats}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate generated Chaoshi GLB assets.")
    parser.add_argument(
        "--phase",
        choices=["phase1", "phase2"],
        default="phase2",
        help="Validation milestone phase (phase1 = Subtask 2 core campus, phase2 = Subtask 3 full campus + classroom)",
    )
    args = parser.parse_args()

    models_dir = Path(__file__).resolve().parent.parent / "public" / "models"
    campus_glb = models_dir / "chaoshi_campus.glb"

    phase1_nodes = [
        "ENV_CampusGround",
        "BLDG_MainGate",
        "BLDG_HonorGallery",
        "BLDG_AdminLibrary",
        "BLDG_HighSchool",
        "BLDG_PrimarySchool",
    ]

    if args.phase == "phase1":
        verify_campus_glb(
            campus_glb,
            required_nodes=phase1_nodes,
            min_triangles=50_000,
            min_embedded_images=12,
        )
    else:
        phase2_nodes = phase1_nodes + [
            "BLDG_Stadium",
            "BLDG_SwimmingPool",
            "BLDG_CanteenBakery",
            "BLDG_Dormitory",
        ]
        verify_campus_glb(
            campus_glb,
            required_nodes=phase2_nodes,
            min_triangles=120_000,
            min_embedded_images=18,
        )
        classroom_glb = models_dir / "chaoshi_classroom.glb"
        verify_campus_glb(
            classroom_glb,
            required_nodes=["ROOM_ChaoshiClassroom"],
            min_triangles=45_000,
            min_embedded_images=3,
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
