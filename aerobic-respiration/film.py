from PIL import Image, ImageDraw, ImageFont
from math import *
from functools import lru_cache
import numpy as np, json, wave, subprocess, sys, re, os
from pathlib import Path

F = int(os.getenv("FPS", "15"))
lines = Path("script.txt").read_text().splitlines()
notes = """O₂   →   H₂O
6 C   ·   12 对电子   ·   能量
ADP  +  Pi   ⇌   ATP
葡萄糖   →   葡萄糖-6-磷酸
果糖-6-磷酸   →   果糖-1,6-二磷酸
二羟丙酮磷酸   ⇌   甘油醛-3-磷酸
2 NAD⁺   →   2 NADH
2 × 2 ATP   ·   底物水平磷酸化
净得 2 ATP   +   2 NADH   +   2 丙酮酸
细胞质基质   →   线粒体基质
2 丙酮酸   →   2 乙酰辅酶 A   +   2 CO₂
草酰乙酸  +  乙酰基   →   柠檬酸
异柠檬酸   →   α-酮戊二酸  +  CO₂
α-酮戊二酸   →   琥珀酰辅酶 A  +  CO₂
琥珀酸   →   延胡索酸   →   苹果酸   →   草酰乙酸
金色标记   /   新进入的两个碳
6 CO₂   ·   8 NADH   ·   2 FADH₂   ·   2 ATP 当量
NADH   →   NAD⁺  +  H⁺  +  2 e⁻
Ⅰ 或 Ⅱ   →   Q   →   Ⅲ   →   Cyt c   →   Ⅳ
O₂  +  4 e⁻  +  4 H⁺   →   2 H₂O
Ⅰ  泵出 4 H⁺      Ⅲ  泵出 4 H⁺      Ⅳ  泵出 2 H⁺
质子动力势   /   浓度差与电势差
ADP  +  Pi   →   ATP
NADH ≈ 2.5 ATP      FADH₂ ≈ 1.5 ATP
苹果酸–天冬氨酸穿梭    /    甘油-3-磷酸穿梭
4   +   26～28   ≈   30～32 ATP
丙酮酸  +  NADH  +  H⁺   →   乳酸  +  NAD⁺
C₆H₁₂O₆  +  6 O₂   →   6 CO₂  +  6 H₂O""".splitlines()
A = "#64e8d4"
B = "#ffc574"
W = "#edfaf9"
M = "#94b5c9"
R = "#ff897e"


