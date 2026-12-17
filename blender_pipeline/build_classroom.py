"""
Ultra-Detailed Grade-12 Chaoshi Standard Multimedia Classroom Builder
(`public/models/chaoshi_classroom.glb` -> node `ROOM_ChaoshiClassroom`).

World coordinates are loaded from `blender_pipeline/.cache/classroom_slot.json` so the
entire 48-seat classroom drops seamlessly into the 3rd-floor Southeast hollow cavity
of `BLDG_HighSchool` (`笃行一楼`), visible through the exterior windows and ready for
smooth camera fly-in from the campus courtyard.
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
from typing import Dict, Tuple

import bpy

PIPELINE_DIR = Path(__file__).resolve().parent
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from arch_primitives import (  # noqa: E402
    MaterialLibrary,
    MeshBuilder,
    reset_clean_scene,
)

PROJECT_ROOT = PIPELINE_DIR.parent
PUBLIC_MODELS_DIR = PROJECT_ROOT / "public" / "models"
CLASSROOM_SLOT_PATH = PIPELINE_DIR / ".cache" / "classroom_slot.json"

# 8 book cover UV cells in classroom_books_atlas.png (4 cols x 2 rows, V=1 at top)
BOOK_UV_CELLS = [
    (c * 0.25 + 0.01, r * 0.5 + 0.01, (c + 1) * 0.25 - 0.01, (r + 1) * 0.5 - 0.01)
    for r in (1, 0)
    for c in range(4)
]


def _load_slot() -> Dict[str, float]:
    if CLASSROOM_SLOT_PATH.exists():
        return json.loads(CLASSROOM_SLOT_PATH.read_text(encoding="utf-8"))
    return {
        "wing_center_y": 44.0,
        "x_min": 61.82,
        "x_max": 73.98,
        "y_min": 38.94,
        "y_max": 49.06,
        "z_floor": 8.53,
        "z_ceiling": 12.09,
        "corridor_y": 37.6,
    }


def _add_book_with_cover(
    mb: MeshBuilder,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    book_idx: int,
    rot_z: float,
) -> None:
    """Model a single textbook/workbook block with beveled spine edges and UV-mapped cover top."""
    cx, cy, cz = center
    bx, by, bz = size
    bev = 0.0022 if bz >= 0.018 else 0.0
    mb.add_box((cx, cy, cz), (bx, by, bz), "MAT_PaperWhite", bevel=bev, rot_z=rot_z)
    ca, sa = math.cos(rot_z), math.sin(rot_z)
    hx, hy = bx * 0.485, by * 0.485
    zt = cz + bz * 0.5 + 0.0015
    corners_local = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    pts = [(cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, zt) for lx, ly in corners_local]
    mb.add_uv_quad(pts[0], pts[1], pts[2], pts[3], "MAT_ClassroomBooks", uv_rect=BOOK_UV_CELLS[book_idx % 8])


def _add_student_station(
    mb: MeshBuilder,
    dx: float,
    dy: float,
    z_floor: float,
    station_idx: int,
    is_left_of_pair: bool,
    rng: random.Random,
) -> None:
    """
    Build one complete Chaoshi Grade-12 student desk, chair, under-desk book cubby,
    desktop high-stacked Gaokao book tower (`高三复习书堆`), pen cup, schoolbag, exam paper, and thermos.
    Students face +X toward the East smartboard podium.
    """
    desk_d = 0.48  # along X
    desk_w = 0.64  # along Y
    desk_h = 0.75

    # 1. Steel tubular desk legs + side foot stretchers
    leg_h = desk_h - 0.025
    for sx in (-0.19, 0.19):
        for sy in (-0.27, 0.27):
            mb.add_cylinder((dx + sx, dy + sy, z_floor + leg_h * 0.5), 0.016, 0.016, leg_h, "MAT_DeskSteel", segments=8)
    for sy in (-0.27, 0.27):
        mb.add_box((dx, dy + sy, z_floor + 0.14), (0.38, 0.022, 0.022), "MAT_DeskSteel")

    # Under-desk sheet-metal book cubby (`书斗`) + inner workbook stack
    cubby_z = z_floor + 0.58
    mb.add_box((dx + 0.02, dy, cubby_z - 0.07), (0.38, 0.52, 0.016), "MAT_DeskSteel")
    mb.add_box((dx + 0.20, dy, cubby_z), (0.016, 0.52, 0.14), "MAT_DeskSteel")
    mb.add_box((dx + 0.02, dy - 0.255, cubby_z), (0.38, 0.016, 0.14), "MAT_DeskSteel")
    mb.add_box((dx + 0.02, dy + 0.255, cubby_z), (0.38, 0.016, 0.14), "MAT_DeskSteel")
    mb.add_box((dx + 0.01, dy + rng.uniform(-0.04, 0.04), cubby_z - 0.01), (0.28, 0.36, 0.09), "MAT_PaperWhite", bevel=0.004)

    # Beveled warm wood-veneer desktop
    top_z = z_floor + desk_h
    mb.add_box((dx, dy, top_z - 0.014), (desk_d, desk_w, 0.028), "MAT_WoodDesk", bevel=0.006)

    # 2. Ergonomic Student Chair (`cx` behind desk along -X)
    cx = dx - 0.44 + rng.uniform(-0.025, 0.025)
    cy = dy + rng.uniform(-0.015, 0.015)
    seat_z = z_floor + 0.44
    for sx in (-0.16, 0.16):
        for sy in (-0.17, 0.17):
            mb.add_cylinder((cx + sx, cy + sy, z_floor + 0.22), 0.014, 0.014, 0.44, "MAT_DeskSteel", segments=8)
    mb.add_box((cx, cy, seat_z), (0.38, 0.40, 0.022), "MAT_WoodDesk", bevel=0.005)
    for sy in (-0.15, 0.15):
        mb.add_cylinder((cx - 0.17, cy + sy, seat_z + 0.19), 0.013, 0.013, 0.38, "MAT_DeskSteel", segments=8)
    mb.add_box((cx - 0.175, cy, seat_z + 0.29), (0.022, 0.38, 0.15), "MAT_WoodDesk", bevel=0.005)

    # 3. Iconic Chaoshi Grade-12 Desktop High Book Stacks (`高三课桌复习书堆`)
    stack_side = -1.0 if is_left_of_pair else 1.0
    tower_x = dx + 0.10
    tower_y = dy + stack_side * 0.19
    n_books = rng.randint(7, 11)
    cur_z = top_z
    for bi in range(n_books):
        bh = rng.uniform(0.022, 0.036)
        bw_book = rng.uniform(0.19, 0.23)
        bd_book = rng.uniform(0.26, 0.30)
        jitter_rot = rng.uniform(-0.09, 0.09)
        jx = tower_x + rng.uniform(-0.012, 0.012)
        jy = tower_y + rng.uniform(-0.012, 0.012)
        _add_book_with_cover(
            mb,
            center=(jx, jy, cur_z + bh * 0.5),
            size=(bd_book, bw_book, bh),
            book_idx=station_idx + bi * 3,
            rot_z=jitter_rot,
        )
        cur_z += bh

    # Secondary reference stack on opposite front corner
    sec_count = rng.randint(3, 5)
    sec_z = top_z
    for sbi in range(sec_count):
        sbh = rng.uniform(0.018, 0.026)
        _add_book_with_cover(
            mb,
            center=(dx + 0.13, dy - stack_side * 0.18, sec_z + sbh * 0.5),
            size=(0.24, 0.18, sbh),
            book_idx=station_idx + sbi + 4,
            rot_z=rng.uniform(-0.06, 0.06),
        )
        sec_z += sbh

    # Open mock-exam test paper (`汕头市高三模拟试卷`) & ballpoint pen on center writing zone
    paper_x = dx - 0.08
    paper_y = dy - stack_side * 0.04
    _add_book_with_cover(
        mb,
        center=(paper_x, paper_y, top_z + 0.003),
        size=(0.26, 0.36, 0.004),
        book_idx=6 if (station_idx % 2 == 0) else 7,
        rot_z=rng.uniform(-0.05, 0.05),
    )
    mb.add_box((paper_x - 0.02, paper_y + 0.08, top_z + 0.010), (0.14, 0.010, 0.010), "MAT_AluminumDark", rot_z=0.42)

    # Desktop Pen Holder (`笔筒`) with 3 colored pens/highlighters
    pc_x = dx + 0.02
    pc_y = dy + stack_side * 0.03
    mb.add_cylinder((pc_x, pc_y, top_z + 0.052), 0.032, 0.034, 0.104, "MAT_AluminumDark", segments=10)
    for p_off, p_mat, p_tilt in (
        (-0.010, "MAT_SportSeatRed", (0.14, -0.10, 0.0)),
        (0.008, "MAT_SportSeatBlue", (-0.12, 0.15, 0.0)),
        (0.002, "MAT_PrimaryOchre", (0.08, 0.12, 0.0)),
    ):
        mb.add_cylinder((pc_x + p_off, pc_y - p_off, top_z + 0.092), 0.005, 0.004, 0.14, p_mat, segments=6, rot_euler=p_tilt)

    # Side-hanging Student Canvas Backpack (`侧挂书包`) on ~55% of outer desk hooks
    if station_idx % 2 == 0:
        bag_mat = "MAT_SportSeatBlue" if (station_idx % 4 == 0) else "MAT_AluminumDark"
        bag_y = dy + stack_side * 0.34
        mb.add_box((dx - 0.01, bag_y, z_floor + 0.44), (0.28, 0.11, 0.36), bag_mat, bevel=0.025, bevel_segments=2)
        mb.add_box((dx - 0.01, bag_y + stack_side * 0.05, z_floor + 0.38), (0.21, 0.04, 0.18), bag_mat, bevel=0.015)

    # Student insulated water bottle (`保温杯`) on ~70% of desks
    if station_idx % 3 != 1:
        cup_mat = "MAT_StainlessSteel" if (station_idx % 2 == 0) else ("MAT_SportSeatBlue" if station_idx % 4 == 1 else "MAT_SportSeatRed")
        cup_x = dx + 0.15
        cup_y = dy - stack_side * 0.02
        mb.add_cylinder((cup_x, cup_y, top_z + 0.095), 0.034, 0.032, 0.19, cup_mat, segments=10)
        mb.add_cylinder((cup_x, cup_y, top_z + 0.198), 0.030, 0.028, 0.024, "MAT_AluminumDark", segments=10)


def build_standard_classroom(output_glb: Path) -> None:
    """Build `ROOM_ChaoshiClassroom` and export standalone `chaoshi_classroom.glb`."""
    reset_clean_scene()
    mat_lib = MaterialLibrary()
    slot = _load_slot()
    rng = random.Random(20260607)  # Gaokao date seed

    x0, x1 = slot["x_min"], slot["x_max"]
    y0, y1 = slot["y_min"], slot["y_max"]
    zf, zc = slot["z_floor"], slot["z_ceiling"]

    room_len = x1 - x0  # ~12.16m along X
    room_wid = y1 - y0  # ~10.12m along Y
    room_h = zc - zf    # ~3.56m
    rcx = (x0 + x1) * 0.5
    rcy = (y0 + y1) * 0.5

    mb = MeshBuilder("ROOM_ChaoshiClassroom", mat_lib)

    # 1. Interior Floor, End Partition Walls & Dado Wainscoting
    mb.add_box((rcx, rcy, zf + 0.02), (room_len, room_wid, 0.04), "MAT_TerrazzoFloor", uv_scale=0.5)
    z_base = zf + 0.04

    # East Teaching Wall (`x1`) & West Rear Wall (`x0`) + Wood Dado Wainscoting (`1.12m` high)
    dado_h = 1.12
    upper_h = room_h - 0.08 - dado_h
    for wall_x, in_sign in ((x1 - 0.05, -1.0), (x0 + 0.05, 1.0)):
        mb.add_box((wall_x, rcy, z_base + dado_h * 0.5), (0.09, room_wid, dado_h), "MAT_WoodWarm")
        mb.add_box((wall_x + in_sign * 0.015, rcy, z_base + dado_h + 0.025), (0.11, room_wid, 0.05), "MAT_GoldBrass")
        mb.add_box((wall_x, rcy, z_base + dado_h + upper_h * 0.5), (0.08, room_wid, upper_h), "MAT_ClassWallCream")

    # Low interior window-sill dado trim along South (-Y) & North (+Y) walls (staying below window sill zf + 0.96m)
    sill_dado_h = 0.88
    for wall_y, in_sign in ((y0 + 0.04, 1.0), (y1 - 0.04, -1.0)):
        mb.add_box((rcx, wall_y, z_base + sill_dado_h * 0.5), (room_len - 0.16, 0.07, sill_dado_h), "MAT_WoodWarm")
        mb.add_box((rcx, wall_y + in_sign * 0.02, z_base + sill_dado_h + 0.02), (room_len - 0.16, 0.12, 0.04), "MAT_WarmStone")

    # 2. Suspended Acoustic Grid Ceiling, Central-AC Cassette Vents (`中央空调出风口`), LED Light Panels & Ceiling Fans
    ceil_z = zc - 0.04
    mb.add_box((rcx, rcy, ceil_z + 0.02), (room_len, room_wid, 0.04), "MAT_ClassWallCream")
    # Ceiling aluminum T-bar grid ribs
    for gx in [x0 + i * (room_len / 6.0) for i in range(1, 6)]:
        mb.add_box((gx, rcy, ceil_z - 0.008), (0.04, room_wid - 0.1, 0.018), "MAT_IvoryTile")
    for gy in [y0 + i * (room_wid / 5.0) for i in range(1, 5)]:
        mb.add_box((rcx, gy, ceil_z - 0.008), (room_len - 0.1, 0.04, 0.018), "MAT_IvoryTile")

    # 4 Recessed 4-Way Central Air-Conditioning Supply Cassettes (`中央空调四面出风口`)
    ac_xs = (rcx - 2.9, rcx + 2.5)
    ac_ys = (rcy - 2.4, rcy + 2.4)
    for ax in ac_xs:
        for ay in ac_ys:
            mb.add_box((ax, ay, ceil_z - 0.03), (0.96, 0.96, 0.06), "MAT_WhitePaint", bevel=0.01)
            mb.add_box((ax, ay, ceil_z - 0.062), (0.56, 0.56, 0.016), "MAT_IvoryTile")
            # Louvered supply air slots on all 4 sides + return grille slats in center
            for off in (-0.36, 0.36):
                mb.add_box((ax + off, ay, ceil_z - 0.062), (0.10, 0.64, 0.014), "MAT_AluminumDark")
                mb.add_box((ax, ay + off, ceil_z - 0.062), (0.64, 0.10, 0.014), "MAT_AluminumDark")
            for slat_i in range(-3, 4):
                mb.add_box((ax, ay + slat_i * 0.07, ceil_z - 0.071), (0.48, 0.018, 0.008), "MAT_AluminumDark")

    # 9 Dual-Tube Recessed LED Classroom Light Panels (`3 x 3` matrix)
    for lx in (rcx - 3.9, rcx - 0.2, rcx + 3.5):
        for ly in (rcy - 3.0, rcy, rcy + 3.0):
            mb.add_box((lx, ly, ceil_z - 0.022), (1.28, 0.36, 0.04), "MAT_AluminumDark")
            mb.add_box((lx, ly - 0.08, ceil_z - 0.045), (1.20, 0.07, 0.015), "MAT_LampGlow")
            mb.add_box((lx, ly + 0.08, ceil_z - 0.045), (1.20, 0.07, 0.015), "MAT_LampGlow")

    # 4 Rotary Ceiling Circulation Fans
    for fx in (rcx - 1.9, rcx + 1.5):
        for fy in (rcy - 1.5, rcy + 1.5):
            mb.add_cylinder((fx, fy, ceil_z - 0.20), 0.022, 0.022, 0.38, "MAT_WhitePaint", segments=8)
            mb.add_cylinder((fx, fy, ceil_z - 0.40), 0.13, 0.11, 0.07, "MAT_WhitePaint", segments=12)
            for b_ang in (0.0, 2.094, 4.188):
                bx = fx + math.cos(b_ang) * 0.34
                by = fy + math.sin(b_ang) * 0.34
                mb.add_box((bx, by, ceil_z - 0.40), (0.54, 0.11, 0.012), "MAT_WhitePaint", rot_z=b_ang)

    # 3. Front Teaching Wall (`x1`), Wooden Podium, Sliding Chalkboard + Electronic Smartboard & Gaokao Banner
    fx_wall = x1 - 0.10
    # Stepped wooden podium platform (`5.8m` wide across Y, `1.45m` deep along X)
    pod_h = 0.20
    mb.add_box((fx_wall - 0.72, rcy, z_base + pod_h * 0.5), (1.44, 5.8, pod_h), "MAT_WoodWarm", bevel=0.015)
    mb.add_box((fx_wall - 1.44, rcy, z_base + pod_h - 0.015), (0.05, 5.82, 0.03), "MAT_GoldBrass")

    # 3-Panel Green Chalkboard + Central Glowing Interactive Electronic Whiteboard (`6.2m x 1.56m`)
    board_cz = z_base + 1.72
    mb.add_framed_sign(
        center=(fx_wall - 0.04, rcy, board_cz),
        width=6.20,
        height=1.58,
        depth=0.09,
        sign_mat="MAT_ClassroomBoard",
        frame_mat="MAT_StainlessSteel",
        facing="-X",
    )
    # Chalk dust tray + 2 felt erasers + chalk box
    mb.add_box((fx_wall - 0.12, rcy, board_cz - 0.81), (0.14, 6.22, 0.035), "MAT_StainlessSteel")
    mb.add_box((fx_wall - 0.13, rcy - 1.35, board_cz - 0.77), (0.07, 0.16, 0.045), "MAT_SportSeatBlue")
    mb.add_box((fx_wall - 0.13, rcy + 1.45, board_cz - 0.77), (0.07, 0.16, 0.045), "MAT_TerracottaRoof")
    mb.add_box((fx_wall - 0.13, rcy + 1.72, board_cz - 0.76), (0.09, 0.12, 0.07), "MAT_PaperWhite")

    # Wall-mounted PA Classroom Speakers flanking chalkboard
    for spk_y in (rcy - 3.45, rcy + 3.45):
        mb.add_box((fx_wall - 0.09, spk_y, board_cz + 0.35), (0.18, 0.24, 0.46), "MAT_AluminumDark", bevel=0.015)

    # Above-Board Five-Star Red Flag + Motivational Banner (`拼搏百天，圆梦清北`)
    # UV layout in classroom_banners.png (V=1 at top):
    #   Top-left banner: u in [0.006, 0.742], v in [0.522, 0.976]
    #   Top-right Five-Star Flag: u in [0.756, 0.994], v in [0.522, 0.976]
    top_decor_z = z_base + 2.90
    mb.add_framed_sign(
        center=(fx_wall - 0.03, rcy - 2.55, top_decor_z),
        width=0.96,
        height=0.64,
        depth=0.04,
        sign_mat="MAT_ClassroomBanners",
        frame_mat="MAT_GoldBrass",
        facing="-X",
        uv_rect=(0.756, 0.522, 0.994, 0.976),
    )
    mb.add_framed_sign(
        center=(fx_wall - 0.03, rcy + 0.65, top_decor_z),
        width=4.85,
        height=0.58,
        depth=0.04,
        sign_mat="MAT_ClassroomBanners",
        frame_mat="MAT_GoldBrass",
        facing="-X",
        uv_rect=(0.006, 0.522, 0.742, 0.976),
    )
    # Round Classroom Wall Clock
    clk_y = rcy + 3.55
    mb.add_cylinder((fx_wall - 0.03, clk_y, top_decor_z), 0.22, 0.22, 0.05, "MAT_AluminumDark", segments=16, rot_euler=(0.0, math.pi * 0.5, 0.0))
    mb.add_cylinder((fx_wall - 0.045, clk_y, top_decor_z), 0.19, 0.19, 0.03, "MAT_WhitePaint", segments=16, rot_euler=(0.0, math.pi * 0.5, 0.0))

    # Teacher's Multimedia Lectern Desk (`多媒体讲桌` on podium)
    lec_x, lec_y = fx_wall - 0.92, rcy - 0.15
    lec_z0 = z_base + pod_h
    mb.add_box((lec_x, lec_y, lec_z0 + 0.48), (0.68, 1.24, 0.96), "MAT_WoodDesk", bevel=0.02)
    mb.add_box((lec_x + 0.04, lec_y, lec_z0 + 0.98), (0.74, 1.32, 0.04), "MAT_DarkGranite", bevel=0.01)
    # Angled teacher LCD screen, gooseneck microphone & teacher thermos
    mb.add_box((lec_x + 0.14, lec_y - 0.24, lec_z0 + 1.14), (0.04, 0.48, 0.30), "MAT_AluminumDark", bevel=0.008)
    mb.add_box((lec_x + 0.115, lec_y - 0.24, lec_z0 + 1.14), (0.01, 0.43, 0.25), "MAT_LampGlow")
    mb.add_cylinder((lec_x - 0.10, lec_y + 0.28, lec_z0 + 1.15), 0.008, 0.006, 0.32, "MAT_AluminumDark", segments=6)
    mb.add_cylinder((lec_x + 0.10, lec_y + 0.44, lec_z0 + 1.11), 0.038, 0.036, 0.22, "MAT_StainlessSteel", segments=10)

    # 4. Rear Culture Wall (`x0`): Motivational Banner (`日清日新，深耕奋进`) & 48-Cubby Student Book Lockers
    rx_wall = x0 + 0.10
    mb.add_framed_sign(
        center=(rx_wall + 0.03, rcy, z_base + 2.86),
        width=6.60,
        height=0.64,
        depth=0.04,
        sign_mat="MAT_ClassroomBanners",
        frame_mat="MAT_GoldBrass",
        facing="+X",
        uv_rect=(0.006, 0.024, 0.994, 0.476),
    )
    # Rear Black Honor Bulletin Board
    mb.add_framed_sign(
        center=(rx_wall + 0.03, rcy, z_base + 2.02),
        width=5.40,
        height=0.82,
        depth=0.05,
        sign_mat="MAT_SignHonorRoll",
        frame_mat="MAT_WoodWarm",
        facing="+X",
    )

    # 48-Cubby Rear Wooden Student Storage Lockers (`12 cols x 3 tiers` below rear bulletin board)
    loc_w = 7.4
    loc_h = 1.42
    loc_d = 0.40
    mb.add_box((rx_wall + loc_d * 0.5, rcy, z_base + loc_h * 0.5), (loc_d, loc_w, loc_h), "MAT_WoodDesk", bevel=0.015)
    n_lcols, n_lrows = 12, 3
    cell_y = (loc_w - 0.16) / n_lcols
    cell_z = (loc_h - 0.14) / n_lrows
    for lc in range(n_lcols):
        ly_c = rcy - (loc_w - 0.16) * 0.5 + (lc + 0.5) * cell_y
        for lr in range(n_lrows):
            lz_c = z_base + 0.07 + (lr + 0.5) * cell_z
            mb.add_box((rx_wall + loc_d + 0.01, ly_c, lz_c), (0.02, cell_y - 0.035, cell_z - 0.035), "MAT_WoodWarm")
            mb.add_box((rx_wall + loc_d + 0.025, ly_c + cell_y * 0.32, lz_c), (0.02, 0.02, 0.08), "MAT_StainlessSteel")

    # 5. 48 Student Desks & Chairs (`8 rows along X` x `6 columns = 3 paired同桌 groups across Y`)
    # Row 0 is frontmost (closest to East podium `fx_wall`), Row 7 is rearmost (near `rx_wall`)
    n_rows = 8
    front_desk_x = fx_wall - 2.32
    row_pitch_x = 1.06

    # 3 paired-desk Y centers with comfortable 0.85m walking aisles between pairs
    pair_centers_y = (rcy - 2.85, rcy, rcy + 2.85)
    desk_half_span = 0.33

    station_idx = 0
    for r_idx in range(n_rows):
        dx = front_desk_x - r_idx * row_pitch_x
        for p_cy in pair_centers_y:
            for side_idx, dy_off in enumerate((-desk_half_span, desk_half_span)):
                _add_student_station(
                    mb,
                    dx=dx,
                    dy=p_cy + dy_off,
                    z_floor=z_base,
                    station_idx=station_idx,
                    is_left_of_pair=(side_idx == 0),
                    rng=rng,
                )
                station_idx += 1

    mb.finalize(
        extras={
            "landmark_id": "standard_classroom",
            "title_cn": "潮实高三标准多媒体教室",
            "zone_cn": "高中部笃行楼三楼内景",
            "interactive": True,
            "desk_count": 48,
        }
    )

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


if __name__ == "__main__":
    out_file = PUBLIC_MODELS_DIR / "chaoshi_classroom.glb"
    build_standard_classroom(out_file)
    print(f"[build_classroom] Exported {out_file} ({out_file.stat().st_size // 1024} KB)")
