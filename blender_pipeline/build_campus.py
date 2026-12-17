"""
Phase 1 Campus Builder for Shantou Chaoyang Experimental School (Old Campus).

Constructs the core ceremonial, administrative, and teaching landmarks at 1:1 metric scale:
- `ENV_CampusGround`: Master campus terrain, Chengbei 4th Road (`城北四路`), perimeter walls,
  wrought-iron railings, internal granite boulevards, and avenue streetlights.
- `BLDG_MainGate`: Chengbei 4th Road monumental portal, cantilevered wing canopy,
  golden `汕头市潮阳实验学校` lintel plaque, guardhouse, and stainless retractable gate.
- `BLDG_HonorGallery`: Ceremonial flag plaza, 12 Royal Palms (`大王椰迎宾大道`),
  `校训文化石`, stepped `升旗台`, and dual-wing covered `高考荣耀喜报长廊`.
- `BLDG_AdminLibrary`: 6-story central Administrative & Library Complex with grand portico,
  blue-glass atrium rotunda, and rooftop `育人为本 质量立校` monumental billboard.
- `BLDG_HighSchool`: 3-wing 6-story High School Teaching & Science Complex (`笃行楼` & `格物楼`)
  linked by multi-story covered skybridges, banyan reading courtyards, observatory dome,
  and a true hollow 3F Southeast showcase classroom cavity exported to `classroom_slot.json`.
- `BLDG_PrimarySchool`: Walled West-wing Primary School Courtyard (`小学部 · 启智书院`)
  with 4-story ochre-accented wings and vaulted `风雨操场` sports pavilion.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, Tuple

import bpy

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from arch_primitives import (  # noqa: E402
    PLAQUE_UV_CELLS,
    MaterialLibrary,
    MeshBuilder,
    build_teaching_wing,
    reset_clean_scene,
)

PROJECT_ROOT = PIPELINE_DIR.parent
PUBLIC_MODELS_DIR = PROJECT_ROOT / "public" / "models"
CLASSROOM_SLOT_PATH = PIPELINE_DIR / ".cache" / "classroom_slot.json"


def build_ground_and_perimeter(mat_lib: MaterialLibrary) -> bpy.types.Object:
    """Build campus ground base, Chengbei 4th Road, perimeter walls, and internal road grid."""
    mb = MeshBuilder("ENV_CampusGround", mat_lib)

    # Master campus green lawn & surrounding urban base
    mb.add_box((32.0, 28.0, -0.22), (465.0, 375.0, 0.40), "MAT_LawnGrass", uv_scale=0.12)

    # South Urban Arterial: Chengbei 4th Road (`城北四路`, Y in [-126, -98])
    mb.add_box((32.0, -112.0, -0.01), (465.0, 28.0, 0.06), "MAT_AsphaltRoad", uv_scale=0.18)
    # Double yellow centerline (interrupted at Main Gate intersection X in [-24, +24])
    for seg_cx, seg_w in ((-110.0, 172.0), (140.0, 232.0)):
        mb.add_box((seg_cx, -111.75, 0.03), (seg_w, 0.18, 0.02), "MAT_RoadLineYellow")
        mb.add_box((seg_cx, -112.25, 0.03), (seg_w, 0.18, 0.02), "MAT_RoadLineYellow")
        mb.add_box((seg_cx, -112.0, 0.14), (seg_w - 8.0, 1.5, 0.24), "MAT_GranitePlaza", bevel=0.03)
        mb.add_box((seg_cx, -112.0, 0.36), (seg_w - 9.2, 1.1, 0.28), "MAT_HedgeLeaf", bevel=0.05)

    # White dashed lane dividers & zebra crosswalk at Main Gate (X in [-9, +9])
    for lane_y in (-105.0, -119.0):
        for dx in range(-185, 245, 12):
            if -16 <= dx <= 16:
                continue
            mb.add_box((float(dx), lane_y, 0.03), (5.5, 0.18, 0.02), "MAT_RoadLineWhite")

    for zx in range(-110, -99, 2):
        mb.add_box((0.0, float(zx) + 0.5, 0.032), (10.0, 0.85, 0.02), "MAT_RoadLineWhite")

    # Urban brick sidewalks on north & south edges of Chengbei 4th Road
    mb.add_box((32.0, -94.5, 0.06), (465.0, 7.0, 0.16), "MAT_SidewalkBrick", uv_scale=0.35)
    mb.add_box((32.0, -129.0, 0.06), (465.0, 6.0, 0.16), "MAT_SidewalkBrick", uv_scale=0.35)

    # Internal Campus Granite & Asphalt Boulevards
    mb.add_box((0.0, -52.0, 0.02), (48.0, 76.0, 0.08), "MAT_GranitePlaza", uv_scale=0.22)
    mb.add_box((0.0, 28.0, 0.015), (92.0, 18.0, 0.07), "MAT_GranitePlaza", uv_scale=0.22)
    # East avenue between High School & 400m Stadium (X = 89)
    mb.add_box((89.0, 44.0, 0.015), (9.5, 260.0, 0.07), "MAT_AsphaltRoad", uv_scale=0.22)
    # West avenue between Central Plaza/Admin & Primary School / Pool (X = -48)
    mb.add_box((-48.0, 44.0, 0.015), (9.0, 260.0, 0.07), "MAT_AsphaltRoad", uv_scale=0.22)
    # North cross-campus boulevard between Teaching/Sports & Canteen/Dormitory zone (Y = 120)
    mb.add_box((34.0, 120.0, 0.015), (370.0, 10.5, 0.07), "MAT_AsphaltRoad", uv_scale=0.22)

    # Campus Perimeter Wall Helper (along X or along Y)
    def add_fence_x(x0: float, x1: float, y_pos: float) -> None:
        span = x1 - x0
        n_bays = max(1, int(round(span / 5.4)))
        bw = span / n_bays
        for i in range(n_bays + 1):
            px = x0 + i * bw
            mb.add_box((px, y_pos, 1.32), (0.62, 0.62, 2.64), "MAT_RedTile")
            mb.add_box((px, y_pos, 2.70), (0.76, 0.76, 0.14), "MAT_WarmStone")
        for i in range(n_bays):
            cx = x0 + (i + 0.5) * bw
            inner_w = bw - 0.60
            mb.add_box((cx, y_pos, 0.42), (inner_w, 0.34, 0.84), "MAT_GranitePlaza")
            mb.add_box((cx, y_pos, 0.88), (inner_w + 0.04, 0.42, 0.10), "MAT_WarmStone")
            mb.add_box((cx, y_pos, 2.38), (inner_w, 0.07, 0.06), "MAT_AluminumDark")
            mb.add_box((cx, y_pos, 1.06), (inner_w, 0.07, 0.05), "MAT_AluminumDark")
            n_pickets = max(4, int(inner_w / 0.32))
            for pk in range(n_pickets):
                kx = cx - inner_w * 0.5 + (pk + 0.5) * (inner_w / n_pickets)
                mb.add_box((kx, y_pos, 1.74), (0.035, 0.035, 1.44), "MAT_AluminumDark")

    def add_fence_y(y0: float, y1: float, x_pos: float) -> None:
        span = y1 - y0
        n_bays = max(1, int(round(span / 5.6)))
        bw = span / n_bays
        for i in range(n_bays + 1):
            py = y0 + i * bw
            mb.add_box((x_pos, py, 1.32), (0.62, 0.62, 2.64), "MAT_RedTile")
            mb.add_box((x_pos, py, 2.70), (0.76, 0.76, 0.14), "MAT_WarmStone")
        for i in range(n_bays):
            cy = y0 + (i + 0.5) * bw
            inner_l = bw - 0.60
            mb.add_box((x_pos, cy, 0.42), (0.34, inner_l, 0.84), "MAT_GranitePlaza")
            mb.add_box((x_pos, cy, 0.88), (0.42, inner_l + 0.04, 0.10), "MAT_WarmStone")
            mb.add_box((x_pos, cy, 2.38), (0.07, inner_l, 0.06), "MAT_AluminumDark")
            mb.add_box((x_pos, cy, 1.06), (0.07, inner_l, 0.05), "MAT_AluminumDark")
            n_pickets = max(4, int(inner_l / 0.32))
            for pk in range(n_pickets):
                ky = cy - inner_l * 0.5 + (pk + 0.5) * (inner_l / n_pickets)
                mb.add_box((x_pos, ky, 1.74), (0.035, 0.035, 1.44), "MAT_AluminumDark")

    # Complete 4-sided Old Campus boundary walls (gap at X in [-22.5, +22.5] on South wall for Main Gate)
    add_fence_x(-154.0, -22.5, -90.0)
    add_fence_x(22.5, 224.0, -90.0)
    add_fence_x(-154.0, 224.0, 184.0)
    add_fence_y(-90.0, 184.0, -154.0)
    add_fence_y(-90.0, 184.0, 224.0)

    # Municipal & Internal Boulevard Streetlights
    for lx in range(-140, 220, 28):
        mb.add_campus_streetlight((float(lx), -96.5, 0.14), height=6.4, double_arm=False, rot_z=-math.pi * 0.5)
    for ay in range(-20, 170, 24):
        mb.add_campus_streetlight((-43.0, float(ay), 0.05), height=5.2, double_arm=True, rot_z=0.0)
        mb.add_campus_streetlight((84.0, float(ay), 0.05), height=5.2, double_arm=True, rot_z=0.0)
    for nx in range(-130, 200, 28):
        mb.add_campus_streetlight((float(nx), 125.6, 0.05), height=5.2, double_arm=False, rot_z=-math.pi * 0.5)

    # Roadside shade trees along Chengbei 4th Road sidewalk
    for idx, tx in enumerate(range(-142, 216, 20)):
        if -28 <= tx <= 28:
            continue
        mb.add_banyan_tree((float(tx), -93.2, 0.12), scale=0.78, seed=300 + idx, with_planter=True)

    return mb.finalize(
        extras={
            "landmark_id": "campus_ground",
            "title_cn": "城北四路与老校区路网基底",
            "zone_cn": "校园基础设施",
            "interactive": False,
        }
    )


def build_main_gate(mat_lib: MaterialLibrary) -> bpy.types.Object:
    """Build `BLDG_MainGate`: Chengbei 4th Road monumental campus gate & guardhouse."""
    mb = MeshBuilder("BLDG_MainGate", mat_lib)
    gy = -90.0

    # Entrance granite apron & driveway threshold
    mb.add_box((0.0, gy, 0.05), (46.0, 11.5, 0.12), "MAT_GranitePlaza", bevel=0.03)

    # Twin Main Monumental Pylons (X = -11.8 and +11.8) & Outer Pedestrian Piers (X = -21.2 and +21.2)
    for sign in (-1.0, 1.0):
        px = sign * 11.8
        # Stepped dark-granite plinth
        mb.add_box((px, gy, 0.45), (3.6, 4.2, 0.90), "MAT_DarkGranite", bevel=0.04)
        # Main red-tile monumental pier shaft + ivory side pilasters + golden vertical flute
        mb.add_box((px, gy, 4.45), (3.1, 3.5, 7.10), "MAT_RedTile", bevel=0.04)
        mb.add_box((px - sign * 1.38, gy, 4.45), (0.52, 3.75, 7.10), "MAT_IvoryTile", bevel=0.03)
        mb.add_box((px, gy - 1.80, 4.35), (0.24, 0.14, 6.20), "MAT_GoldBrass", bevel=0.01)

        # Outer pedestrian archway pier
        ox = sign * 21.2
        mb.add_box((ox, gy, 0.38), (2.4, 2.8, 0.76), "MAT_DarkGranite", bevel=0.03)
        mb.add_box((ox, gy, 3.35), (2.0, 2.3, 5.20), "MAT_RedTile", bevel=0.03)
        mb.add_box((ox, gy, 6.10), (2.45, 2.75, 0.36), "MAT_IvoryTile", bevel=0.03)

        # Side pedestrian passage lintel beam connecting main pier to outer pier
        mid_side_x = sign * 16.5
        mb.add_box((mid_side_x, gy, 5.45), (7.6, 1.65, 0.75), "MAT_IvoryTile", bevel=0.03)
        mb.add_box((mid_side_x, gy, 5.95), (8.2, 2.15, 0.28), "MAT_RedTile", bevel=0.02)

    # Grand Cantilevered Main Portal Beam & Modern Wing Canopy (Z = 6.2m..8.8m)
    mb.add_box((0.0, gy, 6.65), (27.2, 2.45, 1.75), "MAT_RedTile", bevel=0.04)
    # Sweeping multi-tier ivory architectural canopy overhang
    mb.add_box((0.0, gy - 0.15, 7.76), (33.6, 4.85, 0.48), "MAT_IvoryTile", bevel=0.05, bevel_segments=2)
    mb.add_box((0.0, gy - 0.25, 8.16), (36.4, 5.65, 0.34), "MAT_WarmStone", bevel=0.04)
    mb.add_box((0.0, gy - 0.15, 8.44), (29.0, 3.80, 0.24), "MAT_RedTile", bevel=0.03)

    # Recessed night soffit downlights beneath main portal canopy
    for lx in range(-10, 11, 4):
        mb.add_box((float(lx), gy - 0.3, 7.50), (0.95, 0.45, 0.06), "MAT_LampGlow")

    # Iconic Golden School Name Plaque (`汕头市潮阳实验学校`) facing Chengbei 4th Road (-Y) & Campus (+Y)
    mb.add_framed_sign(
        center=(0.0, gy - 1.32, 6.65),
        width=18.2,
        height=2.25,
        depth=0.22,
        sign_mat="MAT_SignMainGate",
        frame_mat="MAT_GoldBrass",
        facing="-Y",
    )
    mb.add_framed_sign(
        center=(0.0, gy + 1.32, 6.65),
        width=16.4,
        height=1.95,
        depth=0.20,
        sign_mat="MAT_SignMottoStone",
        frame_mat="MAT_GoldBrass",
        facing="+Y",
    )

    # Security & Reception Guardhouse (`门卫接待室`) tucked inside West side bay (X = -16.5, Y = -87.4)
    gx, gh_y = -16.5, gy + 2.3
    mb.add_box((gx, gh_y, 1.75), (5.8, 3.8, 3.30), "MAT_IvoryTile", bevel=0.03)
    mb.add_box((gx, gh_y, 0.42), (6.0, 4.0, 0.84), "MAT_RedTile", bevel=0.02)
    mb.add_box((gx, gh_y, 3.55), (6.7, 4.6, 0.32), "MAT_WarmStone", bevel=0.03)
    mb.add_window_bay((gx, gh_y - 1.92, 1.95), width=3.4, height=1.55, facing="-Y", atlas_idx=0)
    mb.add_window_bay((gx + 2.92, gh_y, 1.95), width=2.2, height=1.55, facing="+X", atlas_idx=1)

    # Brushed Stainless-Steel Retractable Accordion Gate (`电动伸缩门`, spanning X = -9.8..+3.5, leaving east lane welcomingly open)
    gate_x0, gate_x1 = -9.8, 3.6
    n_lattice = 18
    step_x = (gate_x1 - gate_x0) / n_lattice
    mb.add_box(((gate_x0 + gate_x1) * 0.5, gy, 1.36), (gate_x1 - gate_x0 + 0.3, 0.36, 0.08), "MAT_StainlessSteel")
    mb.add_box((gate_x1 + 0.25, gy, 0.74), (0.55, 0.58, 1.42), "MAT_AluminumDark", bevel=0.03)
    mb.add_box((gate_x1 + 0.25, gy - 0.30, 1.05), (0.38, 0.04, 0.24), "MAT_LampGlow")
    for i in range(n_lattice + 1):
        lx = gate_x0 + i * step_x
        mb.add_box((lx, gy, 0.72), (0.055, 0.34, 1.32), "MAT_StainlessSteel")
        if i < n_lattice:
            mx = lx + step_x * 0.5
            mb.add_box((mx, gy - 0.14, 0.72), (step_x * 1.15, 0.03, 0.04), "MAT_StainlessSteel", rot_z=0.35)
            mb.add_box((mx, gy + 0.14, 0.72), (step_x * 1.15, 0.03, 0.04), "MAT_StainlessSteel", rot_z=-0.35)

    # Flanking floral welcome planters outside the main gate piers
    for sign in (-1.0, 1.0):
        fx = sign * 15.8
        fy = gy - 3.1
        mb.add_box((fx, fy, 0.28), (6.4, 1.6, 0.56), "MAT_GranitePlaza", bevel=0.04)
        mb.add_box((fx, fy, 0.68), (5.9, 1.2, 0.38), "MAT_HedgeLeaf", bevel=0.08, bevel_segments=2)

    return mb.finalize(
        extras={
            "landmark_id": "main_gate",
            "title_cn": "城北四路主校门",
            "zone_cn": "南侧礼仪入口区",
            "interactive": True,
        }
    )


def build_honor_gallery_and_plaza(mat_lib: MaterialLibrary) -> bpy.types.Object:
    """Build `BLDG_HonorGallery`: Flag podium, Motto stone, Royal Palm boulevard & Gaokao Honor Galleries."""
    mb = MeshBuilder("BLDG_HonorGallery", mat_lib)

    # 1. Carved School Motto Stone (`校训文化石`: `养德 · 迪智 · 励志 · 创优`) at (0, -68, 0)
    my = -68.0
    mb.add_box((0.0, my, 0.22), (12.8, 3.8, 0.44), "MAT_DarkGranite", bevel=0.04)
    mb.add_box((0.0, my, 0.56), (11.6, 2.9, 0.28), "MAT_HedgeLeaf", bevel=0.06)
    mb.add_box((0.0, my, 0.78), (10.2, 1.45, 0.44), "MAT_DarkGranite", bevel=0.04)
    mb.add_framed_sign(
        center=(0.0, my, 2.15),
        width=9.4,
        height=2.35,
        depth=0.68,
        sign_mat="MAT_SignMottoStone",
        frame_mat="MAT_WarmStone",
        facing="-Y",
        double_sided=True,
    )

    # 2. Ceremonial Flag-Raising Podium (`升旗台`) at (0, -38, 0)
    fy = -38.0
    mb.add_box((0.0, fy, 0.18), (11.2, 8.6, 0.36), "MAT_GranitePlaza", bevel=0.03)
    mb.add_box((0.0, fy, 0.52), (8.8, 6.4, 0.36), "MAT_WarmStone", bevel=0.03)
    mb.add_box((0.0, fy + 0.4, 0.92), (3.4, 2.6, 0.52), "MAT_DarkGranite", bevel=0.03)

    # Stainless balustrades around upper flag dais (left, right, back)
    mb.add_balustrade_run((-4.2, fy - 3.0, 0.70), (-4.2, fy + 3.0, 0.70), height=0.95, lower_skirt_mat=None)
    mb.add_balustrade_run((4.2, fy - 3.0, 0.70), (4.2, fy + 3.0, 0.70), height=0.95, lower_skirt_mat=None)
    mb.add_balustrade_run((-4.2, fy + 3.0, 0.70), (4.2, fy + 3.0, 0.70), height=0.95, lower_skirt_mat=None)

    # Center 16m National Flagpole + Two 13.8m Flanking School Flagpoles
    for pole_x, pole_h, flag_z in ((0.0, 16.2, 14.9), (-1.15, 14.0, 12.6), (1.15, 14.0, 12.6)):
        mb.add_cylinder((pole_x, fy + 0.4, 1.18 + pole_h * 0.5), 0.13, 0.055, pole_h, "MAT_StainlessSteel", segments=14)
        mb.add_cylinder((pole_x, fy + 0.4, 1.24 + pole_h), 0.11, 0.11, 0.18, "MAT_GoldBrass", segments=12)
        # 3D gently billowing flag mesh (4 wave segments along +X breeze)
        fw = 2.45 if abs(pole_x) < 0.1 else 1.95
        fh = fw * 0.66
        fmat = "MAT_RedFlag" if abs(pole_x) < 0.1 else ("MAT_RedTile" if pole_x < 0 else "MAT_PrimaryOchre")
        segs = 5
        for s in range(segs):
            u0, u1 = s / segs, (s + 1) / segs
            x0, x1 = pole_x + 0.07 + u0 * fw, pole_x + 0.07 + u1 * fw
            y0 = fy + 0.4 + math.sin(u0 * math.pi * 1.6 + pole_x) * 0.22 * u0
            y1 = fy + 0.4 + math.sin(u1 * math.pi * 1.6 + pole_x) * 0.22 * u1
            mb.add_uv_quad(
                (x0, y0, flag_z - fh * 0.5),
                (x1, y1, flag_z - fh * 0.5),
                (x1, y1, flag_z + fh * 0.5),
                (x0, y0, flag_z + fh * 0.5),
                fmat,
            )

    # 3. 12 Signature Royal Palms (`大王椰迎宾大道`) + Plaza Streetlights
    palm_ys = [-76.0, -66.0, -56.0, -46.0, -36.0, -26.0]
    for idx, py in enumerate(palm_ys):
        mb.add_royal_palm((-16.2, py, 0.05), height=11.8 + (idx % 3) * 0.6, seed=10 + idx, with_planter=True)
        mb.add_royal_palm((16.2, py, 0.05), height=11.8 + ((idx + 1) % 3) * 0.6, seed=30 + idx, with_planter=True)
        if idx % 2 == 0:
            mb.add_campus_streetlight((-13.0, py + 5.0, 0.06), height=5.0, double_arm=False, rot_z=0.0)
            mb.add_campus_streetlight((13.0, py + 5.0, 0.06), height=5.0, double_arm=False, rot_z=math.pi)

    # 4. Dual-Wing Covered Gaokao Honor Roll Galleries (`高考荣耀喜报宣传栏`) at X = -26.5 and +26.5
    for side_sign in (-1.0, 1.0):
        gx = side_sign * 26.5
        facing = "+X" if side_sign < 0 else "-X"
        # Stepped granite gallery walkway
        mb.add_box((gx, -51.0, 0.14), (4.2, 34.0, 0.28), "MAT_GranitePlaza", bevel=0.03)
        # Overhanging pavilion colonnade canopy
        mb.add_box((gx, -51.0, 3.68), (4.5, 34.8, 0.22), "MAT_AluminumDark", bevel=0.02)
        mb.add_box((gx, -51.0, 3.90), (4.9, 35.4, 0.24), "MAT_RedTile", bevel=0.03)

        # 4 pairs of dark-aluminum pavilion columns + 3 illuminated showcase boards
        for ci in range(4):
            cy = -66.0 + ci * 10.0
            mb.add_box((gx - 1.4, cy, 1.96), (0.24, 0.24, 3.45), "MAT_RedTile", bevel=0.02)
            mb.add_box((gx + 1.4, cy, 1.96), (0.24, 0.24, 3.45), "MAT_RedTile", bevel=0.02)

        for bi in range(3):
            by = -61.0 + bi * 10.0
            mb.add_framed_sign(
                center=(gx, by, 2.05),
                width=8.6,
                height=2.35,
                depth=0.32,
                sign_mat="MAT_SignHonorRoll",
                frame_mat="MAT_GoldBrass",
                facing=facing,
                double_sided=True,
            )
            mb.add_box((gx, by, 3.54), (0.35, 7.8, 0.06), "MAT_LampGlow")

    return mb.finalize(
        extras={
            "landmark_id": "honor_gallery",
            "title_cn": "升旗礼仪广场与高考荣耀长廊",
            "zone_cn": "南侧礼仪文化轴",
            "interactive": True,
        }
    )


def build_admin_library_complex(mat_lib: MaterialLibrary) -> bpy.types.Object:
    """Build `BLDG_AdminLibrary`: Central 6-story Administrative & Library Complex + Roof Slogan."""
    mb = MeshBuilder("BLDG_AdminLibrary", mat_lib)
    oy = 8.0
    num_floors = 6
    floor_h = 4.0
    total_h = num_floors * floor_h  # 24.0m
    podium_h = 1.05

    # Elevated ceremonial granite podium + wide monumental front staircase (Y = -13.5..-6.0)
    mb.add_box((0.0, oy, podium_h * 0.5), (70.0, 29.0, podium_h), "MAT_GranitePlaza", bevel=0.05)
    n_steps = 7
    for st in range(n_steps):
        st_h = podium_h / n_steps
        sy = -6.5 - (st + 0.5) * 0.95
        sz = podium_h - (st + 0.5) * st_h
        mb.add_box((0.0, sy, sz), (18.5 + st * 0.6, 1.0, st_h), "MAT_GranitePlaza")
    # Stair cheek walls
    for sx in (-10.6, 10.6):
        mb.add_box((sx, -9.8, 0.68), (1.1, 7.2, 1.36), "MAT_WarmStone", bevel=0.04)

    z0 = podium_h

    # Symmetrical Left & Right 6-Story Library/Office Wings (X in [-33..-10] and [+10..+33])
    for side in (-1.0, 1.0):
        wx = side * 21.5
        w_len = 23.0
        w_dep = 22.0
        mb.add_box((wx, oy, z0 + total_h * 0.5), (w_len, w_dep, total_h), "MAT_RedTile", uv_scale=0.26)

        # Horizontal ivory spandrel sun-ledges & vertical pilasters + window bays on South (-Y) & North (+Y)
        n_bays = 5
        bw = (w_len - 2.4) / n_bays
        x_left = wx - (w_len - 2.4) * 0.5
        for fl in range(num_floors):
            fz = z0 + fl * floor_h
            mb.add_box((wx, oy, fz + 0.16), (w_len + 0.45, w_dep + 0.50, 0.32), "MAT_IvoryTile", bevel=0.02)
            for bi in range(n_bays + 1):
                px = x_left + bi * bw
                mb.add_box((px, oy - w_dep * 0.5, fz + floor_h * 0.5), (0.48, 0.36, floor_h), "MAT_IvoryTile")
                mb.add_box((px, oy + w_dep * 0.5, fz + floor_h * 0.5), (0.48, 0.32, floor_h), "MAT_RedTile")
            for bi in range(n_bays):
                bx = x_left + (bi + 0.5) * bw
                mb.add_window_bay(
                    (bx, oy - w_dep * 0.5 - 0.04, fz + floor_h * 0.55),
                    width=bw * 0.68,
                    height=floor_h * 0.54,
                    facing="-Y",
                    atlas_idx=(fl * 3 + bi + (0 if side < 0 else 5)) % 16,
                )
                mb.add_window_bay(
                    (bx, oy + w_dep * 0.5 + 0.04, fz + floor_h * 0.55),
                    width=bw * 0.68,
                    height=floor_h * 0.54,
                    facing="+Y",
                    atlas_idx=(fl * 5 + bi + 2) % 16,
                    with_ac_louver=True,
                )

        # Wing roof cornice & parapet
        rz = z0 + total_h
        mb.add_box((wx, oy, rz + 0.22), (w_len + 1.1, w_dep + 1.1, 0.44), "MAT_IvoryTile", bevel=0.04)
        mb.add_box((wx, oy - w_dep * 0.5, rz + 0.90), (w_len + 0.6, 0.35, 0.95), "MAT_RedTile", bevel=0.02)
        mb.add_box((wx, oy + w_dep * 0.5, rz + 0.90), (w_len + 0.6, 0.35, 0.95), "MAT_RedTile", bevel=0.02)

    # Central Atrium & Library Rotunda Core (X in [-10.5, +10.5], taller stepped crown to Z = 29.5m)
    center_h = total_h + 2.4
    mb.add_box((0.0, oy + 0.5, z0 + center_h * 0.5), (21.0, 24.5, center_h), "MAT_IvoryTile", bevel=0.04)
    # Multi-story blue reflective glass curtain wall on South facade with aluminum mullion grid
    cw_w, cw_h = 15.6, total_h - 4.2
    cw_cz = z0 + 4.0 + cw_h * 0.5
    cw_y = oy - 11.85
    mb.add_box((0.0, cw_y, cw_cz), (cw_w, 0.28, cw_h), "MAT_AtriumGlass")
    for mx in [i * 2.6 for i in range(-3, 4)]:
        mb.add_box((mx, cw_y - 0.14, cw_cz), (0.12, 0.16, cw_h + 0.2), "MAT_AluminumDark")
    for fl in range(1, num_floors):
        tz = z0 + fl * floor_h
        mb.add_box((0.0, cw_y - 0.14, tz), (cw_w + 0.2, 0.18, 0.14), "MAT_AluminumDark")

    # Monumental 3-Story Front Colonnade Portico (Y = -6.2)
    port_h = 11.8
    port_y = oy - 13.6
    mb.add_box((0.0, port_y + 1.2, z0 + port_h + 0.42), (19.6, 3.8, 0.84), "MAT_IvoryTile", bevel=0.04)
    mb.add_box((0.0, port_y + 1.2, z0 + port_h + 1.05), (20.4, 4.3, 0.42), "MAT_RedTile", bevel=0.03)
    for px in (-8.4, -5.0, -1.7, 1.7, 5.0, 8.4):
        mb.add_box((px, port_y, z0 + 0.45), (1.05, 1.05, 0.90), "MAT_DarkGranite", bevel=0.03)
        mb.add_box((px, port_y, z0 + port_h * 0.5), (0.82, 0.82, port_h), "MAT_IvoryTile", bevel=0.03)

    # Entrance Building Plaque (`行政图书综合楼`)
    mb.add_framed_sign(
        center=(0.0, port_y - 0.58, z0 + port_h + 0.42),
        width=6.8,
        height=1.15,
        depth=0.18,
        sign_mat="MAT_SignPlaques",
        frame_mat="MAT_GoldBrass",
        facing="-Y",
        uv_rect=PLAQUE_UV_CELLS["admin_library"],
    )

    # Stepped Architectural Crown Pavilion & Rooftop Monumental Slogan (`育人为本 质量立校`)
    crown_z = z0 + center_h
    mb.add_box((0.0, oy + 0.5, crown_z + 1.15), (14.5, 14.5, 2.30), "MAT_RedTile", bevel=0.04)
    mb.add_box((0.0, oy + 0.5, crown_z + 2.55), (16.2, 16.2, 0.50), "MAT_IvoryTile", bevel=0.04)

    # Rooftop Steel Truss Frame + Monumental Slogan Billboard (`24m x 2.8m`) at South roof edge
    sign_y = oy - 9.8
    sign_cz = z0 + total_h + 2.35
    for tx in range(-11, 12, 4):
        mb.add_box((float(tx), sign_y + 0.55, sign_cz - 0.35), (0.14, 1.1, 2.6), "MAT_AluminumDark")
    mb.add_framed_sign(
        center=(0.0, sign_y, sign_cz),
        width=23.6,
        height=2.85,
        depth=0.26,
        sign_mat="MAT_SignRoofSlogan",
        frame_mat="MAT_GoldBrass",
        facing="-Y",
    )

    return mb.finalize(
        extras={
            "landmark_id": "admin_library",
            "title_cn": "行政图书综合楼",
            "zone_cn": "中轴核心区",
            "interactive": True,
        }
    )


def build_high_school_complex(mat_lib: MaterialLibrary) -> Tuple[bpy.types.Object, Dict[str, float]]:
    """
    Build `BLDG_HighSchool`: 3-Wing 6-Story High School Teaching & Science Complex
    (`笃行一楼` / `笃行二楼` / `格物科学实验楼`), multi-floor covered skybridges,
    landscaped reading courtyards, and hollow 3F Southeast Grade-12 showcase classroom cavity.
    """
    mb = MeshBuilder("BLDG_HighSchool", mat_lib)

    ox = 49.0
    length_x = 66.0
    depth_y = 10.6
    bay_w = 4.2
    num_floors = 6
    floor_h = 3.9
    podium_h = 0.45

    # Exact metric coordinates of the 3-bay 3F Southeast Showcase Classroom (floor idx 2, bays 10, 11, 12)
    n_bays = int(round((length_x - 7.2) / bay_w))  # 14 bays
    usable_x = n_bays * bay_w  # 58.8m
    stair_w = (length_x - usable_x) * 0.5  # 3.6m
    x_start = ox - length_x * 0.5 + stair_w  # 19.6m
    open_fl, open_bi = 2, 10
    classroom_slot = {
        "wing_center_y": 44.0,
        "x_min": round(x_start + open_bi * bay_w + 0.22, 3),
        "x_max": round(x_start + (open_bi + 3) * bay_w - 0.22, 3),
        "y_min": round(44.0 - depth_y * 0.5 + 0.24, 3),
        "y_max": round(44.0 + depth_y * 0.5 - 0.24, 3),
        "z_floor": round(podium_h + open_fl * floor_h + 0.28, 3),
        "z_ceiling": round(podium_h + (open_fl + 1) * floor_h - 0.06, 3),
        "corridor_y": round(44.0 - depth_y * 0.5 - 1.1, 3),
    }

    # 1. South Wing (`笃行一楼` - Senior Grade 12 Wing with open 3F showcase classroom)
    build_teaching_wing(
        mb,
        origin=(ox, 44.0, 0.0),
        length_x=length_x,
        depth_y=depth_y,
        num_floors=num_floors,
        floor_h=floor_h,
        bay_w=bay_w,
        corridor_side="-Y",
        corridor_depth=2.2,
        showcase_open_bay=(open_fl, open_bi),
        seed=101,
    )
    mb.add_framed_sign(
        center=(ox, 44.0 - depth_y * 0.5 - 2.32, podium_h + floor_h - 0.35),
        width=5.4,
        height=0.92,
        depth=0.14,
        sign_mat="MAT_SignPlaques",
        frame_mat="MAT_GoldBrass",
        facing="-Y",
        uv_rect=PLAQUE_UV_CELLS["high_school"],
    )

    # 2. Middle Wing (`笃行二楼` - Grade 10/11 Teaching Wing)
    build_teaching_wing(
        mb,
        origin=(ox, 74.0, 0.0),
        length_x=length_x,
        depth_y=depth_y,
        num_floors=num_floors,
        floor_h=floor_h,
        bay_w=bay_w,
        corridor_side="-Y",
        corridor_depth=2.2,
        seed=202,
    )

    # 3. North Wing (`格物科学实验楼` - Science & Laboratory Wing + Rooftop Observatory Dome)
    build_teaching_wing(
        mb,
        origin=(ox, 104.0, 0.0),
        length_x=length_x,
        depth_y=11.4,
        num_floors=num_floors,
        floor_h=floor_h,
        bay_w=bay_w,
        corridor_side="-Y",
        corridor_depth=2.2,
        seed=303,
    )
    mb.add_framed_sign(
        center=(ox, 104.0 - 5.7 - 2.32, podium_h + floor_h - 0.35),
        width=5.4,
        height=0.92,
        depth=0.14,
        sign_mat="MAT_SignPlaques",
        frame_mat="MAT_GoldBrass",
        facing="-Y",
        uv_rect=PLAQUE_UV_CELLS["science_lab"],
    )
    # Rooftop Science Observatory Drum & Silver Hemisphere Dome at East end of Science Wing
    dome_z0 = podium_h + num_floors * floor_h + 0.36
    mb.add_cylinder((73.0, 104.0, dome_z0 + 1.3), 3.1, 3.1, 2.6, "MAT_IvoryTile", segments=20)
    mb.add_cylinder((73.0, 104.0, dome_z0 + 2.75), 3.25, 2.85, 0.4, "MAT_RedTile", segments=20)
    mb.add_cylinder((73.0, 104.0, dome_z0 + 3.85), 2.85, 0.45, 1.9, "MAT_StainlessSteel", segments=20)

    # 4. Multi-Story Covered Skybridges (`连廊`) linking South <-> Middle <-> North wings at X = 26.0 and X = 72.0
    for bridge_x in (26.0, 72.0):
        for y_start, y_end in ((49.5, 66.4), (79.5, 96.0)):
            b_len = y_end - y_start
            b_cy = (y_start + y_end) * 0.5
            # Support columns every ~5.6m
            for cy_col in (y_start + 2.2, b_cy, y_end - 2.2):
                total_bh = podium_h + num_floors * floor_h
                mb.add_box((bridge_x - 1.55, cy_col, total_bh * 0.5), (0.42, 0.42, total_bh), "MAT_RedTile", bevel=0.02)
                mb.add_box((bridge_x + 1.55, cy_col, total_bh * 0.5), (0.42, 0.42, total_bh), "MAT_RedTile", bevel=0.02)
            for fl in range(num_floors):
                fz = podium_h + fl * floor_h
                mb.add_box((bridge_x, b_cy, fz + 0.14), (3.6, b_len, 0.28), "MAT_IvoryTile", bevel=0.02)
                if fl > 0:
                    mb.add_balustrade_run(
                        (bridge_x - 1.62, y_start + 0.2, fz + 0.28),
                        (bridge_x - 1.62, y_end - 0.2, fz + 0.28),
                        height=1.04,
                        lower_skirt_mat="MAT_IvoryTile",
                    )
                    mb.add_balustrade_run(
                        (bridge_x + 1.62, y_start + 0.2, fz + 0.28),
                        (bridge_x + 1.62, y_end - 0.2, fz + 0.28),
                        height=1.04,
                        lower_skirt_mat="MAT_IvoryTile",
                    )
            # Bridge top roof cover
            top_rz = podium_h + num_floors * floor_h
            mb.add_box((bridge_x, b_cy, top_rz + 0.18), (4.1, b_len + 0.4, 0.32), "MAT_RedTile", bevel=0.03)

    # 5. Landscaped Inner Reading Courtyards (Banyan trees, stone reading benches & garden paths)
    for idx, cy_yard in enumerate((58.5, 88.5)):
        mb.add_box((ox, cy_yard, 0.03), (40.0, 12.5, 0.08), "MAT_GranitePlaza", uv_scale=0.3)
        mb.add_banyan_tree((ox - 11.0, cy_yard, 0.06), scale=0.95, seed=40 + idx * 3, with_planter=True)
        mb.add_banyan_tree((ox + 11.0, cy_yard, 0.06), scale=0.95, seed=41 + idx * 3, with_planter=True)
        # Central courtyard flowerbed & stone reading benches
        mb.add_box((ox, cy_yard, 0.24), (8.4, 2.4, 0.44), "MAT_GranitePlaza", bevel=0.04)
        mb.add_box((ox, cy_yard, 0.56), (7.8, 1.8, 0.36), "MAT_HedgeLeaf", bevel=0.08, bevel_segments=2)
        for bx_bench in (ox - 5.5, ox + 5.5):
            mb.add_box((bx_bench, cy_yard - 3.6, 0.26), (2.2, 0.55, 0.46), "MAT_WarmStone", bevel=0.03)
            mb.add_box((bx_bench, cy_yard + 3.6, 0.26), (2.2, 0.55, 0.46), "MAT_WarmStone", bevel=0.03)

    obj = mb.finalize(
        extras={
            "landmark_id": "high_school",
            "title_cn": "高中部连廊教学楼群与实验楼",
            "zone_cn": "中东翼核心教学区",
            "interactive": True,
        }
    )
    return obj, classroom_slot


def build_primary_school_courtyard(mat_lib: MaterialLibrary) -> bpy.types.Object:
    """Build `BLDG_PrimarySchool`: Walled West-wing Primary School Courtyard & Covered 风雨操场."""
    mb = MeshBuilder("BLDG_PrimarySchool", mat_lib)

    ox = -96.0
    floor_h = 3.6
    num_floors = 4

    # 1. Courtyard granite paving & welcoming East Arched Entrance Portal at X = -56, Y = -3
    mb.add_box((ox, 10.0, 0.025), (84.0, 96.0, 0.07), "MAT_GranitePlaza", uv_scale=0.25)

    gate_x, gate_y = -56.0, -3.0
    for sy in (-3.8, 3.8):
        mb.add_box((gate_x, gate_y + sy, 2.2), (1.4, 1.4, 4.4), "MAT_RedTile", bevel=0.03)
        mb.add_box((gate_x, gate_y + sy, 4.55), (1.7, 1.7, 0.3), "MAT_PrimaryOchre", bevel=0.03)
    mb.add_box((gate_x, gate_y, 4.85), (1.6, 9.6, 0.78), "MAT_IvoryTile", bevel=0.04)
    mb.add_framed_sign(
        center=(gate_x + 0.86, gate_y, 4.85),
        width=5.6,
        height=0.92,
        depth=0.14,
        sign_mat="MAT_SignPlaques",
        frame_mat="MAT_GoldBrass",
        facing="+X",
        uv_rect=PLAQUE_UV_CELLS["primary_school"],
    )

    # Low decorative courtyard partition fence along East boundary (X = -56)
    for fy_seg in ((-30.0, -8.0), (2.0, 54.0)):
        seg_l = fy_seg[1] - fy_seg[0]
        seg_cy = (fy_seg[0] + fy_seg[1]) * 0.5
        mb.add_box((gate_x, seg_cy, 0.32), (0.36, seg_l, 0.64), "MAT_IvoryTile", bevel=0.02)
        mb.add_balustrade_run(
            (gate_x, fy_seg[0], 0.64),
            (gate_x, fy_seg[1], 0.64),
            height=0.88,
            post_spacing=1.6,
            rail_mat="MAT_AluminumDark",
            lower_skirt_mat=None,
        )

    # 2. U-Shaped 4-Story Primary School Teaching Wings (warm red + ivory + sunny ochre accents)
    build_teaching_wing(
        mb,
        origin=(ox, -22.0, 0.0),
        length_x=54.0,
        depth_y=9.8,
        num_floors=num_floors,
        floor_h=floor_h,
        bay_w=3.9,
        corridor_side="+Y",
        corridor_depth=2.0,
        primary_style=True,
        seed=501,
    )
    build_teaching_wing(
        mb,
        origin=(ox, 16.0, 0.0),
        length_x=54.0,
        depth_y=9.8,
        num_floors=num_floors,
        floor_h=floor_h,
        bay_w=3.9,
        corridor_side="-Y",
        corridor_depth=2.0,
        primary_style=True,
        seed=502,
    )

    # Connecting West Clock-Gable Wing (`X = -126.5, Y in [-22, +16]`)
    total_ph = 0.45 + num_floors * floor_h
    mb.add_box((-126.5, -3.0, total_ph * 0.5), (7.6, 30.0, total_ph), "MAT_RedTile", bevel=0.03)
    for fl in range(num_floors):
        fz = 0.45 + fl * floor_h
        mb.add_box((-122.0, -3.0, fz + 0.14), (2.2, 27.0, 0.28), "MAT_IvoryTile", bevel=0.02)
        if fl > 0:
            mb.add_balustrade_run(
                (-121.0, -16.0, fz + 0.28),
                (-121.0, 10.0, fz + 0.28),
                height=1.0,
                lower_skirt_mat="MAT_PrimaryOchre",
            )
    # Playful clock tower turret atop West connecting wing
    mb.add_box((-126.5, -3.0, total_ph + 1.8), (5.4, 5.4, 3.6), "MAT_IvoryTile", bevel=0.04)
    mb.add_cylinder((-126.5, -3.0, total_ph + 4.5), 3.4, 0.2, 1.9, "MAT_TerracottaRoof", segments=4, rot_euler=(0.0, 0.0, math.pi * 0.25), smooth=False)

    # Central Primary Courtyard Oasis & Banyan Shade Trees
    mb.add_banyan_tree((ox - 10.0, -3.0, 0.05), scale=0.88, seed=61, with_planter=True)
    mb.add_banyan_tree((ox + 10.0, -3.0, 0.05), scale=0.88, seed=62, with_planter=True)
    mb.add_box((ox, -3.0, 0.16), (9.5, 6.5, 0.26), "MAT_PrimaryOchre", bevel=0.04)

    # 3. Covered All-Weather Sports Pavilion (`小学部风雨操场` at X = -96, Y = 43)
    px, py = -96.0, 43.0
    pw, pd = 44.0, 22.0
    # Resilient green/terracotta activity court floor
    mb.add_box((px, py, 0.14), (pw + 2.0, pd + 2.0, 0.24), "MAT_GranitePlaza", bevel=0.03)
    mb.add_uv_quad(
        (px - pw * 0.48, py - pd * 0.46, 0.27),
        (px + pw * 0.48, py - pd * 0.46, 0.27),
        (px + pw * 0.48, py + pd * 0.46, 0.27),
        (px - pw * 0.48, py + pd * 0.46, 0.27),
        "MAT_BasketballCourt",
    )

    # Perimeter structural columns + Barrel-Vaulted White Arched Steel Canopy Roof
    col_h = 6.8
    n_frames = 7
    for fi in range(n_frames):
        fx = px - pw * 0.5 + fi * (pw / (n_frames - 1))
        for side_y in (-pd * 0.5, pd * 0.5):
            mb.add_box((fx, py + side_y, 0.24 + col_h * 0.5), (0.55, 0.55, col_h), "MAT_RedTile", bevel=0.02)
            mb.add_box((fx, py + side_y, 0.24 + col_h + 0.2), (0.72, 0.72, 0.4), "MAT_IvoryTile")

    # Segmented arched vault roof panels + steel arch ribs
    arch_segs = 10
    arch_rise = 3.1
    for s in range(arch_segs):
        t0 = -0.5 + s / arch_segs
        t1 = -0.5 + (s + 1) / arch_segs
        y0 = py + t0 * (pd + 2.4)
        y1 = py + t1 * (pd + 2.4)
        z0 = 0.24 + col_h + 0.35 + math.cos(t0 * math.pi) * arch_rise
        z1 = 0.24 + col_h + 0.35 + math.cos(t1 * math.pi) * arch_rise
        ym = (y0 + y1) * 0.5
        zm = (z0 + z1) * 0.5
        seg_d = math.hypot(y1 - y0, z1 - z0)
        # Approximate vaulted roof panel with overlapping beveled white plates
        mb.add_box((px, ym, zm), (pw + 2.8, seg_d * 1.04, 0.16), "MAT_WhitePaint", bevel=0.02)

    return mb.finalize(
        extras={
            "landmark_id": "primary_school",
            "title_cn": "小学部独立院落与风雨操场",
            "zone_cn": "西翼启智教学区",
            "interactive": True,
        }
    )


def build_stadium_complex(mat_lib: MaterialLibrary) -> bpy.types.Object:
    """
    Build `BLDG_Stadium`: East-Wing 400m 8-Lane Athletics Stadium (`120m x 196m`),
    West Tiered Grandstand & Rostrum, White Tensile-Membrane Canopy, Football Goals,
    and 4 High-Mast Night Floodlight Towers.
    """
    mb = MeshBuilder("BLDG_Stadium", mat_lib)
    sx, sy = 156.0, 14.0
    fw, fl = 120.0, 196.0  # Matches stadium_track_albedo.png 1:1 metric UV

    # Granite stadium curb apron + 1:1 UV-mapped 400m track & striped soccer pitch
    mb.add_box((sx, sy, 0.05), (fw + 2.4, fl + 2.4, 0.12), "MAT_GranitePlaza")
    hw, hl = fw * 0.5, fl * 0.5
    mb.add_uv_quad(
        (sx - hw, sy - hl, 0.125),
        (sx + hw, sy - hl, 0.125),
        (sx + hw, sy + hl, 0.125),
        (sx - hw, sy + hl, 0.125),
        "MAT_StadiumTrack",
        uv_rect=(0.0, 0.0, 1.0, 1.0),
    )

    # North & South 3D Tubular White Football Goals (`7.32m x 2.44m x 1.8m`) at Y = sy +/- 52.5m
    goal_w, goal_h, goal_d = 7.32, 2.44, 1.85
    for end_sign in (-1.0, 1.0):
        gy = sy + end_sign * 52.5
        back_y = gy + end_sign * goal_d
        for post_x in (sx - goal_w * 0.5, sx + goal_w * 0.5):
            mb.add_cylinder((post_x, gy, 0.13 + goal_h * 0.5), 0.06, 0.06, goal_h, "MAT_WhitePaint", segments=10)
            mb.add_cylinder((post_x, back_y, 0.13 + goal_h * 0.45), 0.045, 0.045, goal_h * 0.9, "MAT_WhitePaint", segments=8)
            mb.add_box((post_x, (gy + back_y) * 0.5, 0.13 + goal_h * 0.92), (0.06, goal_d, 0.06), "MAT_WhitePaint")
        # Crossbar & rear bottom bar
        mb.add_box((sx, gy, 0.13 + goal_h), (goal_w + 0.12, 0.11, 0.11), "MAT_WhitePaint")
        mb.add_box((sx, back_y, 0.18), (goal_w, 0.07, 0.07), "MAT_WhitePaint")
        # Translucent rear & top goal nets
        mb.add_uv_quad(
            (sx - goal_w * 0.5, back_y, 0.16),
            (sx + goal_w * 0.5, back_y, 0.16),
            (sx + goal_w * 0.5, back_y, 0.13 + goal_h * 0.9),
            (sx - goal_w * 0.5, back_y, 0.13 + goal_h * 0.9),
            "MAT_GoalNet",
        )

    # West Grandstand, Rostrum (`主席台`) & Under-Stand Equipment Rooms (`X in [94.8, 105.0], Y in [-28, +56]`)
    gs_x_rear = 94.8
    gs_y0, gs_y1 = -28.0, 56.0
    gs_len = gs_y1 - gs_y0  # 84.0m
    gs_cy = (gs_y0 + gs_y1) * 0.5  # 14.0m

    # Ground-level support podium & west-facing colonnade facade along X = 94.8
    mb.add_box((99.6, gs_cy, 0.65), (9.8, gs_len + 1.2, 1.30), "MAT_RedTile")
    mb.add_box((gs_x_rear + 0.65, gs_cy, 3.15), (1.3, gs_len + 0.8, 3.80), "MAT_RedTile")
    mb.add_box((gs_x_rear + 0.65, gs_cy, 5.18), (1.6, gs_len + 1.2, 0.28), "MAT_IvoryTile")

    # Rear facade windows facing East Campus Avenue (-X)
    for wy in range(-22, 54, 6):
        mb.add_window_bay((gs_x_rear - 0.02, float(wy), 2.85), width=2.6, height=1.65, facing="-X", atlas_idx=(wy // 6) % 16)

    # 8 Tiered Concrete Risers + Alternating Red/Blue Spectator Seat Benches (facing +X onto track)
    n_tiers = 8
    for ti in range(n_tiers):
        # Tier 0 is highest/rearmost (near X = 96.4), Tier 7 is lowest/frontmost (near X = 104.1)
        tx = 96.4 + ti * 1.10
        tz_top = 4.85 - ti * 0.46
        tier_h = tz_top - 1.20
        mb.add_box((tx, gs_cy, 1.20 + tier_h * 0.5), (1.16, gs_len, tier_h), "MAT_ConcreteGray")
        # Molded stadium seat strips (interrupted at central VIP Rostrum Y in [7, 21] and stair aisles)
        seat_mat = "MAT_SportSeatRed" if (ti % 2 == 0) else "MAT_SportSeatBlue"
        for seg_y0, seg_y1 in ((-26.5, 5.5), (22.5, 54.5)):
            seg_l = seg_y1 - seg_y0
            mb.add_box((tx + 0.12, (seg_y0 + seg_y1) * 0.5, tz_top + 0.18), (0.46, seg_l, 0.32), seat_mat)

    # Front safety railing along grandstand lower walkway
    mb.add_balustrade_run((104.6, gs_y0, 1.30), (104.6, gs_y1, 1.30), height=1.05, post_spacing=2.2, lower_skirt_mat="MAT_IvoryTile")

    # Central VIP Ceremonial Rostrum (`主席台`, Y in [6.5, 21.5])
    mb.add_box((99.2, sy, 3.65), (6.4, 14.8, 0.48), "MAT_GranitePlaza", bevel=0.04)
    mb.add_box((96.1, sy, 5.85), (0.45, 14.2, 4.10), "MAT_RedTile", bevel=0.03)
    mb.add_box((96.36, sy, 6.25), (0.14, 9.6, 2.20), "MAT_IvoryTile")
    # VIP speaker podium desk on rostrum
    mb.add_box((100.8, sy, 4.42), (1.1, 4.6, 1.08), "MAT_WoodWarm", bevel=0.03)

    # Signature White Steel-Mast & Tensile-Membrane Grandstand Canopy (`白色张拉膜遮阳棚`)
    n_canopy_bays = 6
    mast_step = gs_len / n_canopy_bays  # 14.0m
    for mi in range(n_canopy_bays + 1):
        my = gs_y0 + mi * mast_step
        # Rear inclined steel mast column + cantilevered upper steel boom + rear tie-back rod
        mb.add_cylinder((94.4, my, 6.6), 0.32, 0.22, 13.2, "MAT_WhitePaint", segments=12)
        mb.add_cylinder(
            (100.5, my, 10.1),
            0.18,
            0.12,
            13.4,
            "MAT_WhitePaint",
            segments=10,
            rot_euler=(0.0, 1.28, 0.0),
        )
        # Rear diagonal tension cable anchored to concrete pier at X = 91.8
        mb.add_box((91.8, my, 0.45), (1.1, 1.1, 0.90), "MAT_GranitePlaza", bevel=0.03)
        mb.add_cylinder(
            (93.1, my, 6.8),
            0.055,
            0.055,
            12.8,
            "MAT_StainlessSteel",
            segments=8,
            rot_euler=(0.0, -0.21, 0.0),
        )

    mb.add_tensile_canopy(
        x_rear=94.3,
        x_front=107.0,
        y_start=gs_y0 - 1.2,
        y_end=gs_y1 + 1.2,
        n_bays=n_canopy_bays,
        z_rear_valley=7.9,
        z_front_peak=11.7,
        bay_sag=1.25,
        mat_name="MAT_TensileMembrane",
    )

    # 4 Tall Stadium Corner High-Mast Floodlight Towers (`24m 高杆照明灯塔`)
    flood_corners = [
        (101.0, -73.0, 0.65),
        (211.0, -73.0, 2.45),
        (101.0, 101.0, -0.65),
        (211.0, 101.0, -2.45),
    ]
    for fx, fy, yaw in flood_corners:
        mb.add_box((fx, fy, 0.45), (1.8, 1.8, 0.90), "MAT_DarkGranite", bevel=0.04)
        mb.add_cylinder((fx, fy, 12.4), 0.44, 0.20, 23.2, "MAT_StainlessSteel", segments=12)
        # Floodlight head frame (`3 rows x 4 projectors`)
        head_z = 24.1
        mb.add_box((fx, fy, head_z), (0.55, 3.6, 2.2), "MAT_AluminumDark", rot_z=yaw)
        ca, sa = math.cos(yaw), math.sin(yaw)
        for rz_off in (-0.68, 0.0, 0.68):
            for cy_off in (-1.26, -0.42, 0.42, 1.26):
                lx = fx + ca * 0.30 - sa * cy_off
                ly = fy + sa * 0.30 + ca * cy_off
                mb.add_box((lx, ly, head_z + rz_off), (0.14, 0.58, 0.44), "MAT_LampGlow", rot_z=yaw)

    # Royal Palms lining the West Stadium Promenade (X = 92.2)
    for idx, py in enumerate(range(-72, 108, 18)):
        if -32 <= py <= 60:
            continue
        mb.add_royal_palm((95.0, float(py), 0.05), height=11.4, seed=400 + idx, with_planter=True)

    return mb.finalize(
        extras={
            "landmark_id": "stadium",
            "title_cn": "400米标准塑胶运动场与张拉膜主席台",
            "zone_cn": "东翼体育运动中心",
            "interactive": True,
        }
    )


def build_swimming_and_basketball_zone(mat_lib: MaterialLibrary) -> bpy.types.Object:
    """
    Build `BLDG_SwimmingPool`: Outdoor 50m 8-Lane Standard Swimming Pool (recessed tiled basin,
    water surface, lane ropes, starting blocks, shower pavilion) + 4 Lit Basketball Courts Matrix.
    """
    mb = MeshBuilder("BLDG_SwimmingPool", mat_lib)

    # 1. Outdoor 50m 8-Lane Standard Swimming Pool Complex (`X in [-91, -57], Y in [60, 114]`)
    px, py = -74.0, 89.5
    pool_w, pool_l = 21.0, 46.0  # 8 FINA lanes
    deck_t = 0.68  # Raised pool deck elevation so basin drops cleanly to -0.85m without intersecting grass
    floor_z = -0.75
    water_z = 0.46

    # Pool deck surround (4 wide tiled deck aprons forming a true sunken rectangular opening!)
    rim_w = 5.2
    mb.add_box((px, py - pool_l * 0.5 - rim_w * 0.5, deck_t * 0.5), (pool_w + rim_w * 2, rim_w, deck_t), "MAT_WarmStone")
    mb.add_box((px, py + pool_l * 0.5 + rim_w * 0.5, deck_t * 0.5), (pool_w + rim_w * 2, rim_w, deck_t), "MAT_WarmStone")
    mb.add_box((px - pool_w * 0.5 - rim_w * 0.5, py, deck_t * 0.5), (rim_w, pool_l, deck_t), "MAT_WarmStone")
    mb.add_box((px + pool_w * 0.5 + rim_w * 0.5, py, deck_t * 0.5), (rim_w, pool_l, deck_t), "MAT_WarmStone")

    # Sunken tiled pool floor & 4 inner tiled basin walls
    hw, hl = pool_w * 0.5, pool_l * 0.5
    mb.add_uv_quad(
        (px - hw, py - hl, floor_z),
        (px + hw, py - hl, floor_z),
        (px + hw, py + hl, floor_z),
        (px - hw, py + hl, floor_z),
        "MAT_PoolTile",
    )
    wall_h = deck_t - floor_z
    wall_cz = (deck_t + floor_z) * 0.5
    mb.add_box((px, py - hl - 0.12, wall_cz), (pool_w, 0.24, wall_h), "MAT_PoolTile", uv_scale=0.18)
    mb.add_box((px, py + hl + 0.12, wall_cz), (pool_w, 0.24, wall_h), "MAT_PoolTile", uv_scale=0.18)
    mb.add_box((px - hw - 0.12, py, wall_cz), (0.24, pool_l, wall_h), "MAT_PoolTile", uv_scale=0.18)
    mb.add_box((px + hw + 0.12, py, wall_cz), (0.24, pool_l, wall_h), "MAT_PoolTile", uv_scale=0.18)

    # Translucent normal-mapped pool water surface
    mb.add_uv_quad(
        (px - hw + 0.04, py - hl + 0.04, water_z),
        (px + hw - 0.04, py - hl + 0.04, water_z),
        (px + hw - 0.04, py + hl - 0.04, water_z),
        (px - hw + 0.04, py + hl - 0.04, water_z),
        "MAT_PoolWater",
        uv_rect=(0.0, 0.0, 4.0, 8.0),
    )

    # 7 Floating Lane Divider Ropes + 8 Competitive Starting Blocks (`出发台`)
    lane_w = pool_w / 8.0
    for li in range(8):
        lx_center = px - hw + (li + 0.5) * lane_w
        # Angled competitive starting block at South end
        sb_y = py - hl - 0.45
        mb.add_box((lx_center, sb_y, deck_t + 0.22), (0.52, 0.52, 0.44), "MAT_StainlessSteel")
        mb.add_box((lx_center, sb_y + 0.06, deck_t + 0.47), (0.58, 0.62, 0.08), "MAT_SportSeatBlue", bevel=0.015)

        if li > 0:
            rope_x = px - hw + li * lane_w
            # Red end-zone 5m markers + blue/white mid-pool lane float line
            mb.add_box((rope_x, py - hl + 2.5, water_z + 0.02), (0.09, 5.0, 0.09), "MAT_SportSeatRed")
            mb.add_box((rope_x, py + hl - 2.5, water_z + 0.02), (0.09, 5.0, 0.09), "MAT_SportSeatRed")
            mb.add_box((rope_x, py, water_z + 0.02), (0.08, pool_l - 10.0, 0.08), "MAT_SportSeatBlue")

    # South Aquatic Changing & Shower Pavilion (`综合体育馆 · 游泳馆` plaque)
    pav_y = 59.8
    mb.add_box((px, pav_y, 2.05), (28.0, 4.4, 4.10), "MAT_RedTile")
    mb.add_box((px, pav_y, 4.25), (29.2, 5.2, 0.34), "MAT_IvoryTile", bevel=0.03)
    mb.add_framed_sign(
        center=(-57.8, 72.0, 2.8),
        width=5.2,
        height=0.90,
        depth=0.16,
        sign_mat="MAT_SignPlaques",
        frame_mat="MAT_GoldBrass",
        facing="+X",
        uv_rect=PLAQUE_UV_CELLS["gym_pool"],
    )
    # Poolside white tensile sun-shade umbrellas on East sun deck
    for uy in (76.0, 89.5, 103.0):
        ux = px + hw + 2.7
        mb.add_cylinder((ux, uy, deck_t + 1.45), 0.08, 0.07, 2.9, "MAT_StainlessSteel", segments=10)
        mb.add_cylinder((ux, uy, deck_t + 3.15), 2.1, 0.12, 0.75, "MAT_TensileMembrane", segments=8)

    # 2. Lit Outdoor Basketball Courts Matrix (`2 x 2 = 4 片标准灯光篮球场`, X in [-142, -98], Y in [60, 114])
    mb.add_box((-120.0, 87.0, 0.05), (45.0, 55.0, 0.12), "MAT_GranitePlaza")
    court_centers = [
        (-131.0, 73.5),
        (-109.0, 73.5),
        (-131.0, 100.5),
        (-109.0, 100.5),
    ]
    cw, cl = 17.6, 24.8
    for cx, cy in court_centers:
        mb.add_uv_quad(
            (cx - cw * 0.5, cy - cl * 0.5, 0.125),
            (cx + cw * 0.5, cy - cl * 0.5, 0.125),
            (cx + cw * 0.5, cy + cl * 0.5, 0.125),
            (cx - cw * 0.5, cy + cl * 0.5, 0.125),
            "MAT_BasketballCourt",
        )
        # North & South Basketball Hoop Stanchions, Tempered-Glass Backboards & Orange Rims
        for end_s in (-1.0, 1.0):
            hy_post = cy + end_s * (cl * 0.5 - 0.55)
            hy_board = cy + end_s * (cl * 0.5 - 1.55)
            mb.add_box((cx, hy_post, 1.65), (0.24, 0.24, 3.10), "MAT_SportSeatBlue")
            mb.add_box((cx, (hy_post + hy_board) * 0.5, 3.12), (0.18, 1.15, 0.18), "MAT_SportSeatBlue")
            # Backboard (1.8m x 1.05m) + white target frame + orange rim
            mb.add_box((cx, hy_board, 3.18), (1.80, 0.06, 1.05), "MAT_ClearGlass")
            mb.add_box((cx, hy_board, 3.18), (1.84, 0.08, 0.06), "MAT_WhitePaint")
            mb.add_cylinder((cx, hy_board - end_s * 0.28, 2.95), 0.24, 0.24, 0.05, "MAT_SportSeatRed", segments=12, cap_ends=False)

    # 6 Court Floodlight Poles around Basketball Matrix
    for lx in (-141.5, -120.0, -98.5):
        for ly, rot in ((60.2, math.pi * 0.5), (113.8, -math.pi * 0.5)):
            mb.add_campus_streetlight((lx, ly, 0.10), height=7.2, double_arm=True, rot_z=rot)

    return mb.finalize(
        extras={
            "landmark_id": "swimming_pool",
            "title_cn": "室外标准游泳池与灯光篮球场矩阵",
            "zone_cn": "西北体育拓展区",
            "interactive": True,
        }
    )


def build_canteen_and_bakery_complex(mat_lib: MaterialLibrary) -> bpy.types.Object:
    """
    Build `BLDG_CanteenBakery`: North Dining Complex featuring dedicated `高一食堂` / `高二食堂` / `高三食堂`
    entrance halls AND the nostalgic Old-Campus `实校面包房` (`Chaoyang Experimental School Bakery`) pavilion.
    """
    mb = MeshBuilder("BLDG_CanteenBakery", mat_lib)

    cx, cy = 2.0, 144.0
    w_len, w_dep = 74.0, 20.0
    num_floors = 3
    floor_h = 4.5
    total_h = num_floors * floor_h  # 13.5m
    podium_h = 0.55

    # Broad granite student dining promenade (`Y in [125.5, 134.5]`)
    mb.add_box((8.0, 130.5, 0.04), (98.0, 10.5, 0.09), "MAT_GranitePlaza", uv_scale=0.25)

    # Main 3-Story Dining Complex Podium & Core Massing
    mb.add_box((cx, cy, podium_h * 0.5), (w_len + 1.6, w_dep + 3.2, podium_h), "MAT_GranitePlaza", bevel=0.04)
    z0 = podium_h
    mb.add_box((cx, cy, z0 + total_h * 0.5), (w_len, w_dep, total_h), "MAT_RedTile", uv_scale=0.26)

    # Horizontal ivory floor bands, ground-floor covered verandah arcade & large bright dining windows
    n_bays = 15
    bw = (w_len - 4.0) / n_bays
    x0_bay = cx - (w_len - 4.0) * 0.5
    arcade_y = cy - w_dep * 0.5 - 1.8

    mb.add_box((cx, cy - w_dep * 0.5 - 0.9, z0 + floor_h + 0.16), (w_len + 0.8, 2.2, 0.32), "MAT_IvoryTile", bevel=0.03)
    for bi in range(n_bays + 1):
        px = x0_bay + bi * bw
        mb.add_box((px, arcade_y, z0 + floor_h * 0.5), (0.48, 0.48, floor_h), "MAT_IvoryTile")
        mb.add_box((px, cy - w_dep * 0.5, z0 + total_h * 0.5), (0.44, 0.28, total_h), "MAT_RedTile")

    for fl in range(num_floors):
        fz = z0 + fl * floor_h
        mb.add_box((cx, cy, fz + 0.16), (w_len + 0.5, w_dep + 0.5, 0.32), "MAT_IvoryTile")
        for bi in range(n_bays):
            bx = x0_bay + (bi + 0.5) * bw
            # Skip ground-floor center bays occupied by the 3 entrance porticos
            if fl == 0 and bi in (2, 7, 12):
                mb.add_box((bx, cy - w_dep * 0.5 - 0.05, fz + 1.45), (bw * 0.72, 0.18, 2.8), "MAT_ClearGlass")
                continue
            mb.add_window_bay(
                (bx, cy - w_dep * 0.5 - 0.04, fz + floor_h * 0.54),
                width=bw * 0.70,
                height=floor_h * 0.56,
                facing="-Y",
                atlas_idx=(fl * 4 + bi) % 16,
            )
            mb.add_window_bay(
                (bx, cy + w_dep * 0.5 + 0.04, fz + floor_h * 0.54),
                width=bw * 0.66,
                height=floor_h * 0.52,
                facing="+Y",
                atlas_idx=(fl * 3 + bi + 5) % 16,
            )

    # Roof cornice, red parapet & stainless central-AC rooftop units
    rz = z0 + total_h
    mb.add_box((cx, cy, rz + 0.22), (w_len + 1.2, w_dep + 1.2, 0.44), "MAT_IvoryTile", bevel=0.04)
    mb.add_box((cx, cy - w_dep * 0.5, rz + 0.88), (w_len + 0.6, 0.32, 0.90), "MAT_RedTile")
    for ac_x in (-22.0, 2.0, 26.0):
        mb.add_box((ac_x, cy + 2.5, rz + 1.35), (4.2, 2.8, 1.8), "MAT_StainlessSteel")

    # Three Dedicated Grade Dining Hall Entrance Porticos (`高一食堂` / `高二食堂` / `高三食堂`)
    porticos = [
        (x0_bay + 2.5 * bw, "canteen_g1"),
        (x0_bay + 7.5 * bw, "canteen_g2"),
        (x0_bay + 12.5 * bw, "canteen_g3"),
    ]
    for px_port, plaque_key in porticos:
        py_port = arcade_y - 0.85
        mb.add_box((px_port, py_port + 0.4, z0 + floor_h + 0.55), (6.6, 2.4, 0.85), "MAT_RedTile", bevel=0.03)
        mb.add_box((px_port - 2.7, py_port, z0 + floor_h * 0.5), (0.62, 0.62, floor_h + 0.2), "MAT_RedTile")
        mb.add_box((px_port + 2.7, py_port, z0 + floor_h * 0.5), (0.62, 0.62, floor_h + 0.2), "MAT_RedTile")
        mb.add_framed_sign(
            center=(px_port, py_port - 0.88, z0 + floor_h + 0.55),
            width=4.8,
            height=0.92,
            depth=0.16,
            sign_mat="MAT_SignPlaques",
            frame_mat="MAT_GoldBrass",
            facing="-Y",
            uv_rect=PLAQUE_UV_CELLS[plaque_key],
        )

    # Nostalgic Old-Campus `实校面包房` (`Chaoyang Experimental School Bakery`) Boutique Corner Pavilion!
    # Positioned prominently on the Southeast corner of the Dining Complex (X = 46.5, Y = 136.5)
    bk_x, bk_y = 46.8, 136.8
    bk_w, bk_d, bk_h = 12.4, 9.2, 4.9
    mb.add_box((bk_x, bk_y, 0.22), (bk_w + 1.2, bk_d + 1.6, 0.44), "MAT_GranitePlaza", bevel=0.03)
    mb.add_box((bk_x, bk_y, 0.44 + bk_h * 0.5), (bk_w, bk_d, bk_h), "MAT_WoodWarm", bevel=0.04)
    mb.add_box((bk_x, bk_y, 0.44 + bk_h + 0.24), (bk_w + 1.1, bk_d + 1.1, 0.48), "MAT_IvoryTile", bevel=0.04)
    mb.add_box((bk_x, bk_y, 0.44 + bk_h + 0.62), (bk_w + 0.5, bk_d + 0.5, 0.28), "MAT_GoldBrass", bevel=0.02)

    # Full-height `实校面包房` Illuminated Signboard & Warm Pastry Showcase Window facing South (-Y)
    mb.add_framed_sign(
        center=(bk_x - 0.8, bk_y - bk_d * 0.5 - 0.12, 2.88),
        width=8.6,
        height=4.15,
        depth=0.20,
        sign_mat="MAT_SignBakery",
        frame_mat="MAT_GoldBrass",
        facing="-Y",
    )
    # Secondary `实校面包房` Fascia Signboard facing East (+X) toward High School / Stadium avenue
    mb.add_framed_sign(
        center=(bk_x + bk_w * 0.5 + 0.12, bk_y, 4.15),
        width=6.8,
        height=1.65,
        depth=0.18,
        sign_mat="MAT_SignBakery",
        frame_mat="MAT_GoldBrass",
        facing="+X",
        uv_rect=(0.0, 0.54, 1.0, 1.0),
    )
    # Bakery double glass entrance door & warm brass canopy awning
    door_x = bk_x + 4.4
    door_y = bk_y - bk_d * 0.5 - 0.06
    mb.add_box((door_x, door_y, 1.78), (2.1, 0.14, 2.65), "MAT_ClearGlass")
    mb.add_box((bk_x, door_y - 0.85, 3.38), (bk_w + 0.6, 1.75, 0.16), "MAT_TerracottaRoof", bevel=0.03)
    mb.add_box((bk_x, door_y - 0.85, 3.26), (bk_w - 0.8, 0.35, 0.06), "MAT_LampGlow")

    # Outdoor student bakery patio tables & shade banyan trees
    mb.add_banyan_tree((-38.0, 130.0, 0.06), scale=0.92, seed=71, with_planter=True)
    mb.add_banyan_tree((56.0, 131.5, 0.06), scale=0.92, seed=72, with_planter=True)
    for tx_patio in (42.5, 46.8, 51.0):
        ty_patio = 128.6
        mb.add_cylinder((tx_patio, ty_patio, 0.45), 0.08, 0.08, 0.78, "MAT_StainlessSteel", segments=8)
        mb.add_cylinder((tx_patio, ty_patio, 0.86), 0.68, 0.68, 0.07, "MAT_IvoryTile", segments=12)

    return mb.finalize(
        extras={
            "landmark_id": "canteen_bakery",
            "title_cn": "综合餐饮中心与老校区实校面包房",
            "zone_cn": "北侧生活餐饮区",
            "interactive": True,
        }
    )


def _add_dormitory_block(
    mb: MeshBuilder,
    origin: Tuple[float, float, float],
    length_x: float,
    depth_y: float = 11.4,
    num_floors: int = 7,
    floor_h: float = 3.35,
    seed: int = 700,
) -> None:
    """
    Build a 7-story air-conditioned student boarding apartment wing featuring
    individual recessed room balconies (`独立凹阳台`), tiled balcony divider fins,
    stainless clothes-drying rails, and stacked external AC louver units.
    """
    ox, oy, oz = origin
    total_h = num_floors * floor_h
    podium_h = 0.45
    z0 = oz + podium_h

    mb.add_box((ox, oy, oz + podium_h * 0.5), (length_x + 1.0, depth_y + 2.6, podium_h), "MAT_GranitePlaza")
    mb.add_box((ox, oy, z0 + total_h * 0.5), (length_x, depth_y, total_h), "MAT_IvoryTile", uv_scale=0.26)

    # End red-tile architectural tower frames
    stair_w = 3.8
    for sx in (ox - length_x * 0.5 + stair_w * 0.5, ox + length_x * 0.5 - stair_w * 0.5):
        mb.add_box((sx, oy, z0 + (total_h + 1.8) * 0.5), (stair_w + 0.2, depth_y + 2.2, total_h + 1.8), "MAT_RedTile")
        mb.add_box((sx, oy, z0 + total_h + 1.96), (stair_w + 0.6, depth_y + 2.6, 0.32), "MAT_IvoryTile")

    bay_w = 3.8
    n_bays = max(4, int(round((length_x - 2 * stair_w) / bay_w)))
    usable_w = n_bays * bay_w
    x_left = ox - usable_w * 0.5
    balc_d = 1.45
    balc_y = oy - depth_y * 0.5 - balc_d * 0.5
    balc_front_y = oy - depth_y * 0.5 - balc_d

    # Vertical red-tile balcony partition fins separating every student room
    for bi in range(n_bays + 1):
        px = x_left + bi * bay_w
        mb.add_box((px, balc_y, z0 + total_h * 0.5), (0.24, balc_d, total_h), "MAT_RedTile")
        mb.add_box((px, oy + depth_y * 0.5, z0 + total_h * 0.5), (0.32, 0.24, total_h), "MAT_RedTile")

    for fl in range(num_floors):
        fz = z0 + fl * floor_h
        # Continuous balcony floor slab on South (-Y) & window band on North (+Y)
        mb.add_box((ox, balc_y, fz + 0.12), (usable_w + 0.2, balc_d + 0.1, 0.24), "MAT_IvoryTile")
        for bi in range(n_bays):
            bx = x_left + (bi + 0.5) * bay_w
            atlas_idx = (fl * 5 + bi * 3 + seed) % 16
            # Individual balcony railing + overhead clothes-hanging bar on upper floors
            if fl > 0:
                mb.add_box((bx, balc_front_y + 0.08, fz + 0.44), (bay_w - 0.26, 0.12, 0.40), "MAT_RedTile" if fl % 2 == 1 else "MAT_IvoryTile")
                mb.add_box((bx, balc_front_y + 0.08, fz + 1.05), (bay_w - 0.24, 0.06, 0.05), "MAT_StainlessSteel")
                mb.add_box((bx, balc_front_y + 0.36, fz + floor_h - 0.32), (bay_w - 0.40, 0.04, 0.04), "MAT_StainlessSteel")

            # Room sliding glass balcony door (-Y) & rear dormitory window (+Y) with AC louver
            mb.add_window_bay(
                (bx - 0.25, oy - depth_y * 0.5 - 0.03, fz + floor_h * 0.50),
                width=bay_w * 0.58,
                height=floor_h * 0.66,
                facing="-Y",
                atlas_idx=atlas_idx,
            )
            mb.add_window_bay(
                (bx - 0.22, oy + depth_y * 0.5 + 0.03, fz + floor_h * 0.55),
                width=bay_w * 0.52,
                height=floor_h * 0.48,
                facing="+Y",
                atlas_idx=(atlas_idx + 3) % 16,
                with_ac_louver=True,
            )

    # Rooftop cornice & solar/hot-water parapet screen
    rz = z0 + total_h
    mb.add_box((ox, oy - balc_d * 0.4, rz + 0.20), (length_x + 0.9, depth_y + balc_d + 0.8, 0.40), "MAT_RedTile", bevel=0.03)
    mb.add_box((ox, balc_front_y + 0.15, rz + 0.78), (usable_w + 0.4, 0.24, 0.76), "MAT_IvoryTile")


def build_student_dormitory_clusters(mat_lib: MaterialLibrary) -> bpy.types.Object:
    """
    Build `BLDG_Dormitory`: East & West 7-Story Boarding Student Apartment Courtyards
    (`东区高中学生公寓 A/B 栋` & `西区寄宿公寓 C/D 栋`) with landscaped courtyards.
    """
    mb = MeshBuilder("BLDG_Dormitory", mat_lib)

    # 1. East High-School Student Dormitory Courtyard (`X in [72, 198], Y in [134, 178]`)
    mb.add_box((136.0, 155.0, 0.03), (124.0, 44.0, 0.08), "MAT_GranitePlaza", uv_scale=0.25)
    _add_dormitory_block(mb, origin=(138.0, 143.0, 0.0), length_x=88.0, num_floors=7, seed=701)
    _add_dormitory_block(mb, origin=(138.0, 170.0, 0.0), length_x=88.0, num_floors=7, seed=702)

    # East Dormitory Courtyard Portal Arch (`高中部学生公寓` plaque at X = 88, Y = 131)
    gx, gy = 84.0, 130.5
    mb.add_box((gx - 3.6, gy, 2.2), (1.2, 1.2, 4.4), "MAT_RedTile", bevel=0.03)
    mb.add_box((gx + 3.6, gy, 2.2), (1.2, 1.2, 4.4), "MAT_RedTile", bevel=0.03)
    mb.add_box((gx, gy, 4.65), (9.2, 1.5, 0.85), "MAT_IvoryTile", bevel=0.03)
    mb.add_framed_sign(
        center=(gx, gy - 0.82, 4.65),
        width=5.4,
        height=0.90,
        depth=0.14,
        sign_mat="MAT_SignPlaques",
        frame_mat="MAT_GoldBrass",
        facing="-Y",
        uv_rect=PLAQUE_UV_CELLS["dormitory"],
    )

    # Courtyard shade trees between Dorm A and Dorm B
    for idx, tx in enumerate((108.0, 138.0, 168.0)):
        mb.add_banyan_tree((tx, 156.5, 0.06), scale=0.88, seed=80 + idx, with_planter=True)

    # 2. West Student & Faculty Dormitory Courtyard (`X in [-142, -54], Y in [134, 178]`)
    mb.add_box((-98.0, 155.0, 0.03), (88.0, 44.0, 0.08), "MAT_GranitePlaza", uv_scale=0.25)
    _add_dormitory_block(mb, origin=(-98.0, 143.0, 0.0), length_x=68.0, num_floors=7, seed=703)
    _add_dormitory_block(mb, origin=(-98.0, 170.0, 0.0), length_x=68.0, num_floors=7, seed=704)
    mb.add_banyan_tree((-112.0, 156.5, 0.06), scale=0.85, seed=91, with_planter=True)
    mb.add_banyan_tree((-84.0, 156.5, 0.06), scale=0.85, seed=92, with_planter=True)

    return mb.finalize(
        extras={
            "landmark_id": "dormitory",
            "title_cn": "高中部寄宿学生公寓群",
            "zone_cn": "北侧寄宿生活区",
            "interactive": True,
        }
    )


def build_full_campus(output_glb: Path) -> Dict[str, object]:
    """Assemble all Old Campus landmarks (Phase 1 + Phase 2) and export standalone `.glb`."""
    reset_clean_scene()
    mat_lib = MaterialLibrary()

    build_ground_and_perimeter(mat_lib)
    build_main_gate(mat_lib)
    build_honor_gallery_and_plaza(mat_lib)
    build_admin_library_complex(mat_lib)
    _, classroom_slot = build_high_school_complex(mat_lib)
    build_primary_school_courtyard(mat_lib)
    build_stadium_complex(mat_lib)
    build_swimming_and_basketball_zone(mat_lib)
    build_canteen_and_bakery_complex(mat_lib)
    build_student_dormitory_clusters(mat_lib)

    CLASSROOM_SLOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    CLASSROOM_SLOT_PATH.write_text(json.dumps(classroom_slot, indent=2), encoding="utf-8")

    output_glb.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(output_glb),
        export_format="GLB",
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_extras=True,
        export_yup=True,
    )
    return classroom_slot


# Backward-compatible alias used by build_all.py
build_phase1_campus = build_full_campus


if __name__ == "__main__":
    out_file = PUBLIC_MODELS_DIR / "chaoshi_campus.glb"
    slot = build_full_campus(out_file)
    print(f"[build_campus] Exported {out_file} ({out_file.stat().st_size // 1024} KB)")
    print(f"[build_campus] 3F Showcase Classroom Slot: {slot}")

