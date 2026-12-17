"""
Blender 4.0 PBR Material Factory & High-Detail Architectural Primitives
for Shantou Chaoyang Experimental School (Old Campus).

Provides:
- `MaterialLibrary`: Builds glTF-2.0-compliant `Principled BSDF` node trees wired
  to baked albedo, roughness, tangent-space normal, and evening self-study emissive
  textures from `blender_pipeline/.cache/textures/`.
- `MeshBuilder`: Fast `bmesh` accumulator supporting multi-material slots, world-scale
  box UV projection, explicit UV rect mapping (for signage/window/plaque atlases),
  chamfered/beveled architectural moldings, recessed window bays with AC louvers,
  cantilevered South-China colonnade corridors with balustrades, and subtropical
  Royal Palm & Banyan trees.
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

PIPELINE_DIR = Path(__file__).resolve().parent
TEXTURE_DIR = PIPELINE_DIR / ".cache" / "textures"
MANIFEST_PATH = TEXTURE_DIR / "manifest.json"

# Plaque atlas UV grid (3 cols x 3 rows in sign_campus_plaques.png, V=1 at top)
PLAQUE_UV_CELLS: Dict[str, Tuple[float, float, float, float]] = {
    "admin_library": (0 / 3, 2 / 3, 1 / 3, 3 / 3),
    "high_school": (1 / 3, 2 / 3, 2 / 3, 3 / 3),
    "science_lab": (2 / 3, 2 / 3, 3 / 3, 3 / 3),
    "canteen_g1": (0 / 3, 1 / 3, 1 / 3, 2 / 3),
    "canteen_g2": (1 / 3, 1 / 3, 2 / 3, 2 / 3),
    "canteen_g3": (2 / 3, 1 / 3, 3 / 3, 2 / 3),
    "primary_school": (0 / 3, 0 / 3, 1 / 3, 1 / 3),
    "dormitory": (1 / 3, 0 / 3, 2 / 3, 1 / 3),
    "gym_pool": (2 / 3, 0 / 3, 3 / 3, 1 / 3),
}


def reset_clean_scene() -> None:
    """Clear default cube/light/camera and configure metric scene units."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


