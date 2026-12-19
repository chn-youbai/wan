# 氧气去了哪里？细胞有氧呼吸的三个阶段

以肌肉细胞为例的中文动画短片。按高中三阶段口径，把丙酮酸氧化和柠檬酸循环合为第二阶段。动画用于说明反应关系，分子大小、粒子数量和运动速度均为示意。ATP 收益为常用估值。

| 时间 | 内容 |
|---|---|
| 00:00 | 吸入的氧去了哪里 |
| 00:49 | 糖酵解与底物水平磷酸化 |
| 02:29 | 丙酮酸氧化、柠檬酸循环与碳示踪 |
| 05:01 | 呼吸链、化学渗透与 ATP 合酶 |
| 07:11 | 两种穿梭、总收益与缺氧 |
| 08:18 | 总反应回顾 |

## 生成视频

在有 FFmpeg、DejaVu Sans 的 Linux 环境运行 `python kaggle_render.py`。在 Kaggle 可将该文件用作 Python Script，开启互联网。入口会下载缺失的项目文件、Noto Sans CJK SC 和 Piper 的 zh_CN-huayan-medium 语音模型。Kaggle 入口以每秒 24 帧运行，Pillow 绘图和 libx264 编码使用 CPU，若 PyTorch 可访问 CUDA，则用 GPU 计算柔光。直接运行 film.py 默认每秒 15 帧并关闭柔光。输出 respiration.mp4 和 zh.srt。仓库中的字幕对应首版，重新合成语音后时间可能稍有变化。

分步调试时，在本目录运行 `python voice.py /path/to/model.onnx` 生成旁白和时间轴，再运行 `python film.py preview` 生成场景预览，或 `python film.py` 输出成片。默认使用系统 Noto Sans CJK 字体。script.txt 每行含阶段编号、标题和按竖线分隔的旁白。

## 延伸阅读

- [OpenStax Biology 2e · 糖酵解](https://openstax.org/books/biology-2e/pages/7-2-glycolysis)
- [丙酮酸氧化与柠檬酸循环](https://openstax.org/books/biology-2e/pages/7-3-oxidation-of-pyruvate-and-the-citric-acid-cycle)
- [氧化磷酸化](https://openstax.org/books/biology-2e/pages/7-4-oxidative-phosphorylation)
- [Hinkle 2005 · P/O ratios of mitochondrial oxidative phosphorylation](https://doi.org/10.1016/j.bbabio.2004.09.004)
