"""Run from the project directory or a Kaggle Python script with internet enabled."""

import os
import sys
import subprocess
from pathlib import Path
from urllib.request import urlretrieve


def fetch(url, name):
    if not Path(name).exists():
        urlretrieve(url, name)


def run(*args):
    subprocess.run([sys.executable, *args], check=True)


root = "https://raw.githubusercontent.com/chn-youbai/wan/main/aerobic-respiration/"
for name in ["film.py", "voice.py", "script.txt"]:
    fetch(root + name, name)
run("-m", "pip", "install", "piper-tts==1.9.2", "numpy", "pillow")
base = "https://huggingface.co/rhasspy/piper-voices/resolve/main/zh/zh_CN/huayan/medium/zh_CN-huayan-medium.onnx"
for suffix in ("", ".json"):
    fetch(base + suffix, "/tmp/zh.onnx" + suffix)
fetch(
    "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf",
    "/tmp/sc.otf",
)
os.environ.update(FONT="/tmp/sc.otf", INDEX="0")
run("voice.py", "/tmp/zh.onnx")
os.environ.update(FPS="24", GLOW="1")
run("film.py")
