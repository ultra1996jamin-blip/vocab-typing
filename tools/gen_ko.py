"""Korean TTS clips (Supertonic 3 via sherpa-onnx, offline) for the listening player.
python tools/gen_ko.py [--download] [--all] [--sid N]
Writes data/audio/ko/<hash>.mp3 and data/audio/ko.json {cleaned_ko_text: {"d": sec, "f": path}}"""
import argparse, hashlib, json, re, subprocess, sys, tempfile, os, time, urllib.request, tarfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2"
D = Path(os.environ.get("SUPERTONIC_DIR", Path.home() / ".cache/supertonic/sherpa-onnx-supertonic-3-tts-int8-2026-05-11"))
OUT = ROOT / "data/audio/ko"; IDX = ROOT / "data/audio/ko.json"

def clean(t):   # must match cleanKo() in index.html
    return re.sub(r"\s+", " ", re.sub(r"~", "", re.sub(r"\(.*?\)", "", t or ""))).strip()

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--all", action="store_true"); ap.add_argument("--sid", type=int, default=0)
    ap.add_argument("--download", action="store_true"); a = ap.parse_args()
    if not D.exists():
        if not a.download: sys.exit(f"model not found in {D}; use --download")
        D.parent.mkdir(parents=True, exist_ok=True); f, _ = urllib.request.urlretrieve(URL, D.parent / "m.tar.bz2")
        tarfile.open(f).extractall(D.parent); os.remove(f)
    import numpy as np, soundfile as sf, sherpa_onnx as so
    P = lambda n: str(D / n)
    tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(supertonic=so.OfflineTtsSupertonicModelConfig(
        duration_predictor=P("duration_predictor.int8.onnx"), text_encoder=P("text_encoder.int8.onnx"), vector_estimator=P("vector_estimator.int8.onnx"),
        vocoder=P("vocoder.int8.onnx"), tts_json=P("tts.json"), unicode_indexer=P("unicode_indexer.bin"), voice_style=P("voice.bin")), num_threads=2, provider="cpu")))
    texts = []
    for fn in ("words", "sentences"):
        p = ROOT / f"data/{fn}.json"
        if p.exists(): texts += [clean(x["ko"]) for x in json.loads(p.read_text(encoding="utf-8")) if x.get("ko")]
    texts = [t for t in dict.fromkeys(texts) if t]
    idx = {} if a.all or not IDX.exists() else json.loads(IDX.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True); t0 = time.time(); n = 0
    with tempfile.TemporaryDirectory() as td:
        for t in texts:
            out = OUT / (hashlib.md5(t.encode()).hexdigest()[:10] + ".mp3")
            if t in idx and out.exists(): continue
            g = so.GenerationConfig(); g.sid = a.sid; g.speed = 1.0; g.num_steps = 8; g.extra = {"lang": "ko"}
            au = tts.generate(t if t[-1] in ".?!。" else t + ".", g)
            x = np.asarray(au.samples, dtype=np.float32); thr = np.abs(x).max() * 10 ** (-45 / 20); nz = np.where(np.abs(x) > thr)[0]
            x = x[max(0, nz[0] - int(.01 * au.sample_rate)): nz[-1] + int(.08 * au.sample_rate)]
            x = np.concatenate([np.zeros(int(.12 * au.sample_rate), np.float32), x * (0.89 / float(np.abs(x).max()))])
            w = Path(td) / "k.wav"; sf.write(w, x, au.sample_rate)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(w), "-ac", "1", "-ar", "24000", "-b:a", "48k", str(out)], check=True)
            idx[t] = {"d": round(len(x) / au.sample_rate, 3), "f": str(out.relative_to(ROOT))}; n += 1
    IDX.write_text(json.dumps(idx, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"ko: +{n} generated in {time.time()-t0:.0f}s, {len(idx)} total")
if __name__ == "__main__": main()