class MaterialLibrary:
    """Creates and caches glTF-2.0-ready Principled BSDF materials."""

    def __init__(self) -> None:
        if not MANIFEST_PATH.exists():
            raise FileNotFoundError(
                f"Texture manifest missing at {MANIFEST_PATH}. Run generate_textures.py first."
            )
        data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.tex_files: Dict[str, str] = data["textures"]
        self.stadium_layout: Dict[str, float] = data.get("stadium_layout", {})
        self._materials: Dict[str, bpy.types.Material] = {}
        self._images: Dict[str, bpy.types.Image] = {}
        self._build_core_palette()

    def _load_image(self, key: str, non_color: bool = False) -> bpy.types.Image:
        cache_key = f"{key}:{'nc' if non_color else 'srgb'}"
        if cache_key in self._images:
            return self._images[cache_key]
        rel = self.tex_files[key]
        fpath = TEXTURE_DIR / rel
        if not fpath.exists():
            raise FileNotFoundError(f"Missing texture file: {fpath}")
        img = bpy.data.images.load(str(fpath), check_existing=False)
        img.name = f"IMG_{key}"
        img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
        self._images[cache_key] = img
        return img

    def make_pbr(
        self,
        name: str,
        base_color: Tuple[float, float, float, float] = (0.8, 0.8, 0.8, 1.0),
        roughness: float = 0.55,
        metallic: float = 0.0,
        alpha: float = 1.0,
        albedo_key: Optional[str] = None,
        roughness_key: Optional[str] = None,
        normal_key: Optional[str] = None,
        normal_strength: float = 1.0,
        emissive_key: Optional[str] = None,
        emissive_color: Optional[Tuple[float, float, float, float]] = None,
        emissive_strength: float = 0.0,
        double_sided: bool = False,
    ) -> bpy.types.Material:
        if name in self._materials:
            return self._materials[name]

        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.use_backface_culling = not double_sided
        if alpha < 0.999:
            mat.blend_method = "BLEND"

        nt = mat.node_tree
        nodes = nt.nodes
        links = nt.links
        nodes.clear()

        out = nodes.new("ShaderNodeOutputMaterial")
        out.location = (420, 0)

        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (80, 0)
        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Alpha"].default_value = alpha
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        if albedo_key:
            tex = nodes.new("ShaderNodeTexImage")
            tex.location = (-340, 220)
            tex.image = self._load_image(albedo_key, non_color=False)
            links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

        if roughness_key:
            rtex = nodes.new("ShaderNodeTexImage")
            rtex.location = (-340, -20)
            rtex.image = self._load_image(roughness_key, non_color=True)
            links.new(rtex.outputs["Color"], bsdf.inputs["Roughness"])

        if normal_key:
            ntex = nodes.new("ShaderNodeTexImage")
            ntex.location = (-560, -280)
            ntex.image = self._load_image(normal_key, non_color=True)
            nmap = nodes.new("ShaderNodeNormalMap")
            nmap.location = (-260, -280)
            nmap.inputs["Strength"].default_value = normal_strength
            links.new(ntex.outputs["Color"], nmap.inputs["Color"])
            links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        # Note: Emission Strength must be > 0 at export so Blender glTF 2.0 keeps emissiveTexture;
        # Three.js dynamically modulates `material.emissiveIntensity` across Dawn/Day/Dusk/Night.
        if emissive_key:
            etex = nodes.new("ShaderNodeTexImage")
            etex.location = (-340, -520)
            etex.image = self._load_image(emissive_key, non_color=False)
            links.new(etex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = max(1.0, emissive_strength)
        elif emissive_color is not None and emissive_strength > 0.0:
            bsdf.inputs["Emission Color"].default_value = emissive_color
            bsdf.inputs["Emission Strength"].default_value = emissive_strength

        self._materials[name] = mat
        return mat

    def _build_core_palette(self) -> None:
        # Chaoshi architectural facades
        self.make_pbr(
            "MAT_RedTile",
            albedo_key="red_tile_albedo",
            roughness_key="red_tile_roughness",
            normal_key="red_tile_normal",
            normal_strength=1.15,
        )
        self.make_pbr(
            "MAT_IvoryTile",
            albedo_key="ivory_tile_albedo",
            roughness_key="ivory_tile_roughness",
            normal_key="ivory_tile_normal",
            normal_strength=0.95,
        )
        self.make_pbr(
            "MAT_GranitePlaza",
            albedo_key="granite_plaza_albedo",
            roughness_key="granite_plaza_roughness",
            normal_key="granite_plaza_normal",
            normal_strength=0.85,
        )
        self.make_pbr(
            "MAT_AsphaltRoad",
            albedo_key="asphalt_road_albedo",
            roughness_key="asphalt_road_roughness",
        )
        # Window atlas with evening self-study emissive map
        self.make_pbr(
            "MAT_WindowLit",
            albedo_key="window_day_albedo",
            roughness=0.14,
            metallic=0.15,
            emissive_key="window_night_emissive",
            emissive_strength=1.0,
        )
        # Clear architectural curtain-wall / showcase glass
        self.make_pbr(
            "MAT_ClearGlass",
            base_color=(0.56, 0.72, 0.84, 1.0),
            roughness=0.08,
            metallic=0.12,
            alpha=0.36,
            double_sided=True,
        )
        self.make_pbr(
            "MAT_AtriumGlass",
            base_color=(0.24, 0.42, 0.58, 1.0),
            roughness=0.10,
            metallic=0.35,
            emissive_color=(0.82, 0.76, 0.58, 1.0),
            emissive_strength=0.45,
        )
        # Structural concrete, trims, metals, wood, ochre accents
        self.make_pbr("MAT_WarmStone", base_color=(0.86, 0.82, 0.75, 1.0), roughness=0.62)
        self.make_pbr("MAT_DarkGranite", base_color=(0.18, 0.18, 0.20, 1.0), roughness=0.34, metallic=0.08)
        self.make_pbr("MAT_ConcreteGray", base_color=(0.64, 0.65, 0.66, 1.0), roughness=0.78)
        self.make_pbr("MAT_SidewalkBrick", base_color=(0.68, 0.56, 0.50, 1.0), roughness=0.76)
        self.make_pbr("MAT_PrimaryOchre", base_color=(0.88, 0.64, 0.28, 1.0), roughness=0.52)
        self.make_pbr("MAT_TerracottaRoof", base_color=(0.58, 0.20, 0.16, 1.0), roughness=0.48)
        self.make_pbr("MAT_AluminumDark", base_color=(0.14, 0.15, 0.17, 1.0), roughness=0.36, metallic=0.78)
        self.make_pbr("MAT_StainlessSteel", base_color=(0.80, 0.82, 0.85, 1.0), roughness=0.22, metallic=0.92)
        self.make_pbr("MAT_GoldBrass", base_color=(0.88, 0.70, 0.32, 1.0), roughness=0.26, metallic=0.88)
        self.make_pbr("MAT_WhitePaint", base_color=(0.94, 0.94, 0.93, 1.0), roughness=0.44)
        self.make_pbr("MAT_RoadLineWhite", base_color=(0.92, 0.92, 0.90, 1.0), roughness=0.65)
        self.make_pbr("MAT_RoadLineYellow", base_color=(0.90, 0.70, 0.18, 1.0), roughness=0.62)
        self.make_pbr("MAT_RedFlag", base_color=(0.84, 0.11, 0.08, 1.0), roughness=0.56, double_sided=True)

        # Vegetation & landscape
        self.make_pbr("MAT_LawnGrass", base_color=(0.20, 0.44, 0.19, 1.0), roughness=0.88)
        self.make_pbr("MAT_HedgeLeaf", base_color=(0.15, 0.36, 0.15, 1.0), roughness=0.78)
        self.make_pbr("MAT_PalmTrunk", base_color=(0.52, 0.49, 0.44, 1.0), roughness=0.84)
        self.make_pbr("MAT_PalmFrond", base_color=(0.18, 0.46, 0.16, 1.0), roughness=0.62, double_sided=True)
        self.make_pbr("MAT_BanyanTrunk", base_color=(0.34, 0.27, 0.22, 1.0), roughness=0.88)
        self.make_pbr("MAT_BanyanLeaf", base_color=(0.14, 0.38, 0.16, 1.0), roughness=0.72)
        self.make_pbr("MAT_SoilDark", base_color=(0.24, 0.18, 0.14, 1.0), roughness=0.94)

        # Lamps & emissives
        self.make_pbr(
            "MAT_LampGlow",
            base_color=(1.0, 0.96, 0.86, 1.0),
            roughness=0.15,
            emissive_color=(1.0, 0.92, 0.74, 1.0),
            emissive_strength=1.2,
        )

        # Signage & Sports
        self.make_pbr("MAT_SignMainGate", albedo_key="sign_main_gate", roughness=0.28, metallic=0.25)
        self.make_pbr("MAT_SignMottoStone", albedo_key="sign_motto_stone", roughness=0.45)
        self.make_pbr(
            "MAT_SignRoofSlogan",
            albedo_key="sign_roof_slogan",
            roughness=0.35,
            emissive_key="sign_roof_slogan",
            emissive_strength=1.0,
        )
        self.make_pbr(
            "MAT_SignHonorRoll",
            albedo_key="sign_honor_roll",
            roughness=0.25,
            emissive_key="sign_honor_roll",
            emissive_strength=1.0,
        )
        self.make_pbr("MAT_SignPlaques", albedo_key="sign_campus_plaques", roughness=0.32, metallic=0.18)
        self.make_pbr(
            "MAT_SignBakery",
            albedo_key="sign_bakery_storefront",
            roughness=0.30,
            emissive_key="sign_bakery_emissive",
            emissive_strength=1.0,
        )
        self.make_pbr(
            "MAT_StadiumTrack",
            albedo_key="stadium_track_albedo",
            roughness_key="stadium_track_roughness",
        )
        self.make_pbr("MAT_BasketballCourt", albedo_key="basketball_court_albedo", roughness=0.68)
        self.make_pbr("MAT_PoolTile", albedo_key="pool_tile_albedo", roughness=0.24)
        self.make_pbr(
            "MAT_PoolWater",
            base_color=(0.18, 0.66, 0.84, 1.0),
            roughness=0.06,
            metallic=0.05,
            alpha=0.72,
            normal_key="pool_water_normal",
            normal_strength=0.65,
        )
        self.make_pbr("MAT_TensileMembrane", base_color=(0.97, 0.97, 0.96, 1.0), roughness=0.34, double_sided=True)
        self.make_pbr("MAT_SportSeatRed", base_color=(0.76, 0.18, 0.15, 1.0), roughness=0.42)
        self.make_pbr("MAT_SportSeatBlue", base_color=(0.16, 0.42, 0.68, 1.0), roughness=0.42)
        self.make_pbr("MAT_GoalNet", base_color=(0.94, 0.95, 0.96, 1.0), roughness=0.6, alpha=0.38, double_sided=True)

        # Bakery & Classroom Interior PBR materials
        self.make_pbr("MAT_WoodWarm", base_color=(0.44, 0.25, 0.14, 1.0), roughness=0.46)
        self.make_pbr("MAT_WoodDesk", base_color=(0.72, 0.54, 0.34, 1.0), roughness=0.42)
        self.make_pbr("MAT_DeskSteel", base_color=(0.24, 0.27, 0.30, 1.0), roughness=0.38, metallic=0.72)
        self.make_pbr("MAT_TerrazzoFloor", base_color=(0.86, 0.85, 0.81, 1.0), roughness=0.28)
        self.make_pbr("MAT_ClassWallCream", base_color=(0.95, 0.94, 0.90, 1.0), roughness=0.74)
        self.make_pbr("MAT_PaperWhite", base_color=(0.96, 0.95, 0.92, 1.0), roughness=0.82)
        self.make_pbr(
            "MAT_ClassroomBoard",
            albedo_key="classroom_front_board",
            roughness=0.38,
            emissive_key="classroom_front_emissive",
            emissive_strength=1.0,
        )
        self.make_pbr("MAT_ClassroomBanners", albedo_key="classroom_banners", roughness=0.58)
        self.make_pbr("MAT_ClassroomBooks", albedo_key="classroom_books_atlas", roughness=0.66)

    def get(self, name: str) -> bpy.types.Material:
        return self._materials[name]


class MeshBuilder:
    """
    High-speed multi-material `bmesh` builder for a named glTF architectural object.
    Produces clean manifold geometry with world-scale box UVs or explicit atlas UVs,
    optional bevels, and smooth/sharp edge normals.
    """

    def __init__(self, name: str, mat_lib: MaterialLibrary) -> None:
        self.name = name
        self.mat_lib = mat_lib
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")
        self._mat_indices: Dict[str, int] = {}
        self._mat_list: List[bpy.types.Material] = []

    def mat_slot(self, mat_name: str) -> int:
        if mat_name in self._mat_indices:
            return self._mat_indices[mat_name]
        idx = len(self._mat_list)
        self._mat_list.append(self.mat_lib.get(mat_name))
        self._mat_indices[mat_name] = idx
        return idx

    def _apply_box_uv(self, faces: Iterable[bmesh.types.BMFace], uv_scale: float = 0.25) -> None:
        uv_layer = self.uv_layer
        for f in faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for loop in f.loops:
                co = loop.vert.co
                if az >= ax and az >= ay:
                    u, v = co.x * uv_scale, co.y * uv_scale
                elif ay >= ax:
                    u, v = co.x * uv_scale, co.z * uv_scale
                else:
                    u, v = co.y * uv_scale, co.z * uv_scale
                loop[uv_layer].uv = (u, v)

    def _append_local_bm(
        self,
        tmp: bmesh.types.BMesh,
        slot: int,
        smooth: bool,
        uv_scale: float,
    ) -> List[bmesh.types.BMFace]:
        """Copy a small local BMesh into self.bm in true O(k) time without O(N) bmesh.ops scans."""
        v_map = {v: self.bm.verts.new(v.co) for v in tmp.verts}
        faces: List[bmesh.types.BMFace] = []
        for f in tmp.faces:
            nf = self.bm.faces.new([v_map[v] for v in f.verts])
            nf.material_index = slot
            nf.smooth = smooth
            faces.append(nf)
        tmp.free()
        self._apply_box_uv(faces, uv_scale=uv_scale)
        return faces

    def add_box(
        self,
        center: Tuple[float, float, float],
        size: Tuple[float, float, float],
        mat_name: str,
        uv_scale: float = 0.28,
        bevel: float = 0.0,
        bevel_segments: int = 1,
        rot_z: float = 0.0,
    ) -> List[bmesh.types.BMFace]:
        """Add an axis-aligned or Z-rotated box with optional edge bevel and world-scale UVs."""
        sx, sy, sz = size
        slot = self.mat_slot(mat_name)

        if bevel <= 1e-4 and abs(rot_z) <= 1e-6:
            # Fast direct 8-vert, 6-face outward-wound box with zero bmesh.ops overhead
            cx, cy, cz = center
            hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
            v0 = self.bm.verts.new((cx - hx, cy - hy, cz - hz))
            v1 = self.bm.verts.new((cx + hx, cy - hy, cz - hz))
            v2 = self.bm.verts.new((cx + hx, cy + hy, cz - hz))
            v3 = self.bm.verts.new((cx - hx, cy + hy, cz - hz))
            v4 = self.bm.verts.new((cx - hx, cy - hy, cz + hz))
            v5 = self.bm.verts.new((cx + hx, cy - hy, cz + hz))
            v6 = self.bm.verts.new((cx + hx, cy + hy, cz + hz))
            v7 = self.bm.verts.new((cx - hx, cy + hy, cz + hz))
            quads = [
                (v0, v3, v2, v1),  # -Z
                (v4, v5, v6, v7),  # +Z
                (v0, v1, v5, v4),  # -Y
                (v2, v3, v7, v6),  # +Y
                (v0, v4, v7, v3),  # -X
                (v1, v2, v6, v5),  # +X
            ]
            faces = []
            for q in quads:
                nf = self.bm.faces.new(q)
                nf.material_index = slot
                nf.smooth = False
                faces.append(nf)
            self._apply_box_uv(faces, uv_scale=uv_scale)
            return faces

        mat = Matrix.Translation(center)
        if abs(rot_z) > 1e-6:
            mat = mat @ Euler((0.0, 0.0, rot_z), "XYZ").to_matrix().to_4x4()
        mat = mat @ Matrix.Diagonal((sx, sy, sz, 1.0))

        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0, matrix=mat)
        if bevel > 1e-4:
            bmesh.ops.bevel(
                tmp,
                geom=list(tmp.edges),
                offset=bevel,
                offset_type="OFFSET",
                segments=bevel_segments,
                profile=0.5,
                affect="EDGES",
            )
        return self._append_local_bm(tmp, slot=slot, smooth=(bevel > 1e-4 and bevel_segments > 1), uv_scale=uv_scale)

    def add_cylinder(
        self,
        center: Tuple[float, float, float],
        radius_bottom: float,
        radius_top: float,
        height: float,
        mat_name: str,
        segments: int = 16,
        uv_scale: float = 0.3,
        rot_euler: Optional[Tuple[float, float, float]] = None,
        smooth: bool = True,
        cap_ends: bool = True,
    ) -> None:
        mat = Matrix.Translation(center)
        if rot_euler is not None:
            mat = mat @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()

        tmp = bmesh.new()
        bmesh.ops.create_cone(
            tmp,
            cap_ends=cap_ends,
            cap_tris=False,
            segments=segments,
            radius1=radius_bottom,
            radius2=radius_top,
            depth=height,
            matrix=mat,
        )
        self._append_local_bm(tmp, slot=self.mat_slot(mat_name), smooth=smooth, uv_scale=uv_scale)

    def add_uv_quad(
        self,
        p_bl: Tuple[float, float, float],
        p_br: Tuple[float, float, float],
        p_tr: Tuple[float, float, float],
        p_tl: Tuple[float, float, float],
        mat_name: str,
        uv_rect: Tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
    ) -> bmesh.types.BMFace:
        """Create a single oriented quad mapped precisely to `uv_rect = (u0, v0, u1, v1)`."""
        v0 = self.bm.verts.new(p_bl)
        v1 = self.bm.verts.new(p_br)
        v2 = self.bm.verts.new(p_tr)
        v3 = self.bm.verts.new(p_tl)
        face = self.bm.faces.new((v0, v1, v2, v3))
        face.material_index = self.mat_slot(mat_name)
        face.smooth = False

        u0, v_bot, u1, v_top = uv_rect
        uvs = [(u0, v_bot), (u1, v_bot), (u1, v_top), (u0, v_top)]
        for loop, uv in zip(face.loops, uvs):
            loop[self.uv_layer].uv = uv
        return face

    def add_framed_sign(
        self,
        center: Tuple[float, float, float],
        width: float,
        height: float,
        depth: float,
        sign_mat: str,
        frame_mat: str = "MAT_GoldBrass",
        facing: str = "-Y",
        uv_rect: Tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0),
        double_sided: bool = False,
    ) -> None:
        """Create a 3D beveled plaque casing with an inset UV-mapped graphic face."""
        cx, cy, cz = center
        border = min(0.14, min(width, height) * 0.07)

        if facing in ("-Y", "+Y"):
            self.add_box((cx, cy, cz), (width, depth, height), frame_mat, bevel=0.02)
            hw = width * 0.5 - border
            hh = height * 0.5 - border
            eps = depth * 0.5 + 0.008
            if facing == "-Y" or double_sided:
                y = cy - eps
                self.add_uv_quad(
                    (cx - hw, y, cz - hh),
                    (cx + hw, y, cz - hh),
                    (cx + hw, y, cz + hh),
                    (cx - hw, y, cz + hh),
                    sign_mat,
                    uv_rect=uv_rect,
                )
            if facing == "+Y" or double_sided:
                y = cy + eps
                self.add_uv_quad(
                    (cx + hw, y, cz - hh),
                    (cx - hw, y, cz - hh),
                    (cx - hw, y, cz + hh),
                    (cx + hw, y, cz + hh),
                    sign_mat,
                    uv_rect=uv_rect,
                )
        else:
            self.add_box((cx, cy, cz), (depth, width, height), frame_mat, bevel=0.02)
            hw = width * 0.5 - border
            hh = height * 0.5 - border
            eps = depth * 0.5 + 0.008
            if facing == "+X" or double_sided:
                x = cx + eps
                self.add_uv_quad(
                    (x, cy - hw, cz - hh),
                    (x, cy + hw, cz - hh),
                    (x, cy + hw, cz + hh),
                    (x, cy - hw, cz + hh),
                    sign_mat,
                    uv_rect=uv_rect,
                )
            if facing == "-X" or double_sided:
                x = cx - eps
                self.add_uv_quad(
                    (x, cy + hw, cz - hh),
                    (x, cy - hw, cz - hh),
                    (x, cy - hw, cz + hh),
                    (x, cy + hw, cz + hh),
                    sign_mat,
                    uv_rect=uv_rect,
                )

    def add_window_bay(
        self,
        center: Tuple[float, float, float],
        width: float,
        height: float,
        facing: str,
        atlas_idx: int,
        with_ac_louver: bool = False,
        transparent_glass: bool = False,
    ) -> None:
        """
        Model a high-detail recessed South-China school window bay:
        - Projecting stone window sill & upper sun-drip lintel
        - Dark aluminum outer frame, vertical mullion, and horizontal transom
        - Inset glass quad mapped to 1 of 16 cells in `MAT_WindowLit` (or clear glass for showcase room)
        - Optional external louvered AC enclosure box beside/below sill
        """
        cx, cy, cz = center
        col = atlas_idx % 4
        row = (atlas_idx // 4) % 4
        uv_rect = (col * 0.25 + 0.005, row * 0.25 + 0.005, (col + 1) * 0.25 - 0.005, (row + 1) * 0.25 - 0.005)
        glass_mat = "MAT_ClearGlass" if transparent_glass else "MAT_WindowLit"

        hw = width * 0.5
        hh = height * 0.5
        frame_t = 0.07
        frame_d = 0.14

        if facing in ("-Y", "+Y"):
            sign = -1.0 if facing == "-Y" else 1.0
            y_face = cy + sign * 0.03
            # Projecting stone sill & top sunshade lintel
            self.add_box((cx, cy + sign * 0.10, cz - hh - 0.05), (width + 0.22, 0.24, 0.10), "MAT_WarmStone")
            self.add_box((cx, cy + sign * 0.13, cz + hh + 0.06), (width + 0.28, 0.30, 0.11), "MAT_IvoryTile")
            # 4 outer aluminum frame bars + center mullion + upper transom
            self.add_box((cx - hw + frame_t * 0.5, y_face, cz), (frame_t, frame_d, height), "MAT_AluminumDark")
            self.add_box((cx + hw - frame_t * 0.5, y_face, cz), (frame_t, frame_d, height), "MAT_AluminumDark")
            self.add_box((cx, y_face, cz + hh - frame_t * 0.5), (width, frame_d, frame_t), "MAT_AluminumDark")
            self.add_box((cx, y_face, cz - hh + frame_t * 0.5), (width, frame_d, frame_t), "MAT_AluminumDark")
            self.add_box((cx, y_face, cz), (0.055, frame_d * 0.9, height - frame_t), "MAT_AluminumDark")
            self.add_box((cx, y_face, cz + hh * 0.42), (width - frame_t, frame_d * 0.85, 0.05), "MAT_AluminumDark")

            yg = cy + sign * 0.015
            if facing == "-Y":
                self.add_uv_quad(
                    (cx - hw + frame_t, yg, cz - hh + frame_t),
                    (cx + hw - frame_t, yg, cz - hh + frame_t),
                    (cx + hw - frame_t, yg, cz + hh - frame_t),
                    (cx - hw + frame_t, yg, cz + hh - frame_t),
                    glass_mat,
                    uv_rect=uv_rect,
                )
            else:
                self.add_uv_quad(
                    (cx + hw - frame_t, yg, cz - hh + frame_t),
                    (cx - hw + frame_t, yg, cz - hh + frame_t),
                    (cx - hw + frame_t, yg, cz + hh - frame_t),
                    (cx + hw - frame_t, yg, cz + hh - frame_t),
                    glass_mat,
                    uv_rect=uv_rect,
                )

            if with_ac_louver:
                ax = cx + hw + 0.48
                ay = cy + sign * 0.24
                az = cz - hh + 0.36
                self.add_box((ax, ay, az), (0.76, 0.48, 0.64), "MAT_IvoryTile")
                for slat in range(4):
                    sz_pos = az - 0.18 + slat * 0.12
                    self.add_box((ax, ay + sign * 0.25, sz_pos), (0.64, 0.04, 0.03), "MAT_AluminumDark")
        else:
            sign = 1.0 if facing == "+X" else -1.0
            x_face = cx + sign * 0.03
            self.add_box((cx + sign * 0.10, cy, cz - hh - 0.05), (0.24, width + 0.22, 0.10), "MAT_WarmStone")
            self.add_box((cx + sign * 0.13, cy, cz + hh + 0.06), (0.30, width + 0.28, 0.11), "MAT_IvoryTile")
            self.add_box((x_face, cy - hw + frame_t * 0.5, cz), (frame_d, frame_t, height), "MAT_AluminumDark")
            self.add_box((x_face, cy + hw - frame_t * 0.5, cz), (frame_d, frame_t, height), "MAT_AluminumDark")
            self.add_box((x_face, cy, cz + hh - frame_t * 0.5), (frame_d, width, frame_t), "MAT_AluminumDark")
            self.add_box((x_face, cy, cz - hh + frame_t * 0.5), (frame_d, width, frame_t), "MAT_AluminumDark")
            self.add_box((x_face, cy, cz), (frame_d * 0.9, 0.055, height - frame_t), "MAT_AluminumDark")
            self.add_box((x_face, cy, cz + hh * 0.42), (frame_d * 0.85, width - frame_t, 0.05), "MAT_AluminumDark")

            xg = cx + sign * 0.015
            if facing == "+X":
                self.add_uv_quad(
                    (xg, cy - hw + frame_t, cz - hh + frame_t),
                    (xg, cy + hw - frame_t, cz - hh + frame_t),
                    (xg, cy + hw - frame_t, cz + hh - frame_t),
                    (xg, cy - hw + frame_t, cz + hh - frame_t),
                    glass_mat,
                    uv_rect=uv_rect,
                )
            else:
                self.add_uv_quad(
                    (xg, cy + hw - frame_t, cz - hh + frame_t),
                    (xg, cy - hw + frame_t, cz - hh + frame_t),
                    (xg, cy - hw + frame_t, cz + hh - frame_t),
                    (xg, cy + hw - frame_t, cz + hh - frame_t),
                    glass_mat,
                    uv_rect=uv_rect,
                )

    def add_balustrade_run(
        self,
        p0: Tuple[float, float, float],
        p1: Tuple[float, float, float],
        height: float = 1.08,
        post_spacing: float = 1.6,
        rail_mat: str = "MAT_StainlessSteel",
        lower_skirt_mat: Optional[str] = "MAT_IvoryTile",
    ) -> None:
        """Build a 3D architectural corridor/balcony railing between p0 and p1."""
        v0 = Vector(p0)
        v1 = Vector(p1)
        delta = v1 - v0
        length = delta.xy.length
        if length < 0.2:
            return
        angle = math.atan2(delta.y, delta.x)
        mid = (v0 + v1) * 0.5

        if lower_skirt_mat:
            skirt_h = height * 0.42
            self.add_box(
                (mid.x, mid.y, v0.z + skirt_h * 0.5),
                (length, 0.14, skirt_h),
                lower_skirt_mat,
                rot_z=angle,
            )
            bar_base_z = v0.z + skirt_h
        else:
            bar_base_z = v0.z

        # Top handrail & mid horizontal guard bar
        self.add_box(
            (mid.x, mid.y, v0.z + height),
            (length + 0.06, 0.08, 0.06),
            rail_mat,
            rot_z=angle,
        )
        self.add_box(
            (mid.x, mid.y, (bar_base_z + v0.z + height) * 0.5),
            (length, 0.045, 0.04),
            rail_mat,
            rot_z=angle,
        )

        # Vertical baluster posts
        n_posts = max(2, int(round(length / post_spacing)) + 1)
        post_h = (v0.z + height) - bar_base_z
        for i in range(n_posts):
            t = i / max(1, n_posts - 1)
            pt = v0.lerp(v1, t)
            self.add_box((pt.x, pt.y, bar_base_z + post_h * 0.5), (0.055, 0.055, post_h), rail_mat, rot_z=angle)

    def add_tensile_canopy(
        self,
        x_rear: float,
        x_front: float,
        y_start: float,
        y_end: float,
        n_bays: int,
        z_rear_valley: float,
        z_front_peak: float,
        bay_sag: float = 1.35,
        mat_name: str = "MAT_TensileMembrane",
    ) -> None:
        """
        Generate a smooth doubly-curved catenary tensile membrane canopy (`白色钢构张拉膜看台顶棚`)
        spanning `n_bays` scalloped structural bays along Y and cantilevering from `x_rear` to `x_front`.
        """
        steps_x = 10
        steps_y_per_bay = 8
        total_sy = n_bays * steps_y_per_bay
        slot = self.mat_slot(mat_name)

        grid: List[List[bmesh.types.BMVert]] = []
        for iy in range(total_sy + 1):
            y = y_start + (y_end - y_start) * (iy / total_sy)
            # Local bay parameter b_u in [0, 1], peaking at 0 and 1 (mast ribs) and sagging in bay center
            bay_u = (iy % steps_y_per_bay) / steps_y_per_bay
            scallop = math.sin(bay_u * math.pi)  # 0 at ribs, 1 at mid-bay valley

            row_verts: List[bmesh.types.BMVert] = []
            for ix in range(steps_x + 1):
                tx = ix / steps_x  # 0 = rear anchor, 1 = cantilevered front edge
                x = x_rear + (x_front - x_rear) * tx
                # Upward arch profile along X + catenary hyperbolic-paraboloid saddle dip between masts
                base_z = z_rear_valley + (z_front_peak - z_rear_valley) * (tx ** 0.78) + math.sin(tx * math.pi) * 0.95
                saddle_dip = bay_sag * scallop * (0.35 + 0.65 * tx)
                v = self.bm.verts.new((x, y, base_z - saddle_dip))
                row_verts.append(v)
            grid.append(row_verts)

        faces: List[bmesh.types.BMFace] = []
        for iy in range(total_sy):
            for ix in range(steps_x):
                v00 = grid[iy][ix]
                v10 = grid[iy][ix + 1]
                v11 = grid[iy + 1][ix + 1]
                v01 = grid[iy + 1][ix]
                f = self.bm.faces.new((v00, v10, v11, v01))
                f.material_index = slot
                f.smooth = True
                faces.append(f)
        self._apply_box_uv(faces, uv_scale=0.15)

    def add_royal_palm(
        self,
        base_pos: Tuple[float, float, float],
        height: float = 11.5,
        seed: int = 1,
        with_planter: bool = True,
    ) -> None:
        """
        Model a signature Guangdong campus Royal Palm (`大王椰`):
        - Optional beveled granite planter box with dark soil & trimmed hedge collar
        - Gently curved, bulge-tapered ringed gray-white trunk + green crownshaft
        - 11 arched 3D V-folded pinnate fronds radiating in two whorls
        """
        rng = random.Random(seed)
        bx, by, bz = base_pos

        if with_planter:
            self.add_box((bx, by, bz + 0.24), (2.1, 2.1, 0.48), "MAT_GranitePlaza", bevel=0.04)
            self.add_box((bx, by, bz + 0.44), (1.76, 1.76, 0.12), "MAT_SoilDark")
            self.add_box((bx, by, bz + 0.62), (1.55, 1.55, 0.34), "MAT_HedgeLeaf", bevel=0.08, bevel_segments=2)
            trunk_z0 = bz + 0.48
        else:
            trunk_z0 = bz

        lean_x = rng.uniform(-0.22, 0.22)
        lean_y = rng.uniform(-0.22, 0.22)
        shaft_h = height * 0.16
        wood_h = height - shaft_h
        n_segs = 9

        prev_x, prev_y = bx, by
        for s in range(n_segs):
            t0 = s / n_segs
            t1 = (s + 1) / n_segs
            tm = (t0 + t1) * 0.5
            # Characteristic royal palm slight middle swell
            r0 = 0.34 - 0.12 * t0 + 0.05 * math.sin(math.pi * t0)
            r1 = 0.34 - 0.12 * t1 + 0.05 * math.sin(math.pi * t1)
            seg_h = wood_h / n_segs
            cx = bx + lean_x * (tm ** 1.6)
            cy = by + lean_y * (tm ** 1.6)
            cz = trunk_z0 + (t0 + t1) * 0.5 * wood_h
            self.add_cylinder((cx, cy, cz), r0, r1, seg_h * 1.03, "MAT_PalmTrunk", segments=10)
            prev_x, prev_y = cx, cy

        # Smooth green crownshaft
        top_x = bx + lean_x
        top_y = by + lean_y
        shaft_cz = trunk_z0 + wood_h + shaft_h * 0.5
        self.add_cylinder((top_x, top_y, shaft_cz), 0.23, 0.19, shaft_h, "MAT_HedgeLeaf", segments=10)

        # Radiating arched palm fronds (each frond built of 5 segmented V-ribbons)
        crown_z = trunk_z0 + height - 0.15
        n_fronds = 11
        base_yaw = rng.uniform(0.0, math.tau)
        frond_slot = self.mat_slot("MAT_PalmFrond")

        for fi in range(n_fronds):
            upper_whorl = fi % 2 == 0
            yaw = base_yaw + fi * (math.tau / n_fronds) + rng.uniform(-0.08, 0.08)
            frond_len = rng.uniform(3.1, 3.8) if not upper_whorl else rng.uniform(2.7, 3.3)
            pitch_start = 0.55 if upper_whorl else 0.22
            droop = 0.92 if upper_whorl else 1.18

            dir_x = math.cos(yaw)
            dir_y = math.sin(yaw)
            side_x = -dir_y
            side_y = dir_x

            steps = 5
            rings: List[Tuple[bmesh.types.BMVert, bmesh.types.BMVert, bmesh.types.BMVert]] = []
            for st in range(steps + 1):
                u = st / steps
                reach = frond_len * u
                arch_z = math.sin(u * math.pi * 0.72) * (0.85 + pitch_start) - (u ** 2.1) * droop
                half_w = 0.44 * math.sin(max(0.08, min(0.96, u)) * math.pi)
                spine = Vector((top_x + dir_x * reach, top_y + dir_y * reach, crown_z + arch_z))
                left = Vector((spine.x + side_x * half_w, spine.y + side_y * half_w, spine.z - half_w * 0.24))
                right = Vector((spine.x - side_x * half_w, spine.y - side_y * half_w, spine.z - half_w * 0.24))
                rings.append((self.bm.verts.new(left), self.bm.verts.new(spine), self.bm.verts.new(right)))

            new_faces: List[bmesh.types.BMFace] = []
            for st in range(steps):
                l0, s0, r0 = rings[st]
                l1, s1, r1 = rings[st + 1]
                f_left = self.bm.faces.new((l0, s0, s1, l1))
                f_right = self.bm.faces.new((s0, r0, r1, s1))
                for f in (f_left, f_right):
                    f.material_index = frond_slot
                    f.smooth = True
                    new_faces.append(f)
            self._apply_box_uv(new_faces, uv_scale=0.5)

    def add_banyan_tree(
        self,
        base_pos: Tuple[float, float, float],
        scale: float = 1.0,
        seed: int = 10,
        with_planter: bool = True,
    ) -> None:
        """Model a lush South-China Ficus/Banyan courtyard shade tree with multi-lobe canopy."""
        rng = random.Random(seed)
        bx, by, bz = base_pos

        if with_planter:
            pw = 3.2 * scale
            self.add_box((bx, by, bz + 0.22), (pw, pw, 0.44), "MAT_GranitePlaza", bevel=0.04)
            self.add_box((bx, by, bz + 0.41), (pw - 0.36, pw - 0.36, 0.10), "MAT_SoilDark")
            z0 = bz + 0.44
        else:
            z0 = bz

        trunk_h = 2.6 * scale
        self.add_cylinder((bx, by, z0 + trunk_h * 0.5), 0.42 * scale, 0.30 * scale, trunk_h, "MAT_BanyanTrunk", segments=10)

        # Secondary spreading limbs + 6 lush subdivided icosphere canopy puffs
        limb_offsets = [
            (0.0, 0.0, trunk_h + 1.45 * scale, 2.35 * scale, 1.55 * scale),
            (1.35 * scale, 0.55 * scale, trunk_h + 1.05 * scale, 1.75 * scale, 1.25 * scale),
            (-1.30 * scale, 0.65 * scale, trunk_h + 1.10 * scale, 1.80 * scale, 1.25 * scale),
            (0.65 * scale, -1.25 * scale, trunk_h + 1.00 * scale, 1.70 * scale, 1.20 * scale),
            (-0.75 * scale, -1.15 * scale, trunk_h + 1.05 * scale, 1.65 * scale, 1.20 * scale),
            (0.15 * scale, 1.35 * scale, trunk_h + 1.12 * scale, 1.65 * scale, 1.18 * scale),
        ]
        leaf_slot = self.mat_slot("MAT_BanyanLeaf")

        for idx, (ox, oy, oz, rad_xy, rad_z) in enumerate(limb_offsets):
            jx = ox + rng.uniform(-0.18, 0.18) * scale
            jy = oy + rng.uniform(-0.18, 0.18) * scale
            jz = z0 + oz
            if idx > 0:
                # Branch strut from trunk top to canopy lobe
                mid_x = bx + jx * 0.5
                mid_y = by + jy * 0.5
                mid_z = (z0 + trunk_h * 0.8 + jz) * 0.5
                dx, dy, dz = jx, jy, jz - (z0 + trunk_h * 0.8)
                blen = math.sqrt(dx * dx + dy * dy + dz * dz)
                pitch = math.acos(max(-1.0, min(1.0, dz / max(0.01, blen))))
                yaw = math.atan2(dy, dx) + math.pi * 0.5
                self.add_cylinder(
                    (mid_x, mid_y, mid_z),
                    0.16 * scale,
                    0.10 * scale,
                    blen,
                    "MAT_BanyanTrunk",
                    segments=7,
                    rot_euler=(pitch, 0.0, yaw),
                )

            mat = Matrix.Translation((bx + jx, by + jy, jz)) @ Matrix.Diagonal((rad_xy, rad_xy, rad_z, 1.0))
            tmp = bmesh.new()
            bmesh.ops.create_icosphere(tmp, subdivisions=2, radius=1.0, matrix=mat)
            for v in tmp.verts:
                v.co.x += rng.uniform(-0.08, 0.08) * scale
                v.co.y += rng.uniform(-0.08, 0.08) * scale
                v.co.z += rng.uniform(-0.05, 0.05) * scale
            self._append_local_bm(tmp, slot=leaf_slot, smooth=True, uv_scale=0.35)

    def add_campus_streetlight(
        self,
        base_pos: Tuple[float, float, float],
        height: float = 5.4,
        double_arm: bool = False,
        rot_z: float = 0.0,
    ) -> None:
        """Add an architectural double- or single-arm campus avenue lamp post."""
        bx, by, bz = base_pos
        self.add_cylinder((bx, by, bz + 0.25), 0.16, 0.13, 0.50, "MAT_DarkGranite", segments=10)
        self.add_cylinder((bx, by, bz + height * 0.5 + 0.25), 0.085, 0.06, height, "MAT_AluminumDark", segments=10)

        arms = (-1.0, 1.0) if double_arm else (1.0,)
        ca, sa = math.cos(rot_z), math.sin(rot_z)
        top_z = bz + height + 0.20
        for side in arms:
            arm_len = 0.85
            ax = bx + ca * side * arm_len * 0.5
            ay = by + sa * side * arm_len * 0.5
            self.add_box((ax, ay, top_z), (arm_len, 0.06, 0.06), "MAT_AluminumDark", rot_z=rot_z)
            lx = bx + ca * side * arm_len
            ly = by + sa * side * arm_len
            self.add_box((lx, ly, top_z + 0.04), (0.34, 0.22, 0.08), "MAT_AluminumDark", bevel=0.015, rot_z=rot_z)
            self.add_box((lx, ly, top_z - 0.03), (0.28, 0.18, 0.06), "MAT_LampGlow", rot_z=rot_z)

    def finalize(
        self,
        collection: Optional[bpy.types.Collection] = None,
        extras: Optional[Dict[str, object]] = None,
    ) -> bpy.types.Object:
        """Convert accumulated `bmesh` into a scene Mesh Object with material slots & custom glTF extras."""
        self.bm.normal_update()
        mesh = bpy.data.meshes.new(f"{self.name}_Mesh")
        self.bm.to_mesh(mesh)
        self.bm.free()

        for mat in self._mat_list:
            mesh.materials.append(mat)

        obj = bpy.data.objects.new(self.name, mesh)
        target_col = collection if collection is not None else bpy.context.scene.collection
        target_col.objects.link(obj)

        if extras:
            for k, v in extras.items():
                obj[k] = v
        return obj


def build_teaching_wing(
    mb: MeshBuilder,
    origin: Tuple[float, float, float],
    length_x: float,
    depth_y: float,
    num_floors: int,
    floor_h: float,
    bay_w: float = 4.2,
    corridor_side: str = "-Y",
    corridor_depth: float = 2.2,
    primary_style: bool = False,
    showcase_open_bay: Optional[Tuple[int, int]] = None,
    seed: int = 100,
) -> None:
    """
    Construct a complete multi-story Chaoshi red-and-ivory teaching building wing:
    - Raised granite podium & entrance steps
    - Load-bearing red-tile facade piers + ivory spandrel bands + recessed window bays
    - Cantilevered open-air colonnade corridor (`外廊`) with chamfered columns & balustrades
    - End stairwell vertical curtain-wall towers & molded roof parapet cornice
    - `showcase_open_bay = (floor_idx_0_based, bay_idx_0_based)`: leaves transparent glass
      so the Grade-12 standard classroom interior is directly visible from outside!
    """
    rng = random.Random(seed)
    ox, oy, oz = origin
    total_h = num_floors * floor_h
    podium_h = 0.45

    wall_mat = "MAT_RedTile"
    trim_mat = "MAT_PrimaryOchre" if primary_style else "MAT_IvoryTile"

    # Stepped granite plinth podium covering wing + corridor footprint
    corr_sign = -1.0 if corridor_side == "-Y" else 1.0
    full_depth = depth_y + corridor_depth
    full_cy = oy + corr_sign * (corridor_depth * 0.5)
    mb.add_box((ox, full_cy, oz + podium_h * 0.5), (length_x + 0.8, full_depth + 0.8, podium_h), "MAT_GranitePlaza", bevel=0.04)

    z_base = oz + podium_h

    # Core classroom block massing (carves a true hollow room cavity if showcase_open_bay is specified)
    n_bays = max(3, int(round((length_x - 7.2) / bay_w)))
    usable_x = n_bays * bay_w
    stair_w = (length_x - usable_x) * 0.5
    x_start = ox - length_x * 0.5 + stair_w

    core_w = length_x - 0.16
    core_d = depth_y - 0.16
    core_x0 = ox - core_w * 0.5
    core_x1 = ox + core_w * 0.5

    if showcase_open_bay is None:
        mb.add_box(
            (ox, oy, z_base + total_h * 0.5),
            (core_w, core_d, total_h),
            wall_mat,
            uv_scale=0.26,
        )
    else:
        open_fl, open_bi = showcase_open_bay
        # Showcase room spans 3 structural bays (~12.6m long x depth_y wide) for authentic 48-desk classroom proportions
        b0 = max(0, min(n_bays - 3, open_bi))
        rx0 = x_start + b0 * bay_w
        rx1 = x_start + (b0 + 3) * bay_w
        rz0 = z_base + open_fl * floor_h
        rz1 = rz0 + floor_h

        if open_fl > 0:
            low_h = open_fl * floor_h
            mb.add_box((ox, oy, z_base + low_h * 0.5), (core_w, core_d, low_h), wall_mat, uv_scale=0.26)
        if open_fl < num_floors - 1:
            hi_h = (num_floors - 1 - open_fl) * floor_h
            mb.add_box((ox, oy, rz1 + hi_h * 0.5), (core_w, core_d, hi_h), wall_mat, uv_scale=0.26)
        if rx0 - core_x0 > 0.2:
            lw = rx0 - core_x0
            mb.add_box((core_x0 + lw * 0.5, oy, rz0 + floor_h * 0.5), (lw, core_d, floor_h), wall_mat, uv_scale=0.26)
        if core_x1 - rx1 > 0.2:
            rw = core_x1 - rx1
            mb.add_box((rx1 + rw * 0.5, oy, rz0 + floor_h * 0.5), (rw, core_d, floor_h), wall_mat, uv_scale=0.26)

        # Low sill walls & upper transom headers on front/back walls of the 3-bay showcase classroom
        sill_h = floor_h * 0.27
        head_h = floor_h * 0.19
        span_3b = rx1 - rx0
        rcx = (rx0 + rx1) * 0.5
        for wy_wall in (oy - depth_y * 0.5 + 0.14, oy + depth_y * 0.5 - 0.14):
            mb.add_box((rcx, wy_wall, rz0 + sill_h * 0.5), (span_3b, 0.22, sill_h), wall_mat, uv_scale=0.26)
            mb.add_box((rcx, wy_wall, rz1 - head_h * 0.5), (span_3b, 0.22, head_h), wall_mat, uv_scale=0.26)

    # Left & Right Stairwell Vertical Towers (slightly taller penthouse + vertical glass curtain strip)
    pent_h = 2.45
    for side_idx, sx in enumerate((ox - length_x * 0.5 + stair_w * 0.5, ox + length_x * 0.5 - stair_w * 0.5)):
        mb.add_box(
            (sx, oy, z_base + (total_h + pent_h) * 0.5),
            (stair_w + 0.18, depth_y + 0.36, total_h + pent_h),
            wall_mat,
            uv_scale=0.26,
            bevel=0.03,
        )
        # Ivory cornice cap on stairwell penthouse
        mb.add_box(
            (sx, oy, z_base + total_h + pent_h + 0.16),
            (stair_w + 0.65, depth_y + 0.82, 0.32),
            "MAT_IvoryTile",
            bevel=0.03,
        )
        # Vertical stairwell glass strip on front & back
        strip_h = total_h - 1.6
        for f_dir in ("-Y", "+Y"):
            fsign = -1.0 if f_dir == "-Y" else 1.0
            wy = oy + fsign * (depth_y * 0.5 + 0.16)
            mb.add_window_bay(
                (sx, wy, z_base + total_h * 0.5 + 0.2),
                width=min(1.85, stair_w * 0.52),
                height=strip_h,
                facing=f_dir,
                atlas_idx=(side_idx * 5 + 2) % 16,
                with_ac_louver=False,
            )

    # Floor-by-floor cantilevered corridor slabs, balustrades, columns & window bays
    back_facing = "+Y" if corridor_side == "-Y" else "-Y"
    back_sign = -corr_sign
    corr_outer_y = oy + corr_sign * (depth_y * 0.5 + corridor_depth)

    for fl in range(num_floors):
        fz = z_base + fl * floor_h
        win_cz = fz + floor_h * 0.54
        win_h = floor_h * 0.54

        # Exterior ivory spandrel belt around main block + cantilevered corridor slab
        mb.add_box(
            (ox, full_cy, fz + 0.14),
            (usable_x + 0.4, full_depth + 0.24, 0.28),
            "MAT_IvoryTile",
        )

        # Upper Floors (and ground arcade): Corridor balustrade on upper floors, entrance steps on ground floor
        x_corr_l = x_start + 0.12
        x_corr_r = x_start + usable_x - 0.12
        if fl > 0:
            mb.add_balustrade_run(
                (x_corr_l, corr_outer_y - corr_sign * 0.12, fz + 0.28),
                (x_corr_r, corr_outer_y - corr_sign * 0.12, fz + 0.28),
                height=1.06,
                post_spacing=1.6,
                rail_mat="MAT_StainlessSteel",
                lower_skirt_mat=trim_mat if (fl % 2 == 1) else "MAT_IvoryTile",
            )
        else:
            # Ground-floor central entrance steps
            for step_i in range(3):
                sw = 6.8 + step_i * 0.5
                sh = 0.15
                sy = corr_outer_y + corr_sign * (0.28 + step_i * 0.34)
                sz = oz + podium_h - (step_i + 0.5) * sh
                mb.add_box((ox, sy, sz), (sw, 0.36, sh), "MAT_GranitePlaza")

        # Structural colonnade piers along outer corridor edge & red-tile pilasters between bays
        for bi in range(n_bays + 1):
            px = x_start + bi * bay_w
            col_y = corr_outer_y - corr_sign * 0.22
            mb.add_box((px, col_y, fz + floor_h * 0.5), (0.42, 0.42, floor_h), wall_mat if fl % 2 == 0 else "MAT_IvoryTile")
            mb.add_box((px, col_y, fz + 0.36), (0.50, 0.50, 0.16), "MAT_WarmStone")
            mb.add_box((px, oy + back_sign * (depth_y * 0.5), fz + floor_h * 0.5), (0.44, 0.22, floor_h), wall_mat)
            mb.add_box((px, oy + corr_sign * (depth_y * 0.5), fz + floor_h * 0.5), (0.38, 0.18, floor_h), wall_mat)

        # Window bays on both Corridor wall and Rear exterior wall
        for bi in range(n_bays):
            bx = x_start + (bi + 0.5) * bay_w
            is_open_showcase = False
            if showcase_open_bay is not None:
                open_fl, open_bi = showcase_open_bay
                b0 = max(0, min(n_bays - 3, open_bi))
                is_open_showcase = (fl == open_fl) and (bi in (b0, b0 + 1, b0 + 2))
            atlas_a = (fl * 7 + bi * 3 + rng.randint(0, 2)) % 16
            atlas_b = (fl * 5 + bi * 2 + 1) % 16

            # Corridor-facing classroom window + classroom door
            wy_corr = oy + corr_sign * (depth_y * 0.5 - 0.04)
            mb.add_window_bay(
                (bx - 0.42, wy_corr, win_cz),
                width=bay_w * 0.54,
                height=win_h,
                facing=corridor_side,
                atlas_idx=atlas_a,
                with_ac_louver=False,
                transparent_glass=is_open_showcase,
            )
            door_x = bx + bay_w * 0.33
            door_h = 2.25
            door_mat = "MAT_ClearGlass" if is_open_showcase else "MAT_TerracottaRoof"
            mb.add_box((door_x, wy_corr, fz + 0.28 + door_h * 0.5), (0.96, 0.12, door_h), door_mat)

            # Rear exterior classroom window + external AC louver unit
            wy_back = oy + back_sign * (depth_y * 0.5 - 0.04)
            mb.add_window_bay(
                (bx - 0.28, wy_back, win_cz),
                width=bay_w * 0.62,
                height=win_h,
                facing=back_facing,
                atlas_idx=atlas_b,
                with_ac_louver=not is_open_showcase,
                transparent_glass=is_open_showcase,
            )

    # Top roof slab + cantilevered sun-shading cornice + red/ivory parapet wall
    roof_z = z_base + total_h
    mb.add_box((ox, full_cy, roof_z + 0.18), (length_x + 0.72, full_depth + 0.76, 0.36), "MAT_IvoryTile", bevel=0.03)
    # Perimeter roof parapet rails
    parapet_h = 0.95
    mb.add_box((ox, corr_outer_y - corr_sign * 0.16, roof_z + 0.36 + parapet_h * 0.5), (usable_x + 0.2, 0.24, parapet_h), wall_mat, bevel=0.02)
    mb.add_box((ox, oy + back_sign * (depth_y * 0.5 - 0.12), roof_z + 0.36 + parapet_h * 0.5), (usable_x + 0.2, 0.24, parapet_h), wall_mat, bevel=0.02)
    mb.add_box((ox, corr_outer_y - corr_sign * 0.16, roof_z + 0.36 + parapet_h + 0.08), (usable_x + 0.36, 0.34, 0.16), "MAT_WarmStone", bevel=0.02)
    mb.add_box((ox, oy + back_sign * (depth_y * 0.5 - 0.12), roof_z + 0.36 + parapet_h + 0.08), (usable_x + 0.36, 0.34, 0.16), "MAT_WarmStone", bevel=0.02)

    # End gable side windows on East/West walls
    for end_sign, facing in ((-1.0, "-X"), (1.0, "+X")):
        ex = ox + end_sign * (length_x * 0.5 + 0.06)
        for fl in range(num_floors):
            fz = z_base + fl * floor_h
            mb.add_window_bay(
                (ex, oy, fz + floor_h * 0.54),
                width=2.4,
                height=floor_h * 0.50,
                facing=facing,
                atlas_idx=(fl * 3 + 4) % 16,
                with_ac_louver=False,
            )
