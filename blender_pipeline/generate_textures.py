#!/usr/bin/env python3
"""
Procedural PBR Texture & Cultural Signage Baker for Chaoyang Experimental School (Old Campus).

Generates seamless architectural PBR maps (albedo, roughness, OpenGL tangent-space normal,
evening self-study emissive masks), 1:1 UV sports surfaces (400m 8-lane stadium track & pitch,
basketball court, 50m swimming pool), and authentic Simplified Chinese campus signage &
Grade-12 standard classroom assets.

All outputs are written to `blender_pipeline/.cache/textures/` with a `manifest.json`
consumed by Blender 4.0 scripts (`build_campus.py` and `build_classroom.py`) for embedding
directly into standalone `.glb` files.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

PIPELINE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PIPELINE_DIR / ".cache" / "textures"

# Simplified Chinese TTC index = 2 in Ubuntu NotoSansCJK / NotoSerifCJK collections
NOTO_SANS_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
NOTO_SANS_REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
NOTO_SERIF_BOLD = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
NOTO_SERIF_REG = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"
TTC_SC_INDEX = 2


def load_font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    """Load Simplified Chinese Noto CJK font with deterministic fallback."""
    candidates: Dict[str, List[Tuple[str, int]]] = {
        "serif_bold": [(NOTO_SERIF_BOLD, TTC_SC_INDEX), (NOTO_SANS_BOLD, TTC_SC_INDEX)],
        "serif_reg": [(NOTO_SERIF_REG, TTC_SC_INDEX), (NOTO_SANS_REG, TTC_SC_INDEX)],
        "sans_bold": [(NOTO_SANS_BOLD, TTC_SC_INDEX), (NOTO_SERIF_BOLD, TTC_SC_INDEX)],
        "sans_reg": [(NOTO_SANS_REG, TTC_SC_INDEX), (NOTO_SERIF_REG, TTC_SC_INDEX)],
    }
    for path_str, idx in candidates.get(kind, candidates["sans_bold"]):
        p = Path(path_str)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size, index=idx)
            except Exception:
                return ImageFont.truetype(str(p), size=size)
    raise FileNotFoundError(
        "Noto CJK fonts not found. Install via: sudo apt-get install -y fonts-noto-cjk"
    )


def draw_tracked_centered_text(
    draw: ImageDraw.ImageDraw,
    box: Tuple[float, float, float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: Tuple[int, ...],
    tracking: int = 0,
    shadow_fill: Optional[Tuple[int, ...]] = None,
    shadow_offset: Tuple[int, int] = (2, 3),
) -> None:
    """Draw text dead-center inside `box = (x0, y0, x1, y1)` with optional character tracking."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5

    if tracking <= 0:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = cx - tw * 0.5 - bbox[0]
        ty = cy - th * 0.5 - bbox[1]
        if shadow_fill is not None:
            draw.text((tx + shadow_offset[0], ty + shadow_offset[1]), text, font=font, fill=shadow_fill)
        draw.text((tx, ty), text, font=font, fill=fill)
        return

    glyph_boxes = [draw.textbbox((0, 0), ch, font=font) for ch in text]
    widths = [b[2] - b[0] for b in glyph_boxes]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    min_top = min(b[1] for b in glyph_boxes)
    max_bot = max(b[3] for b in glyph_boxes)
    th = max_bot - min_top

    cursor_x = cx - total_w * 0.5
    ty = cy - th * 0.5 - min_top

    for ch, b, w in zip(text, glyph_boxes, widths):
        gx = cursor_x - b[0]
        if shadow_fill is not None:
            draw.text((gx + shadow_offset[0], ty + shadow_offset[1]), ch, font=font, fill=shadow_fill)
        draw.text((gx, ty), ch, font=font, fill=fill)
        cursor_x += w + tracking


def height_to_normal_map(height_img: Image.Image, strength: float = 2.2) -> Image.Image:
    """
    Convert an 8-bit grayscale heightmap (white = raised, dark = recessed)
    into an OpenGL (+Y up, glTF 2.0 standard) tangent-space RGB normal map.
    Uses wrap-around ImageChops.offset + signed ImageChops.subtract so slopes
    produce full symmetric [0..255] normal vectors centered at 128.
    """
    gray = height_img.convert("L")
    w, h = gray.size
    scale = max(0.25, 1.5 / max(0.1, strength))

    # Central finite differences with wrap-around tiling:
    # nx = 128 + (H(x-1) - H(x+1)) / scale  -> left edge of raised tile tilts -X (<128)
    h_left = ImageChops.offset(gray, 1, 0)
    h_right = ImageChops.offset(gray, -1, 0)
    nx = ImageChops.subtract(h_left, h_right, scale=scale, offset=128)

    # ny = 128 + (H(y+1) - H(y-1)) / scale  -> top edge (y-1 groove, y+1 raised) tilts +Y (>128)
    h_down = ImageChops.offset(gray, 0, -1)
    h_up = ImageChops.offset(gray, 0, 1)
    ny = ImageChops.subtract(h_down, h_up, scale=scale, offset=128)

    nz = Image.new("L", (w, h), 242)
    return Image.merge("RGB", (nx, ny, nz))


