"""One recogniser over the clips; runs where the models are (a GPU, or the CPU with DEVICE=cpu), with faster-whisper,
funasr and numpy in its Python environment and ffmpeg on the path.

  CUDA_VISIBLE_DEVICES=0 python recognise.py whisper|paraformer CLIPS_DIR out.jsonl [part/parts]
  DEVICE=cpu python recognise.py whisper|paraformer CLIPS_DIR out.jsonl [part/parts]

Models: WHISPER_MODEL (a Chinese fine-tune of large-v3 with punctuation works best) and PARAFORMER_MODEL, as folders or hub names.
Whisper also runs with word_timestamps=True and pairs acoustic silence gaps (>= 0.14 s) with surrounding words so rank.py can catch
unnatural mid-word / non-punctuation pauses (e.g. '算术张量 [0.25s] 几何')."""
import json, os, pathlib, subprocess, sys, time
import numpy as np
name, folder, out = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
part, parts = map(int, sys.argv[4].split("/")) if len(sys.argv) > 4 else (0, 1)
files = [json.loads(l)["file"] for l in open(folder / "index.jsonl", encoding="utf-8")][part::parts]
device = os.environ.get("DEVICE", "cuda")


def audio(p):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(b, dtype=np.int16).astype(np.float32) / 32768
    pad = np.zeros(int(0.15 * 16000), np.float32)
    return np.concatenate([pad, x, pad])


def silence_gaps(x, sr=16000, min_dur=0.14):
    """Inner acoustic silence spans (start, end) in seconds, with the same level threshold as voicekit.gaps."""
    hop = int(sr * 0.01)
    rms = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2)) for i in range(0, len(x), hop)])
    loud = rms > max(60.0 / 32768.0, 0.10 * float(np.percentile(rms, 95)))
    idx = np.flatnonzero(loud)
    if not len(idx):
        return []
    gaps, k = [], int(idx[0])
    while k <= int(idx[-1]):
        if not loud[k]:
            j = k
            while j <= int(idx[-1]) and not loud[j]:
                j += 1
            if (j - k) * 0.01 >= min_dur:
                gaps.append((k * 0.01, j * 0.01))
            k = j
        k += 1
    return gaps


def map_pauses(x, words):
    """Attach each acoustic silence gap (>= 0.14 s) to the Whisper tokens right before and after it."""
    if not words:
        return []
    out_p = []
    for a, b in silence_gaps(x):
        # First token whose spoken end lies past the silence end (Whisper attaches leading silence to the following word).
        k = next((i for i, (_, we, _) in enumerate(words) if we > b - 0.04), None)
        if k is None or k == 0:
            continue
        before = "".join(w[2] for w in words[max(0, k - 6):k])
        after = "".join(w[2] for w in words[k:min(len(words), k + 6)])
        out_p.append({"at": round(a - 0.15, 2), "dur": round(b - a, 2), "before": before, "after": after})
    return out_p


if name == "whisper":
    from faster_whisper import WhisperModel
    kw = {"device": "cpu", "compute_type": "int8", "cpu_threads": int(os.environ.get("CPU_THREADS", "16"))} if device == "cpu" else {"device": "cuda", "compute_type": "float16"}
    m = WhisperModel(os.environ.get("WHISPER_MODEL", "large-v3"), **kw)
    def hear(x):
        segs, _ = m.transcribe(x, language="zh", beam_size=5, condition_on_previous_text=False, vad_filter=False, word_timestamps=True)
        texts, words = [], []
        for s in segs:
            texts.append(s.text)
            for w in (s.words or []):
                words.append((float(w.start), float(w.end), w.word))
        return "".join(texts), map_pauses(x, words)
else:
    import torch  # newer torch has no torch.jit.script; funasr only uses it as a decorator on helpers
    if not hasattr(torch.jit, "script"): torch.jit.script = lambda f=None, *a, **k: f
    _load = torch.load; torch.load = lambda *a, **k: _load(*a, **{**k, "weights_only": False})  # the model file is in the old format
    from funasr import AutoModel
    kw = {"device": "cpu", "ncpu": int(os.environ.get("CPU_THREADS", "16"))} if device == "cpu" else {"device": "cuda:0"}
    m = AutoModel(model=os.environ.get("PARAFORMER_MODEL", "paraformer-zh"), disable_update=True, **kw)
    def hear(x):
        import re  # SenseVoice puts <|zh|><|NEUTRAL|>… tags before the text
        return re.sub(r"<\|[^|]*\|>", "", "".join(r["text"] for r in m.generate(input=x, batch_size_s=60, disable_pbar=True))).replace(" ", ""), []
t = time.time()
with open(out, "w", encoding="utf-8") as f:
    for p in files:
        heard, pauses = hear(audio(folder / p))
        rec = {"file": p, "heard": heard}
        if name == "whisper":
            rec["pauses"] = pauses
        f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
print(f"{name}: {len(files)} clips in {time.time() - t:.0f} s")