@lru_cache(None)
def font(n):
    return ImageFont.truetype(
        os.getenv("FONT", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        n,
        index=int(os.getenv("INDEX", "2")),
    )


def label(x, y, s, n=25, c=W, anchor="mm"):
    if any(a in s for a in "₆₂⁺⁻₁₁⇌"):
        chunks = re.findall(r"[₆₂⁺⁻₁⇌]+|[^₆₂⁺⁻₁⇌]+", s)
        fs = [
            (
                ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", n)
                if a[0] in "₆₂⁺⁻₁⇌"
                else font(n)
            )
            for a in chunks
        ]
        x -= sum(f.getlength(a) for f, a in zip(fs, chunks)) / 2
        for f, a in zip(fs, chunks):
            d.text((x, y), a, font=f, fill=c, anchor="lm")
            x += f.getlength(a)
    else:
        d.text((x, y), s, font=font(n), fill=c, anchor=anchor)


def dot(x, y, r, c):
    d.ellipse((x - r, y - r, x + r, y + r), fill=c)


def edge(a, b, c=M, w=3):
    d.line([a, b], fill=c, width=w)


def polar(x, y, a, r):
    return x + r * cos(a), y + r * sin(a)


def flow(a, b, p, c=B, r=7):
    dot(*(u + (v - u) * (p % 1) for u, v in zip(a, b)), r, c)


@lru_cache(None)
def ball(c, r):
    from PIL.ImageColor import getrgb

    y, x = np.mgrid[-1 : 1 : complex(2 * r + 1), -1 : 1 : complex(2 * r + 1)]
    z = np.sqrt(np.maximum(0, 1 - x * x - y * y))
    light = np.clip(0.29 + 0.53 * z - 0.21 * x - 0.29 * y, 0, 1)
    rgb = (
        light[..., None] * getrgb(c)
        + 105 * np.exp(-18 * ((x + 0.32) ** 2 + (y + 0.4) ** 2))[..., None]
    )
    return Image.fromarray(np.dstack([rgb.clip(0, 255), 255 * (z > 0)]).astype("uint8"))


def orb(x, y, c=A, r=24):
    b = ball(c, r)
    im.paste(b, (round(x - r), round(y - r)), b)


y, x = np.mgrid[:720, :1280]
bg = Image.fromarray(
    (
        np.array([5, 13, 28])
        + np.exp(-((x - 645) ** 2 / 310000 + (y - 306) ** 2 / 65000))[..., None]
        * [9, 40, 49]
    ).astype("uint8")
)


def base(i):
    global im, d
    im = bg.copy()
    d = ImageDraw.Draw(im)
    k = int(lines[i][0])
    label(
        65,
        49,
        [
            "序章    /    细胞有氧呼吸",
            "01    /    糖酵解",
            "02    /    丙酮酸氧化与柠檬酸循环",
            "03    /    电子传递与氧化磷酸化",
            "尾声    /    能量收支",
        ][k],
        21,
        A,
        "lm",
    )
    label(1215, 49, "CELLULAR RESPIRATION    /    %02d" % (i + 1), 18, M, "rm")
    edge((65, 78), (1215, 78), "#234153", 2)
    label(640, 123, lines[i].split("|")[0][2:], 42)
    label(640, 530, notes[i], 29, B)
    if 17 <= i <= 23 or i == 26:
        for xx in range(65, 1220, 19):
            for sign in [-1, 1]:
                dot(xx, 317 + sign * 29, 8, "#417486")
                edge((xx, 317 + sign * 21), (xx + 4, 317 + sign * 4), "#345567", 4)
        for xx, s in zip([206, 365, 590, 805], ["Ⅰ", "Ⅱ", "Ⅲ", "Ⅳ"]):
            d.rounded_rectangle((xx - 44, 255, xx + 44, 379), 30, "#165467", A, 2)
            label(xx, 316, s, 30)
        label(72, 192, "膜间隙   +", 20, M, "lm")
        label(72, 460, "基质   −", 20, M, "lm")
        edge((1050, 303), (1050, 423), M, 15)
        d.rounded_rectangle((996, 270, 1104, 358), 25, "#987039", B, 3)
        label(1160, 420, "ATP 合酶", 20, B)
    return im


def scene(i, t, p):
    for j in range(44):
        dot(
            (j * 137 + t * (3 + j % 5)) % 1280,
            171 + (j * 91) % 319 + 8 * sin(j + t),
            1 + j % 3,
            "#225061",
        )
    if i in (0, 1, 9, 27):
        for r, c in [(148, "#337887"), (142, "#0c2439"), (130, A), (125, "#103c50")]:
            d.ellipse((640 - r * 2.45, 320 - r, 640 + r * 2.45, 320 + r), fill=c)
        for j in range(-3, 4):
            xx = 640 + j * 75
            h = 120 * sqrt(1 - (j / 4.1) ** 2)
            s = (-1) ** j
            pts = [
                (xx - 23, 320 + s * h),
                (xx - 11, 320 - s * h * 0.53),
                (xx + 11, 320 - s * h * 0.53),
                (xx + 23, 320 + s * h),
            ]
            d.line(pts, A, 7, joint="curve")
        for j in range(25):
            a = j * 2.4 + t * 0.18
            orb(
                *(640 + cos(a) * (360 + j * 4), 320 + sin(a) * (154 + j % 5 * 4)),
                B if j % 3 else A,
                6,
            )
        label(105, 317, "线粒体", 28)
        edge((165, 317), (275, 317))
        if i == 9:
            for j in range(3):
                orb(1120 - 450 * min(1, p * 2) + 23 * j, 330, B, 13)
    elif i == 2 or i in (24, 25):
        for j, (a, b) in enumerate(
            [("ADP", "二磷酸腺苷"), ("＋ Pi", "无机磷酸"), ("ATP", "三磷酸腺苷")]
            if i == 2
            else (
                [("2", "糖酵解"), ("2", "循环"), ("26–28", "氧化磷酸化")]
                if i == 25
                else [("2", "胞质 NADH"), ("≈ 5", "经复合体 Ⅰ"), ("≈ 3", "经泛醌")]
            )
        ):
            xx = 315 + j * 325
            d.arc(
                (xx - 105, 214, xx + 105, 424),
                -90,
                -90 + 359 * min(1, max(0.01, p * 4 - j * 0.65)),
                [A, M, B][j],
                6,
            )
            label(xx, 310, a, 50)
            label(xx, 369, b, 20, M)
            if j < 2:
                label(
                    xx + 161, 317, ("→" if i == 2 else "+" if i == 25 else "/"), 33, B
                )
    elif i <= 10:
        for j in range(6):
            row = j // 3
            col = j % 3
            q = min(1, max(0, (p - 0.12) * 2)) if i == 5 else float(i > 5)
            xx = 640 + (j - 2.5) * 78 * (1 - q) + (col - 1) * 86 * q
            yy = 319 + (-1) ** j * 16 + (row - 0.5) * 144 * q + 5 * sin(t * 2 + j)
            if i == 10 and col == 2:
                xx += 240 * min(1, p * 3)
                label(xx, yy - 53, "CO₂", 22, R)
            if j and (col or q < 0.45) and not (i == 10 and col == 2):
                edge(last, (xx, yy), M, 9)
            orb(xx, yy, R if i == 10 and col == 2 else A, 32)
            label(xx, yy, "C", 21)
            last = xx, yy
            if i < 5 and (j == 5 or i == 4 and j == 0):
                dx = 85 if j else -85
                edge((xx + dx * 0.4, yy), (xx + dx, yy), B, 4)
                orb(xx + dx, yy, B)
                label(xx + dx, yy, "P")
        if i >= 6:
            for yy in (247, 391):
                label(
                    318,
                    yy,
                    {6: "NADH", 7: "2 ATP", 8: "丙酮酸", 10: "乙酰基"}[i],
                    26,
                    B,
                )
                flow((500, yy), (392, yy), t * 0.6)
    elif i <= 16:
        names = [
            "草酰乙酸",
            "柠檬酸",
            "异柠檬酸",
            "α-酮戊二酸",
            "琥珀酰辅酶 A",
            "琥珀酸",
            "延胡索酸",
            "苹果酸",
        ]
        d.ellipse((391, 202, 889, 446), outline="#448591", width=4)
        a = (
            [0, 2, 3, 5, 0, 0][i - 11] + p * [2, 1, 2, 3, 8, 16][i - 11]
        ) * pi / 4 - pi / 2
        for j, s in enumerate(names):
            b = j * pi / 4 - pi / 2
            xx = 640 + 249 * cos(b)
            yy = 324 + 122 * sin(b)
            dot(xx, yy, 9, A)
            label(xx + 112 * cos(b), yy + 30 * sin(b), s, 21, W)
        orb(640 + 249 * cos(a), 324 + 122 * sin(a), B, 16)
        n = [4, 6, 6, 5, 4, 4, 4, 4][int((a + pi / 2) * 4 / pi + 0.5) % 8]
        for j in range(n):
            orb(
                640 + (j - (n - 1) / 2) * 36,
                312,
                B if j < 2 and (n > 4 or i != 11) else A,
                17,
            )
        label(640, 365, str(n) + " C", 23)
    else:
        speed = t if i != 26 else min(t, 2)
        for j in range(24):
            xx = 220 + j * 41 + 9 * sin(t + j)
            yy = 196 + j % 3 * 15 + 6 * cos(t + j)
            if i == 26:
                yy += 195 * min(1, p * 2) * (j % 2)
            orb(xx, yy, B, 10)
        for xx in [206, 590, 805]:
            for j in range(2):
                flow((xx - 29, 393), (xx - 29, 227), speed * 0.6 + j * 0.5, B)
        for j in range(3):
            flow((1050, 221), (1050, 382), speed * 0.6 + j / 3, B)
            a = speed * 2 + j * tau / 3
            orb(*polar(1050, 420, a, 34), A, 27)
        orb(1050, 420, B, 15)
        route = [
            (365 if i == 18 and p < 0.5 else 206, 380),
            (462, 316),
            (590, 306),
            (699, 250),
            (805, 302),
            (867, 397),
        ]
        for u, v in zip(route, route[1:]):
            edge(u, v, "#5c9fc3", 3)
        for j in range(5):
            flow(route[j], route[j + 1], speed * 0.8, "#bceeff", 8)
        label(465, 278, "Q", 22)
        label(696, 224, "Cyt c", 17)
        label(810, 438, "缺氧  ×" if i == 26 else "O₂  →  H₂O", 25, R)
        label(
            365 if i == 18 and p < 0.5 else 206,
            447,
            "FADH₂" if i == 18 and p < 0.5 else "NADH",
            22,
            A,
        )


def stamp(t):
    m, s = divmod(round(t * 1000), 60000)
    return f"00:{m:02}:{s//1000:02},{s%1000:03}"


def pixels(frame):
    if not os.getenv("GLOW"):
        return frame.tobytes()
    import torch
    import torch.nn.functional as nn

    if not torch.cuda.is_available():
        return frame.tobytes()
    rgb = torch.from_numpy(np.array(frame)).cuda().float().permute(2, 0, 1)[None]
    highlights = (rgb - 140).relu()
    small = nn.avg_pool2d(highlights, 8)
    halo = nn.interpolate(
        nn.avg_pool2d(small, 5, 1, 2),
        size=(720, 1280),
        mode="bilinear",
        align_corners=False,
    )
    return (
        (rgb + halo * 0.42)
        .clamp(0, 255)
        .byte()[0]
        .permute(1, 2, 0)
        .contiguous()
        .cpu()
        .numpy()
        .tobytes()
    )


def run():
    global im, d
    cues = json.loads(Path("times.json").read_text())
    with wave.open("voice.wav") as w:
        end = w.getnframes() / w.getframerate()
    starts = [next(t for k, s, t in cues if k == i) for i in range(len(lines))] + [end]
    print(end, flush=True)
    preview = "preview" in sys.argv
    if not preview:
        proc = subprocess.Popen(
            f"ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1280x720 -r {F} -i - -i voice.wav -c:v libx264 -preset veryfast -threads 2 -crf 21 -pix_fmt yuv420p -af highpass=f=65,alimiter=limit=0.93 -c:a aac -b:a 96k -movflags +faststart respiration.mp4".split(),
            stdin=subprocess.PIPE,
        )
    srt = ""
    for j, (i, s, start) in enumerate(cues):
        stop = cues[j + 1][2] if j + 1 < len(cues) else end
        if start == starts[i]:
            print(i, flush=True)
            layer = base(i)
        elif preview:
            continue
        parts = [s]
        if len(s) > 36:
            split = min(
                [
                    k + 1
                    for k, c in enumerate(s)
                    if c in "，。？" and max(k + 1, len(s) - k - 1) <= 37
                ]
                or [len(s) // 2],
                key=lambda k: abs(len(s) / 2 - k),
            )
            parts = [s[:split], s[split:]]
        srt += f"{j+1}\n{stamp(start)} --> {stamp(stop)}\n" + "\n".join(parts) + "\n\n"
        frame = layer.copy()
        d = ImageDraw.Draw(frame)
        for k, part in enumerate(parts):
            label(640, 630 + (k - (len(parts) - 1) / 2) * 45, part, 30)
        for f in (
            [int((starts[i] * 0.4 + starts[i + 1] * 0.6) * F)]
            if preview
            else range(round(start * F), round(stop * F))
        ):
            t = f / F - starts[i]
            im = frame.copy()
            d = ImageDraw.Draw(im)
            scene(i, t, t / (starts[i + 1] - starts[i]))
            edge((0, 716), (1280 * f / F / end, 716), A, 5)
            if preview:
                im.resize((480, 270)).save("/tmp/p%02d.png" % i)
            else:
                proc.stdin.write(pixels(im))
    if not preview:
        proc.stdin.close()
        assert proc.wait() == 0
        Path("zh.srt").write_text(srt)


run()