def make_seamless_noise(size: int, sigma: float = 24.0, blur_radius: float = 1.0) -> Image.Image:
    """Generate a tileable grayscale noise map using quadrant cross-blending."""
    base = Image.effect_noise((size, size), sigma)
    shifted_x = ImageChops.offset(base, size // 2, 0)
    shifted_xy = ImageChops.offset(base, size // 2, size // 2)

    # Smooth diamond/cosine weight mask so seams vanish completely
    mask_x = Image.new("L", (size, 1))
    mx_pixels = [int(255 * 0.5 * (1.0 - math.cos(2.0 * math.pi * x / size))) for x in range(size)]
    mask_x.putdata(mx_pixels)
    mask_x = mask_x.resize((size, size), Image.Resampling.NEAREST)

    mask_y = mask_x.transpose(Image.Transpose.ROTATE_90)
    blend1 = Image.composite(base, shifted_x, mask_x)
    blend2 = Image.composite(blend1, shifted_xy, mask_y)
    if blur_radius > 0:
        blend2 = blend2.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    return blend2


def bake_ceramic_tile_pbr(
    prefix: str,
    base_rgb: Tuple[int, int, int],
    mortar_rgb: Tuple[int, int, int],
    cols: int,
    rows: int,
    color_jitter: int,
    tile_roughness: int,
    mortar_roughness: int,
    rng: random.Random,
) -> Dict[str, str]:
    """Bake seamless running-bond architectural split-tile albedo, roughness, and normal maps."""
    size = 1024
    albedo = Image.new("RGB", (size, size), mortar_rgb)
    rough = Image.new("L", (size, size), mortar_roughness)
    height = Image.new("L", (size, size), 52)

    d_alb = ImageDraw.Draw(albedo)
    d_rgh = ImageDraw.Draw(rough)
    d_hgt = ImageDraw.Draw(height)

    cell_w = size / cols
    cell_h = size / rows
    joint = max(3, int(min(cell_w, cell_h) * 0.085))

    for r in range(rows):
        offset = (cell_w * 0.5) if (r % 2 == 1) else 0.0
        y0 = int(round(r * cell_h)) + joint // 2
        y1 = int(round((r + 1) * cell_h)) - (joint - joint // 2)

        for c in range(-1, cols + 1):
            x0 = int(round(c * cell_w + offset)) + joint // 2
            x1 = int(round((c + 1) * cell_w + offset)) - (joint - joint // 2)
            if x1 <= 0 or x0 >= size:
                continue

            delta = rng.randint(-color_jitter, color_jitter)
            warm_shift = rng.randint(-4, 4)
            tc = (
                max(0, min(255, base_rgb[0] + delta + warm_shift)),
                max(0, min(255, base_rgb[1] + int(delta * 0.75))),
                max(0, min(255, base_rgb[2] + int(delta * 0.65) - warm_shift)),
            )
            tr = max(25, min(245, tile_roughness + rng.randint(-10, 10)))
            th = max(160, min(245, 218 + rng.randint(-12, 12)))

            bx0, bx1 = max(0, x0), min(size - 1, x1)
            d_alb.rectangle([bx0, y0, bx1, y1], fill=tc)
            d_rgh.rectangle([bx0, y0, bx1, y1], fill=tr)
            d_hgt.rectangle([bx0, y0, bx1, y1], fill=th)

    # Subtle micro-grain so ceramic glaze & cement joints have tactile realism
    grain = make_seamless_noise(size, sigma=14.0, blur_radius=0.6)
    grain_rgb = Image.merge("RGB", (grain, grain, grain))
    albedo = ImageChops.blend(albedo, ImageChops.multiply(albedo, grain_rgb), 0.12)
    rough = ImageChops.blend(rough, grain, 0.10)

    height_soft = height.filter(ImageFilter.GaussianBlur(radius=1.35))
    normal = height_to_normal_map(height_soft, strength=2.6)

    paths = {
        f"{prefix}_albedo": f"{prefix}_albedo.png",
        f"{prefix}_roughness": f"{prefix}_roughness.png",
        f"{prefix}_normal": f"{prefix}_normal.png",
    }
    albedo.save(OUTPUT_DIR / paths[f"{prefix}_albedo"])
    rough.save(OUTPUT_DIR / paths[f"{prefix}_roughness"])
    normal.save(OUTPUT_DIR / paths[f"{prefix}_normal"])
    return paths


def bake_granite_and_asphalt_pbr() -> Dict[str, str]:
    """Bake ceremonial plaza sesame-granite paving slabs and Chengbei 4th Road asphalt."""
    size = 1024
    # 1. Granite Plaza Paving
    n_fine = make_seamless_noise(size, sigma=38.0, blur_radius=0.4)
    n_med = make_seamless_noise(size, sigma=26.0, blur_radius=1.8)
    speckle = ImageChops.blend(n_fine, n_med, 0.45)

    r_ch = speckle.point(lambda v: max(145, min(232, int(162 + (v - 128) * 0.42))))
    g_ch = speckle.point(lambda v: max(142, min(228, int(158 + (v - 128) * 0.40))))
    b_ch = speckle.point(lambda v: max(136, min(222, int(152 + (v - 128) * 0.38))))
    granite_alb = Image.merge("RGB", (r_ch, g_ch, b_ch))
    granite_rgh = speckle.point(lambda v: max(85, min(205, int(138 + (128 - v) * 0.35))))
    granite_hgt = Image.new("L", (size, size), 215)

    d_alb = ImageDraw.Draw(granite_alb)
    d_rgh = ImageDraw.Draw(granite_rgh)
    d_hgt = ImageDraw.Draw(granite_hgt)

    grid = 4
    step = size // grid
    for i in range(grid):
        pos = i * step
        d_alb.line([(pos, 0), (pos, size)], fill=(122, 118, 112), width=4)
        d_alb.line([(0, pos), (size, pos)], fill=(122, 118, 112), width=4)
        d_rgh.line([(pos, 0), (pos, size)], fill=215, width=4)
        d_rgh.line([(0, pos), (size, pos)], fill=215, width=4)
        d_hgt.line([(pos, 0), (pos, size)], fill=75, width=5)
        d_hgt.line([(0, pos), (size, pos)], fill=75, width=5)

    granite_nrm = height_to_normal_map(
        ImageChops.blend(granite_hgt.filter(ImageFilter.GaussianBlur(1.2)), n_fine, 0.14),
        strength=2.1,
    )

    # 2. Urban Asphalt
    asp_noise = make_seamless_noise(size, sigma=42.0, blur_radius=0.5)
    asp_l = asp_noise.point(lambda v: max(36, min(92, int(56 + (v - 128) * 0.24))))
    asphalt_alb = Image.merge("RGB", (asp_l, asp_l, asp_l.point(lambda v: min(255, v + 3))))
    asphalt_rgh = asp_noise.point(lambda v: max(165, min(242, int(206 + (128 - v) * 0.25))))

    paths = {
        "granite_plaza_albedo": "granite_plaza_albedo.png",
        "granite_plaza_roughness": "granite_plaza_roughness.png",
        "granite_plaza_normal": "granite_plaza_normal.png",
        "asphalt_road_albedo": "asphalt_road_albedo.png",
        "asphalt_road_roughness": "asphalt_road_roughness.png",
    }
    granite_alb.save(OUTPUT_DIR / paths["granite_plaza_albedo"])
    granite_rgh.save(OUTPUT_DIR / paths["granite_plaza_roughness"])
    granite_nrm.save(OUTPUT_DIR / paths["granite_plaza_normal"])
    asphalt_alb.save(OUTPUT_DIR / paths["asphalt_road_albedo"])
    asphalt_rgh.save(OUTPUT_DIR / paths["asphalt_road_roughness"])
    return paths


def bake_window_atlas(rng: random.Random) -> Dict[str, str]:
    """
    Bake 4x4 architectural window bay atlas:
    - `window_day_albedo.png`: tinted reflective blue-slate glass with interior blinds & ceiling hints
    - `window_night_emissive.png`: iconic Chaoshi evening self-study (`晚自习亮灯`) warm classroom glow
    """
    size = 1024
    cells = 4
    cell = size // cells

    day = Image.new("RGB", (size, size), (42, 58, 74))
    night = Image.new("RGB", (size, size), (0, 0, 0))

    d_day = ImageDraw.Draw(day)
    d_nit = ImageDraw.Draw(night)

    # Pre-chosen realistic lighting levels across 16 window variations (high lit ratio for evening self-study)
    lit_profiles = [
        1.0, 0.96, 1.0, 0.92,
        0.88, 1.0, 0.95, 0.35,
        1.0, 0.94, 1.0, 0.90,
        0.22, 0.98, 0.92, 1.0,
    ]

    for row in range(cells):
        for col in range(cells):
            idx = row * cells + col
            x0, y0 = col * cell, row * cell
            x1, y1 = x0 + cell - 1, y0 + cell - 1

            # Subtle daytime sky gradient reflection per pane
            for py in range(cell):
                t = py / max(1, cell - 1)
                r = int(52 + (1 - t) * 26)
                g = int(74 + (1 - t) * 34)
                b = int(96 + (1 - t) * 42)
                d_day.line([(x0, y0 + py), (x1, y0 + py)], fill=(r, g, b))

            # Optional interior Venetian blinds / curtain band on top 22%
            blind_h = int(cell * (0.16 + 0.08 * ((idx * 3) % 3)))
            d_day.rectangle([x0 + 6, y0 + 6, x1 - 6, y0 + blind_h], fill=(168, 174, 180))
            for by in range(y0 + 10, y0 + blind_h, 7):
                d_day.line([(x0 + 6, by), (x1 - 6, by)], fill=(128, 136, 144), width=2)

            # Night self-study emissive interior
            intensity = lit_profiles[idx]
            warm_temp = rng.uniform(0.94, 1.04)
            for py in range(8, cell - 8):
                # Brighter toward ceiling fluorescent tubes, soft falloff toward desk level
                t = py / max(1, cell - 1)
                vert_falloff = 1.05 - 0.32 * t
                val = intensity * vert_falloff
                er = max(0, min(255, int(255 * val * warm_temp)))
                eg = max(0, min(255, int(232 * val)))
                eb = max(0, min(255, int(176 * val / warm_temp)))
                d_nit.line([(x0 + 8, y0 + py), (x1 - 8, y0 + py)], fill=(er, eg, eb))

            # Bright ceiling dual LED light bars inside lit classrooms
            if intensity > 0.6:
                tube_y = y0 + int(cell * 0.24)
                d_nit.rectangle([x0 + 26, tube_y, x0 + cell // 2 - 14, tube_y + 7], fill=(255, 252, 240))
                d_nit.rectangle([x0 + cell // 2 + 14, tube_y, x1 - 26, tube_y + 7], fill=(255, 252, 240))

                # Subtle silhouette of desk/book stacks along lower window sill
                sill_y = y1 - int(cell * 0.17)
                for sx in range(x0 + 18, x1 - 30, 34):
                    bh = rng.randint(10, 24)
                    d_nit.rectangle(
                        [sx, sill_y - bh, sx + 22, y1 - 8],
                        fill=(int(95 * intensity), int(78 * intensity), int(56 * intensity)),
                    )

            # Dark aluminum mullion cross-bars so emissive matches 3D window frames cleanly
            mid_x = x0 + cell // 2
            transom_y = y0 + int(cell * 0.28)
            for target_draw, frame_col in ((d_day, (46, 50, 56)), (d_nit, (8, 8, 10))):
                target_draw.rectangle([x0, y0, x1, y1], outline=frame_col, width=7)
                target_draw.line([(mid_x, y0), (mid_x, y1)], fill=frame_col, width=6)
                target_draw.line([(x0, transom_y), (x1, transom_y)], fill=frame_col, width=5)

    paths = {
        "window_day_albedo": "window_day_albedo.png",
        "window_night_emissive": "window_night_emissive.png",
    }
    day.save(OUTPUT_DIR / paths["window_day_albedo"])
    night.save(OUTPUT_DIR / paths["window_night_emissive"])
    return paths


def bake_sports_and_pool_surfaces() -> Tuple[Dict[str, str], Dict[str, float]]:
    """
    Bake 1:1 UV-mapped 400m 8-lane stadium track & striped football field,
    FIBA outdoor basketball court, and 50m 8-lane swimming pool mosaic + water normal.
    Returns (texture_paths, stadium_metric_layout).
    """
    # 1. 400m 8-Lane Athletics Stadium (metric ground apron: 120m wide x 196m long)
    tex_w, tex_h = 2048, 2048
    field_w_m, field_l_m = 120.0, 196.0

    def m_to_px(xm: float, ym: float) -> Tuple[float, float]:
        # xm in [-field_w_m/2, +field_w_m/2], ym in [-field_l_m/2, +field_l_m/2]
        u = (xm + field_w_m * 0.5) / field_w_m
        v = (ym + field_l_m * 0.5) / field_l_m
        return (u * tex_w, (1.0 - v) * tex_h)

    stadium = Image.new("RGB", (tex_w, tex_h), (58, 112, 66))  # outer silicon-PU green apron
    stad_rgh = Image.new("L", (tex_w, tex_h), 198)
    draw = ImageDraw.Draw(stadium)
    d_rgh = ImageDraw.Draw(stad_rgh)

    # Standard 400m track geometry: straight = 84.39m, inner radius = 36.50m, 8 lanes * 1.22m = 9.76m
    half_straight = 84.39 * 0.5
    r_inner = 36.50
    lane_w = 1.22
    num_lanes = 8
    r_outer = r_inner + num_lanes * lane_w  # 46.26m

    def draw_stadium_pill(radius_m: float, fill_rgb: Optional[Tuple[int, int, int]], outline_rgb=None, width_px=2, target=draw, fill_l=None):
        x_left, y_top = m_to_px(-radius_m, half_straight + radius_m)
        x_right, y_bot = m_to_px(radius_m, -(half_straight + radius_m))
        # Upper semicircle bbox
        _, uy0 = m_to_px(0, half_straight + radius_m)
        _, uy1 = m_to_px(0, half_straight - radius_m)
        # Lower semicircle bbox
        _, ly0 = m_to_px(0, -half_straight + radius_m)
        _, ly1 = m_to_px(0, -half_straight - radius_m)

        if fill_rgb is not None or fill_l is not None:
            col = fill_rgb if fill_rgb is not None else fill_l
            target.rectangle([x_left, (uy0 + uy1) * 0.5, x_right, (ly0 + ly1) * 0.5], fill=col)
            target.pieslice([x_left, uy0, x_right, uy1], start=180, end=360, fill=col)
            target.pieslice([x_left, ly0, x_right, ly1], start=0, end=180, fill=col)

        if outline_rgb is not None:
            target.arc([x_left, uy0, x_right, uy1], start=180, end=360, fill=outline_rgb, width=width_px)
            target.arc([x_left, ly0, x_right, ly1], start=0, end=180, fill=outline_rgb, width=width_px)
            target.line([(x_left, (uy0 + uy1) * 0.5), (x_left, (ly0 + ly1) * 0.5)], fill=outline_rgb, width=width_px)
            target.line([(x_right, (uy0 + uy1) * 0.5), (x_right, (ly0 + ly1) * 0.5)], fill=outline_rgb, width=width_px)

    # Outer red EPDM rubber apron + 110m hurdles straightaway extension on West (-X) side
    draw_stadium_pill(r_outer + 1.5, fill_rgb=(188, 64, 52))
    draw_stadium_pill(r_outer + 1.5, fill_rgb=None, target=d_rgh, fill_l=186)

    sx0, sy0 = m_to_px(-(r_outer + 1.2), 62.0)
    sx1, sy1 = m_to_px(-r_inner, -62.0)
    draw.rectangle([sx0, sy0, sx1, sy1], fill=(188, 64, 52))

    # Inner green turf D-zones + football pitch
    draw_stadium_pill(r_inner, fill_rgb=(54, 126, 62))
    draw_stadium_pill(r_inner, fill_rgb=None, target=d_rgh, fill_l=224)

    # Two-tone mowed football grass stripes (68m x 105m pitch)
    pitch_w, pitch_l = 68.0, 105.0
    num_stripes = 14
    stripe_l = pitch_l / num_stripes
    for i in range(num_stripes):
        ym_top = pitch_l * 0.5 - i * stripe_l
        ym_bot = ym_top - stripe_l
        px0, py0 = m_to_px(-pitch_w * 0.5, ym_top)
        px1, py1 = m_to_px(pitch_w * 0.5, ym_bot)
        grass_col = (52, 132, 60) if (i % 2 == 0) else (62, 146, 68)
        draw.rectangle([px0, py0, px1, py1], fill=grass_col)

    # 8 White Track Lane Dividers + Sprint Extension Lines + Lane Numbers
    lane_font = load_font("sans_bold", 16)
    for lane in range(num_lanes + 1):
        rl = r_inner + lane * lane_w
        draw_stadium_pill(rl, fill_rgb=None, outline_rgb=(246, 246, 244), width_px=2)
        lx, ly_top = m_to_px(-rl, 62.0)
        _, ly_bot = m_to_px(-rl, -62.0)
        draw.line([(lx, ly_top), (lx, ly_bot)], fill=(246, 246, 244), width=2)

        if lane < num_lanes:
            mid_r = rl + lane_w * 0.5
            nx, ny = m_to_px(-mid_r, -half_straight + 3.0)
            draw_tracked_centered_text(draw, (nx - 8, ny - 8, nx + 8, ny + 8), str(lane + 1), lane_font, (248, 248, 246))

    # Finish line & 100m start line
    fx0, fy0 = m_to_px(-r_outer, half_straight)
    fx1, _ = m_to_px(-r_inner, half_straight)
    draw.line([(fx0, fy0), (fx1, fy0)], fill=(250, 250, 248), width=5)
    stx0, sty0 = m_to_px(-r_outer, half_straight - 100.0)
    stx1, _ = m_to_px(-r_inner, half_straight - 100.0)
    draw.line([(stx0, sty0), (stx1, sty0)], fill=(250, 250, 248), width=4)

    # Football Pitch Markings
    white = (245, 247, 244)
    p0x, p0y = m_to_px(-pitch_w * 0.5, pitch_l * 0.5)
    p1x, p1y = m_to_px(pitch_w * 0.5, -pitch_l * 0.5)
    draw.rectangle([p0x, p0y, p1x, p1y], outline=white, width=3)
    _, mid_y = m_to_px(0, 0)
    draw.line([(p0x, mid_y), (p1x, mid_y)], fill=white, width=3)
    cc0x, cc0y = m_to_px(-9.15, 9.15)
    cc1x, cc1y = m_to_px(9.15, -9.15)
    draw.ellipse([cc0x, cc0y, cc1x, cc1y], outline=white, width=3)

    for sign in (1.0, -1.0):
        y_edge = sign * pitch_l * 0.5
        y_pen = y_edge - sign * 16.5
        bx0, by0 = m_to_px(-20.16, max(y_edge, y_pen))
        bx1, by1 = m_to_px(20.16, min(y_edge, y_pen))
        draw.rectangle([bx0, by0, bx1, by1], outline=white, width=3)

        y_goal = y_edge - sign * 5.5
        gx0, gy0 = m_to_px(-9.16, max(y_edge, y_goal))
        gx1, gy1 = m_to_px(9.16, min(y_edge, y_goal))
        draw.rectangle([gx0, gy0, gx1, gy1], outline=white, width=3)

    # Subtle turf & rubber grain overlay
    stad_grain = make_seamless_noise(512, sigma=18.0, blur_radius=0.5).resize((tex_w, tex_h), Image.Resampling.BILINEAR)
    stad_grain_rgb = Image.merge("RGB", (stad_grain, stad_grain, stad_grain))
    stadium = ImageChops.blend(stadium, ImageChops.multiply(stadium, stad_grain_rgb), 0.11)

    # 2. Basketball Court (1024x2048 -> 16m x 30m court apron)
    bb_w, bb_h = 1024, 2048
    bball = Image.new("RGB", (bb_w, bb_h), (48, 110, 78))
    db = ImageDraw.Draw(bball)
    # Playing court 15m x 28m inside 19m x 32m apron
    cx0, cy0 = int(bb_w * 0.105), int(bb_h * 0.075)
    cx1, cy1 = bb_w - cx0, bb_h - cy0
    db.rectangle([cx0, cy0, cx1, cy1], fill=(182, 68, 54), outline=white, width=6)
    db.line([(cx0, bb_h // 2), (cx1, bb_h // 2)], fill=white, width=6)

    cr = int((cx1 - cx0) * 0.12)
    db.ellipse([bb_w // 2 - cr, bb_h // 2 - cr, bb_w // 2 + cr, bb_h // 2 + cr], fill=(44, 94, 138), outline=white, width=6)

    key_w = int((cx1 - cx0) * 0.327)
    key_h = int((cy1 - cy0) * 0.207)
    three_r = int((cx1 - cx0) * 0.44)
    # Top basket & Bottom basket keys + 3pt arcs
    db.rectangle([bb_w // 2 - key_w // 2, cy0, bb_w // 2 + key_w // 2, cy0 + key_h], fill=(44, 94, 138), outline=white, width=6)
    db.arc([bb_w // 2 - three_r, cy0 + 95 - three_r, bb_w // 2 + three_r, cy0 + 95 + three_r], start=12, end=168, fill=white, width=6)

    db.rectangle([bb_w // 2 - key_w // 2, cy1 - key_h, bb_w // 2 + key_w // 2, cy1], fill=(44, 94, 138), outline=white, width=6)
    db.arc([bb_w // 2 - three_r, cy1 - 95 - three_r, bb_w // 2 + three_r, cy1 - 95 + three_r], start=192, end=348, fill=white, width=6)

    # 3. 50m 8-Lane Swimming Pool Mosaic Tile & Water Ripple Normal
    pw, ph = 1024, 2048
    pool = Image.new("RGB", (pw, ph), (62, 174, 216))
    dp = ImageDraw.Draw(pool)
    # Fine mosaic tile grid
    for gx in range(0, pw, 16):
        dp.line([(gx, 0), (gx, ph)], fill=(86, 192, 228), width=1)
    for gy in range(0, ph, 16):
        dp.line([(0, gy), (pw, gy)], fill=(86, 192, 228), width=1)
    # 8 dark-navy FINA lane centerlines with T-marks
    lane_px = pw // 8
    navy = (18, 48, 92)
    for i in range(8):
        lx = int((i + 0.5) * lane_px)
        dp.rectangle([lx - 10, 110, lx + 10, ph - 110], fill=navy)
        dp.rectangle([lx - 34, 110, lx + 34, 128], fill=navy)
        dp.rectangle([lx - 34, ph - 128, lx + 34, ph - 110], fill=navy)
        if i > 0:
            bx = i * lane_px
            dp.line([(bx, 0), (bx, ph)], fill=(224, 246, 255), width=2)

    water_h = make_seamless_noise(512, sigma=36.0, blur_radius=4.2)
    water_normal = height_to_normal_map(water_h, strength=1.8)

    paths = {
        "stadium_track_albedo": "stadium_track_albedo.png",
        "stadium_track_roughness": "stadium_track_roughness.png",
        "basketball_court_albedo": "basketball_court_albedo.png",
        "pool_tile_albedo": "pool_tile_albedo.png",
        "pool_water_normal": "pool_water_normal.png",
    }
    stadium.save(OUTPUT_DIR / paths["stadium_track_albedo"])
    stad_rgh.save(OUTPUT_DIR / paths["stadium_track_roughness"])
    bball.save(OUTPUT_DIR / paths["basketball_court_albedo"])
    pool.save(OUTPUT_DIR / paths["pool_tile_albedo"])
    water_normal.save(OUTPUT_DIR / paths["pool_water_normal"])

    layout_meta = {
        "field_width_m": field_w_m,
        "field_length_m": field_l_m,
        "half_straight_m": half_straight,
        "track_inner_radius_m": r_inner,
        "track_outer_radius_m": r_outer,
    }
    return paths, layout_meta


def bake_campus_signage_and_bakery() -> Dict[str, str]:
    """
    Bake authentic Simplified Chinese signage boards for Chaoyang Experimental School:
    - Main gate lintel plaque (`汕头市潮阳实验学校`)
    - Motto stone (`养德 迪智 励志 创优`) & roof frieze (`育人为本 质量立校`)
    - Gaokao Honor Roll showcase (`高考荣耀喜报宣传栏`)
    - Building & Grade 1/2/3 Canteen plaques (`高一食堂` / `高二食堂` / `高三食堂`)
    - Nostalgic Old-Campus `实校面包房` storefront signboard + warm evening emissive
    """
    # 1. Main Gate Plaque (2048x512)
    gate = Image.new("RGB", (2048, 512), (46, 18, 16))
    dg = ImageDraw.Draw(gate)
    for y in range(512):
        shade = int(42 + 16 * math.sin(math.pi * y / 512))
        dg.line([(0, y), (2048, y)], fill=(shade + 18, int(shade * 0.45), int(shade * 0.42)))
    dg.rectangle([20, 20, 2028, 492], outline=(218, 178, 98), width=8)
    dg.rectangle([36, 36, 2012, 476], outline=(176, 138, 68), width=3)

    f_gate_cn = load_font("serif_bold", 136)
    f_gate_en = load_font("sans_bold", 38)
    draw_tracked_centered_text(
        dg, (80, 70, 1968, 330), "汕头市潮阳实验学校", f_gate_cn,
        fill=(244, 208, 126), tracking=28, shadow_fill=(18, 6, 4), shadow_offset=(4, 5)
    )
    draw_tracked_centered_text(
        dg, (80, 345, 1968, 445), "SHANTOU CHAOYANG EXPERIMENTAL SCHOOL", f_gate_en,
        fill=(226, 196, 138), tracking=4
    )

    # 2. Motto Engraved Stone (`校训石`: 2048x512)
    stone_noise = make_seamless_noise(512, sigma=22.0, blur_radius=0.8).resize((2048, 512), Image.Resampling.BILINEAR)
    sr = stone_noise.point(lambda v: max(180, min(238, int(214 + (v - 128) * 0.25))))
    sg = stone_noise.point(lambda v: max(172, min(230, int(204 + (v - 128) * 0.24))))
    sb = stone_noise.point(lambda v: max(156, min(214, int(188 + (v - 128) * 0.22))))
    motto = Image.merge("RGB", (sr, sg, sb))
    dm = ImageDraw.Draw(motto)
    dm.rectangle([24, 24, 2024, 488], outline=(156, 44, 36), width=6)

    f_motto_main = load_font("serif_bold", 122)
    f_motto_sub = load_font("serif_bold", 44)
    draw_tracked_centered_text(
        dm, (90, 75, 1958, 315), "养德 · 迪智 · 励志 · 创优", f_motto_main,
        fill=(168, 34, 28), tracking=16, shadow_fill=(242, 236, 224), shadow_offset=(2, 2)
    )
    draw_tracked_centered_text(
        dm, (90, 335, 1958, 445), "校风：团结 进取 求实 创新    |    学风：严 爱 实 高", f_motto_sub,
        fill=(92, 42, 36), tracking=4
    )

    # 3. Roof Monumental Slogan (`育人为本 质量立校`: 2048x256)
    roof = Image.new("RGB", (2048, 256), (166, 38, 30))
    dr = ImageDraw.Draw(roof)
    dr.rectangle([10, 10, 2038, 246], outline=(238, 202, 122), width=6)
    f_roof = load_font("serif_bold", 132)
    draw_tracked_centered_text(
        dr, (40, 20, 2008, 236), "育人为本   质量立校", f_roof,
        fill=(252, 232, 168), tracking=22, shadow_fill=(88, 16, 12), shadow_offset=(3, 4)
    )

    # 4. Gaokao Honor Roll Display Showcase (`高考荣耀喜报宣传栏`: 2048x1024)
    honor = Image.new("RGB", (2048, 1024), (248, 242, 230))
    dh = ImageDraw.Draw(honor)
    # Festive crimson header banner
    dh.rectangle([0, 0, 2048, 210], fill=(168, 32, 26))
    dh.line([(0, 210), (2048, 210)], fill=(228, 186, 98), width=10)
    f_h_title = load_font("serif_bold", 72)
    f_h_sub = load_font("sans_bold", 32)
    draw_tracked_centered_text(
        dh, (60, 24, 1988, 132), "汕头市潮阳实验学校 · 办学成果与高考荣耀榜", f_h_title,
        fill=(250, 224, 148), tracking=8, shadow_fill=(82, 12, 10)
    )
    draw_tracked_centered_text(
        dh, (60, 138, 1988, 196), "全国教育系统先进集体  ·  广东省一级学校  ·  广东省国家级示范性普通高中", f_h_sub,
        fill=(252, 242, 222), tracking=2
    )

    # Three structured honor cards inside showcase
    cards = [
        (
            "顶尖名校共育基地",
            "清华北大优质生源基地",
            [
                "· 清华大学“大学中学衔接培养基地”",
                "· 北京大学“博雅人才共育基地”",
                "· 多所双一流名校“强基计划”推荐校",
                "· 竞赛与拔尖创新人才贯通培养体系",
            ],
        ),
        (
            "高考辉煌 · 领跑粤东",
            "清北硕果与高优突破",
            [
                "· 历届累计为清华北大输送学子 250+ 人",
                "· 6 人勇夺全省总分第一，26 人获市第一",
                "· 特控（一本）上线连续多年突破 2000 大关",
                "· 本科率稳居汕头市及粤东地区前列",
            ],
        ),
        (
            "十二年一贯 · 全面育人",
            "日清日新 · 深耕奋进",
            [
                "· 创办于 2000 年，校园集体个人奖逾 16000 项",
                "· 潮汕星河奖获奖人数连年领跑潮汕三市",
                "· 中央空调寄宿公寓、分区营养食堂与校办农场",
                "· 培养兼具创新精神与家国情怀的高素质人才",
            ],
        ),
    ]
    f_card_tag = load_font("sans_bold", 29)
    f_card_head = load_font("serif_bold", 42)
    f_card_item = load_font("sans_reg", 24)

    margin_x = 56
    gap = 40
    card_w = (2048 - margin_x * 2 - gap * 2) // 3
    for idx, (tag, head, bullets) in enumerate(cards):
        cx0 = margin_x + idx * (card_w + gap)
        cy0 = 256
        cx1 = cx0 + card_w
        cy1 = 964
        dh.rounded_rectangle([cx0, cy0, cx1, cy1], radius=20, fill=(255, 252, 246), outline=(208, 168, 96), width=4)
        dh.rounded_rectangle([cx0, cy0, cx1, cy0 + 84], radius=20, fill=(182, 42, 34))
        dh.rectangle([cx0, cy0 + 54, cx1, cy0 + 84], fill=(182, 42, 34))
        draw_tracked_centered_text(dh, (cx0 + 16, cy0 + 14, cx1 - 16, cy0 + 72), tag, f_card_tag, fill=(252, 232, 174), tracking=3)
        draw_tracked_centered_text(dh, (cx0 + 20, cy0 + 112, cx1 - 20, cy0 + 186), head, f_card_head, fill=(142, 28, 22), tracking=2)
        dh.line([(cx0 + 36, cy0 + 204), (cx1 - 36, cy0 + 204)], fill=(224, 196, 142), width=3)

        for b_i, line in enumerate(bullets):
            ly = cy0 + 246 + b_i * 108
            dh.text((cx0 + 30, ly), line, font=f_card_item, fill=(44, 38, 36))

    # 5. Multi-Building & Grade 1/2/3 Canteen Architectural Plaques Atlas (2048x768, 3 cols x 3 rows)
    plaques = Image.new("RGB", (2048, 768), (38, 34, 32))
    dp = ImageDraw.Draw(plaques)
    plaque_labels = [
        ("行政图书综合楼", (152, 34, 28), (248, 222, 148)),
        ("高中部 · 笃行教学楼", (152, 34, 28), (248, 222, 148)),
        ("科学实验楼 · 格物楼", (152, 34, 28), (248, 222, 148)),
        ("高 一 食 堂", (42, 76, 62), (248, 236, 196)),
        ("高 二 食 堂", (148, 56, 32), (252, 236, 188)),
        ("高 三 食 堂", (156, 32, 28), (252, 226, 148)),
        ("小学部 · 启智书院", (176, 62, 42), (255, 244, 214)),
        ("高中部学生公寓", (52, 66, 86), (244, 234, 208)),
        ("综合体育馆 · 游泳馆", (36, 84, 112), (242, 248, 255)),
    ]
    pw_cell = 2048 // 3
    ph_cell = 768 // 3
    f_plaque = load_font("serif_bold", 54)
    for idx, (label, bg_col, fg_col) in enumerate(plaque_labels):
        c = idx % 3
        r = idx // 3
        x0, y0 = c * pw_cell + 12, r * ph_cell + 12
        x1, y1 = (c + 1) * pw_cell - 12, (r + 1) * ph_cell - 12
        dp.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=bg_col, outline=(222, 186, 112), width=6)
        dp.rounded_rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], radius=10, outline=(222, 186, 112), width=2)
        draw_tracked_centered_text(dp, (x0 + 24, y0 + 20, x1 - 24, y1 - 20), label, f_plaque, fill=fg_col, tracking=4, shadow_fill=(18, 12, 10))

    # 6. Nostalgic Old-Campus `实校面包房` Storefront Sign & Display Window (1024x512 + Emissive)
    bakery = Image.new("RGB", (1024, 512), (86, 48, 28))
    bakery_em = Image.new("RGB", (1024, 512), (0, 0, 0))
    dbk = ImageDraw.Draw(bakery)
    dbe = ImageDraw.Draw(bakery_em)

    # Top half (y: 0..230): Warm wooden & brass fascia signboard
    dbk.rectangle([14, 14, 1010, 224], fill=(116, 58, 30), outline=(238, 194, 108), width=7)
    dbe.rectangle([24, 24, 1000, 214], fill=(145, 102, 46))
    f_bk_main = load_font("serif_bold", 82)
    f_bk_sub = load_font("sans_bold", 22)
    draw_tracked_centered_text(
        dbk, (40, 26, 984, 148), "实 校 面 包 房", f_bk_main,
        fill=(255, 232, 168), tracking=12, shadow_fill=(48, 20, 8), shadow_offset=(3, 4)
    )
    draw_tracked_centered_text(
        dbe, (40, 26, 984, 148), "实 校 面 包 房", f_bk_main,
        fill=(255, 228, 156), tracking=12
    )
    draw_tracked_centered_text(
        dbk, (46, 154, 978, 210), "CHAOSHI CAMPUS BAKERY · 老校区现烘水包 · 鲜奶吐司 · 课间甜点", f_bk_sub,
        fill=(246, 214, 152), tracking=1
    )

    # Bottom half (y: 244..498): Warm lit bakery glass showcase window with golden pastries
    dbk.rectangle([20, 244, 1004, 496], fill=(252, 226, 172), outline=(92, 52, 30), width=10)
    dbe.rectangle([30, 254, 994, 486], fill=(255, 214, 138))
    # Shelves & stylized golden bread loaves inside window
    for shelf_y in (356, 442):
        dbk.line([(36, shelf_y), (988, shelf_y)], fill=(138, 86, 44), width=6)
        for bx in range(68, 940, 112):
            dbk.pieslice([bx, shelf_y - 46, bx + 78, shelf_y + 22], start=180, end=360, fill=(214, 138, 52), outline=(156, 88, 28), width=2)
            dbe.pieslice([bx, shelf_y - 46, bx + 78, shelf_y + 22], start=180, end=360, fill=(185, 118, 44))
    # Vertical window mullions
    for mx in (346, 678):
        dbk.line([(mx, 244), (mx, 496)], fill=(92, 52, 30), width=10)
        dbe.line([(mx, 244), (mx, 496)], fill=(12, 10, 8), width=10)

    paths = {
        "sign_main_gate": "sign_main_gate.png",
        "sign_motto_stone": "sign_motto_stone.png",
        "sign_roof_slogan": "sign_roof_slogan.png",
        "sign_honor_roll": "sign_honor_roll.png",
        "sign_campus_plaques": "sign_campus_plaques.png",
        "sign_bakery_storefront": "sign_bakery_storefront.png",
        "sign_bakery_emissive": "sign_bakery_emissive.png",
    }
    gate.save(OUTPUT_DIR / paths["sign_main_gate"])
    motto.save(OUTPUT_DIR / paths["sign_motto_stone"])
    roof.save(OUTPUT_DIR / paths["sign_roof_slogan"])
    honor.save(OUTPUT_DIR / paths["sign_honor_roll"])
    plaques.save(OUTPUT_DIR / paths["sign_campus_plaques"])
    bakery.save(OUTPUT_DIR / paths["sign_bakery_storefront"])
    bakery_em.save(OUTPUT_DIR / paths["sign_bakery_emissive"])
    return paths


def bake_standard_classroom_assets() -> Dict[str, str]:
    """
    Bake Grade-12 Chaoshi Standard Multimedia Classroom (`高三标准教室`) textures:
    - 3-panel green chalkboard + central glowing LCD electronic whiteboard (`classroom_front_board.png` + emissive)
    - National flag + motivational Gaokao banners (`拼搏百天，圆梦清北` / `日清日新，深耕奋进`)
    - High-school textbook & Gaokao review workbook cover/spine UV atlas (`classroom_books_atlas.png`)
    """
    # 1. Teaching Front Board: Left Chalkboard + Center Electronic Smartboard + Right Chalkboard (2048x680)
    bw, bh = 2048, 680
    board = Image.new("RGB", (bw, bh), (34, 68, 54))
    board_em = Image.new("RGB", (bw, bh), (0, 0, 0))
    db = ImageDraw.Draw(board)
    de = ImageDraw.Draw(board_em)

    # Brushed aluminum frame border
    db.rectangle([0, 0, bw - 1, bh - 1], outline=(186, 192, 196), width=14)
    db.line([(620, 14), (620, bh - 14)], fill=(172, 178, 182), width=10)
    db.line([(1428, 14), (1428, bh - 14)], fill=(172, 178, 182), width=10)

    # Left chalkboard notes
    f_chalk_h = load_font("serif_bold", 38)
    f_chalk_b = load_font("sans_reg", 26)
    chalk_white = (232, 240, 234)
    chalk_yellow = (248, 226, 142)

    db.text((46, 44), "【高三日清计划 · 物理专题】", font=f_chalk_h, fill=chalk_yellow)
    left_lines = [
        "1. 动量守恒与电磁感应综合：",
        "   E = BLv ,   I = E / (R + r)",
        "   F_安 = B²L²v / (R + r)",
        "2. 动量定理微元累加：",
        "   -B · I · L · Δt = m·v' - m·v0",
        "   q = I · Δt = ΔΦ / (R + r)",
        "★ 审题严谨 · 步骤规范 · 颗粒归仓",
    ]
    for idx, line in enumerate(left_lines):
        col = chalk_yellow if idx == len(left_lines) - 1 else chalk_white
        db.text((52, 118 + idx * 68), line, font=f_chalk_b, fill=col)

    # Center Interactive Electronic Smartboard (`多媒体电子白板`: x = 632..1416)
    sx0, sy0, sx1, sy1 = 636, 26, 1412, bh - 26
    db.rounded_rectangle([sx0, sy0, sx1, sy1], radius=12, fill=(24, 28, 34), outline=(72, 78, 88), width=8)
    # Glowing LCD display area
    lx0, ly0, lx1, ly1 = sx0 + 22, sy0 + 22, sx1 - 22, sy1 - 34
    db.rectangle([lx0, ly0, lx1, ly1], fill=(244, 248, 255))
    de.rectangle([lx0, ly0, lx1, ly1], fill=(212, 226, 248))

    # Smartboard slide header
    db.rectangle([lx0, ly0, lx1, ly0 + 74], fill=(158, 36, 30))
    de.rectangle([lx0, ly0, lx1, ly0 + 74], fill=(142, 32, 26))
    f_sb_head = load_font("sans_bold", 28)
    f_sb_body = load_font("sans_bold", 23)
    draw_tracked_centered_text(
        db, (lx0 + 12, ly0 + 10, lx1 - 12, ly0 + 64),
        "专题突破：圆锥曲线定点定值与导数压轴综合", f_sb_head, fill=(255, 248, 236), tracking=2
    )
    draw_tracked_centered_text(
        de, (lx0 + 12, ly0 + 10, lx1 - 12, ly0 + 64),
        "专题突破：圆锥曲线定点定值与导数压轴综合", f_sb_head, fill=(235, 222, 198), tracking=2
    )

    # Coordinate axes & ellipse + tangent line diagram on smartboard
    ox, oy = lx0 + 230, ly0 + 310
    for target in (db, de):
        axis_col = (54, 66, 86)
        target.line([(ox - 180, oy), (ox + 190, oy)], fill=axis_col, width=3)
        target.line([(ox, oy + 165), (ox, oy - 185)], fill=axis_col, width=3)
        target.ellipse([ox - 140, oy - 95, ox + 140, oy + 95], outline=(32, 96, 188), width=4)
        target.line([(ox - 155, oy - 130), (ox + 175, oy + 65)], fill=(196, 48, 38), width=4)

    slide_notes = [
        "核心思路：",
        "① 设线不设点：x = my + t",
        "② 联立消元求韦达定理",
        "③ 齐次化处理斜率之和/积",
        "④ 极值点偏移构造对称函数",
    ]
    for idx, note in enumerate(slide_notes):
        ny = ly0 + 124 + idx * 66
        db.text((ox + 205, ny), note, font=f_sb_body, fill=(28, 38, 56))
        de.text((ox + 205, ny), note, font=f_sb_body, fill=(36, 48, 68))

    # Right chalkboard: Gaokao countdown & schedule
    db.text((1468, 44), "【距高考冲刺倒计时】", font=f_chalk_h, fill=chalk_yellow)
    f_count = load_font("serif_bold", 104)
    draw_tracked_centered_text(db, (1500, 110, 1880, 250), "100", f_count, fill=(252, 98, 82), tracking=6)
    db.text((1885, 168), "天", font=f_chalk_h, fill=chalk_white)
    right_lines = [
        "今日晚自习安排：",
        "· 19:00-20:20  理综/文综限时训",
        "· 20:35-21:40  错题日清与答疑",
        "· 21:50-22:30  英语词汇与回归教材",
        "“把每一次练习当成高考！”",
    ]
    for idx, line in enumerate(right_lines):
        col = chalk_yellow if idx == len(right_lines) - 1 else chalk_white
        db.text((1468, 282 + idx * 68), line, font=f_chalk_b, fill=col)

    # 2. Classroom Flag & Motivational Banners Atlas (2048x512)
    # Top half (y: 0..255): Front wall red banner `拼搏百天，圆梦清北` + Five-star Red Flag
    # Bottom half (y: 256..511): Rear wall red banner `日清日新，深耕奋进  ·  严 爱 实 高`
    banners = Image.new("RGB", (2048, 512), (178, 28, 24))
    dbn = ImageDraw.Draw(banners)
    dbn.rectangle([12, 12, 1520, 244], fill=(184, 26, 22), outline=(244, 206, 118), width=5)
    f_ban = load_font("serif_bold", 104)
    draw_tracked_centered_text(
        dbn, (30, 24, 1500, 232), "拼搏百天，圆梦清北", f_ban,
        fill=(252, 228, 132), tracking=14, shadow_fill=(96, 10, 8), shadow_offset=(3, 4)
    )

    # Five-Star Red Flag quadrant (x: 1548..2036, y: 12..244 -> 488x232 ~ 3:2 flag)
    fx0, fy0, fx1, fy1 = 1548, 12, 2036, 244
    dbn.rectangle([fx0, fy0, fx1, fy1], fill=(222, 41, 16))

    def draw_star(cx: float, cy: float, r_outer: float, angle_deg: float = -90.0) -> None:
        pts = []
        r_in = r_outer * 0.382
        for i in range(10):
            ang = math.radians(angle_deg + i * 36.0)
            rad = r_outer if (i % 2 == 0) else r_in
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        dbn.polygon(pts, fill=(255, 222, 0))

    draw_star(fx0 + 78, fy0 + 68, 34.0)
    for sx, sy, ang in ((142, 28, -55), (164, 52, -30), (164, 88, 0), (142, 112, -25)):
        draw_star(fx0 + sx, fy0 + sy, 12.0, ang)

    # Bottom half rear banner
    dbn.rectangle([12, 268, 2036, 500], fill=(176, 26, 22), outline=(244, 206, 118), width=5)
    f_ban_rear = load_font("serif_bold", 96)
    draw_tracked_centered_text(
        dbn, (40, 280, 2008, 488), "日清日新，深耕奋进  ·  严 爱 实 高", f_ban_rear,
        fill=(252, 228, 132), tracking=10, shadow_fill=(96, 10, 8), shadow_offset=(3, 4)
    )

    # 3. High-School Textbooks, Gaokao Workbooks & Exam Paper Stack Atlas (1024x1024, 4x2 grid)
    books = Image.new("RGB", (1024, 1024), (242, 238, 230))
    dbk = ImageDraw.Draw(books)
    book_specs = [
        ("五年高考三年模拟", "高考数学 · 理数/新高考", (104, 52, 138), (252, 224, 112)),
        ("五年高考三年模拟", "高考物理 · 压轴突破", (212, 98, 34), (255, 248, 232)),
        ("普通高中教科书", "语 文 · 选择性必修", (158, 44, 38), (248, 236, 212)),
        ("普通高中教科书", "英 语 · 词汇与阅读", (36, 92, 146), (244, 248, 255)),
        ("潮阳实验学校校本讲义", "高三一轮总复习 · 化学", (42, 118, 88), (246, 252, 244)),
        ("潮阳实验学校校本讲义", "高三二轮专题 · 生物/历史", (138, 76, 46), (252, 244, 228)),
        ("汕头市高三模拟试卷", "数学综合测试卷  145分", (248, 246, 240), (196, 32, 26)),
        ("高考真题分类汇编", "理综 / 文综 满分规范卷", (244, 242, 236), (36, 54, 82)),
    ]
    f_bk_t = load_font("sans_bold", 24)
    f_bk_s = load_font("serif_bold", 22)
    cw, ch = 1024 // 4, 1024 // 2
    for idx, (top_lbl, sub_lbl, bg, fg) in enumerate(book_specs):
        c = idx % 4
        r = idx // 4
        x0, y0 = c * cw + 8, r * ch + 8
        x1, y1 = (c + 1) * cw - 8, (r + 1) * ch - 8
        dbk.rectangle([x0, y0, x1, y1], fill=bg, outline=(180, 174, 166), width=3)
        dbk.rectangle([x0 + 12, y0 + 24, x1 - 12, y0 + 96], fill=(255, 255, 255, 30) if bg[0] < 200 else (228, 52, 42))
        hdr_col = fg if bg[0] < 200 else (255, 248, 238)
        draw_tracked_centered_text(dbk, (x0 + 14, y0 + 32, x1 - 14, y0 + 88), top_lbl, f_bk_t, fill=hdr_col)
        draw_tracked_centered_text(dbk, (x0 + 14, y0 + 140, x1 - 14, y0 + 220), sub_lbl, f_bk_s, fill=fg)
        # Decorative ruled lines or spine bands for realism
        for ly in range(y0 + 260, y1 - 36, 28):
            line_col = (198, 194, 186) if bg[0] > 200 else (min(255, bg[0] + 35), min(255, bg[1] + 35), min(255, bg[2] + 35))
            dbk.line([(x0 + 24, ly), (x1 - 24, ly)], fill=line_col, width=3)

    paths = {
        "classroom_front_board": "classroom_front_board.png",
        "classroom_front_emissive": "classroom_front_emissive.png",
        "classroom_banners": "classroom_banners.png",
        "classroom_books_atlas": "classroom_books_atlas.png",
    }
    board.save(OUTPUT_DIR / paths["classroom_front_board"])
    board_em.save(OUTPUT_DIR / paths["classroom_front_emissive"])
    banners.save(OUTPUT_DIR / paths["classroom_banners"])
    books.save(OUTPUT_DIR / paths["classroom_books_atlas"])
    return paths


def generate_all_textures() -> Path:
    """Run deterministic bake for all campus & classroom PBR textures and write manifest.json."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(200008)  # Chaoyang Experimental School founded Aug 2000

    textures: Dict[str, str] = {}

    # 1. Chaoshi Signature Red & Warm-Ivory Exterior Split-Tile PBR Sets
    textures.update(
        bake_ceramic_tile_pbr(
            prefix="red_tile",
            base_rgb=(174, 54, 44),
            mortar_rgb=(216, 210, 202),
            cols=8,
            rows=18,
            color_jitter=13,
            tile_roughness=86,
            mortar_roughness=218,
            rng=rng,
        )
    )
    textures.update(
        bake_ceramic_tile_pbr(
            prefix="ivory_tile",
            base_rgb=(241, 235, 224),
            mortar_rgb=(202, 196, 186),
            cols=8,
            rows=16,
            color_jitter=7,
            tile_roughness=94,
            mortar_roughness=212,
            rng=rng,
        )
    )

    # 2. Granite Plaza & Asphalt Road
    textures.update(bake_granite_and_asphalt_pbr())

    # 3. Daytime Glass & Night Self-Study Window Emissive Atlas
    textures.update(bake_window_atlas(rng))

    # 4. 400m Stadium, Basketball Court & 50m Swimming Pool
    sports_paths, stadium_layout = bake_sports_and_pool_surfaces()
    textures.update(sports_paths)

    # 5. Chinese Cultural Signage & Nostalgic Bakery Storefront
    textures.update(bake_campus_signage_and_bakery())

    # 6. Grade-12 Standard Multimedia Classroom Assets
    textures.update(bake_standard_classroom_assets())

    manifest = {
        "school": "汕头市潮阳实验学校（老校区本部）",
        "texture_dir": str(OUTPUT_DIR),
        "count": len(textures),
        "textures": textures,
        "stadium_layout": stadium_layout,
    }
    manifest_path = OUTPUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest_path


def verify_textures(manifest_path: Path) -> None:
    """Assert every baked texture exists, is non-degenerate, and report dimensions."""
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest missing: {manifest_path}")

    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    tex_map: Dict[str, str] = data["textures"]
    if len(tex_map) < 20:
        raise AssertionError(f"Expected >= 20 PBR textures, got {len(tex_map)}")

    print(f"[verify] Checking {len(tex_map)} baked PBR & signage textures in {OUTPUT_DIR}:")
    for key, rel_name in sorted(tex_map.items()):
        fpath = OUTPUT_DIR / rel_name
        if not fpath.exists() or fpath.stat().st_size < 1024:
            raise AssertionError(f"Texture {key} ({fpath}) missing or suspiciously small")
        with Image.open(fpath) as img:
            extrema = img.getextrema()
            # Ensure image is not completely blank/flat
            if isinstance(extrema[0], tuple):
                span = max(hi - lo for lo, hi in extrema)
            else:
                span = extrema[1] - extrema[0]
            if span < 8:
                raise AssertionError(f"Texture {key} appears flat/blank (extrema={extrema})")
            if key.endswith("_normal"):
                rx, gy, _ = extrema
                if rx[0] >= 120 or rx[1] <= 136 or gy[0] >= 120 or gy[1] <= 136:
                    raise AssertionError(f"Normal map {key} lacks symmetric XY slope gradients: {extrema}")
            print(f"  OK  {key:<26} -> {rel_name:<30} {img.size[0]}x{img.size[1]} ({img.mode}, {fpath.stat().st_size // 1024} KB)")

    print("[verify] All Chaoshi PBR textures & Simplified Chinese signage boards verified successfully.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Bake Chaoshi PBR textures and Chinese signage.")
    parser.add_argument("--verify", action="store_true", help="Verify generated textures after baking.")
    args = parser.parse_args()

    manifest_path = generate_all_textures()
    print(f"[bake] Generated texture manifest at {manifest_path}")
    if args.verify:
        verify_textures(manifest_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
