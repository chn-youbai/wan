from piper import PiperVoice
import wave, json, sys
from pathlib import Path

v = PiperVoice.load(sys.argv[1])
times = []
with wave.open("voice.wav", "wb") as w:
    w.setparams((1, 2, 22050, 0, "NONE", ""))
    for i, line in enumerate(Path("script.txt").read_text().splitlines()):
        print(i, flush=True)
        for s in line.split("|")[1:]:
            times.append([i, s, w.tell() / 22050])
            for chunk in v.synthesize(s.replace("ATP", "诶梯批").replace("C", "西")):
                w.writeframes(chunk.audio_int16_bytes)
            w.writeframes(bytes(22050 if s == line.split("|")[-1] else 10584))
        Path("times.json").write_text(json.dumps(times, ensure_ascii=False))
