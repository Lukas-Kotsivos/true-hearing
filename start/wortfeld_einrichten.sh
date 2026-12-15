#!/bin/bash
# Wortfeld einrichten: eigene Python-Umgebung (nur Prozessor) und Spracherkennungsmodell laden, dann Probe mit Zeitmessung.
set -x
VENV="${TRUE_HEARING_VENV:-$HOME/.local/true-hearing/venv}"
export HF_HOME="${HF_HOME_TRUE_HEARING:-$HOME/.local/true-hearing/hf}"
HIER="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$(dirname "$VENV")" "$HF_HOME"
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q torch --index-url https://download.pytorch.org/whl/cpu || exit 2
"$VENV/bin/pip" install -q "transformers[audio]>=5.27" accelerate soundfile numpy huggingface_hub || exit 3
for m in ${TRUE_HEARING_WORTFELD_MODELLE:-CohereLabs/cohere-transcribe-2.0-nano CohereLabs/cohere-transcribe-2.0}; do
  "$VENV/bin/python" -c "from huggingface_hub import snapshot_download as s; print(s('$m', allow_patterns=['*.json','*.safetensors','*.txt','*.model','*.py','*.jinja','*.tiktoken']))" || echo "Laden fehlgeschlagen: $m"
done
cd "$HIER" && "$VENV/bin/python" - <<'PY'
import os, time, glob, numpy as np, soundfile as sf
os.environ["HIP_VISIBLE_DEVICES"] = ""
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
torch.set_num_threads(6)
proben = sorted(glob.glob("versuche/proben/*.wav"))[:3]
for m in ("CohereLabs/cohere-transcribe-2.0-nano", "CohereLabs/cohere-transcribe-2.0"):
    try:
        p = AutoProcessor.from_pretrained(m); mod = AutoModelForSpeechSeq2Seq.from_pretrained(m, torch_dtype=torch.bfloat16).eval()
    except Exception as ex:
        print(m, "FEHLER", ex); continue
    for datei in proben:
        y, r = sf.read(datei, dtype="float32")
        if y.ndim > 1: y = y.mean(1)
        if r != 16000: y = np.interp(np.linspace(0, len(y)-1, int(len(y)*16000/r)), np.arange(len(y)), y).astype(np.float32)
        t0 = time.time()
        with torch.inference_mode():
            e = p.apply_transcription_request(y, language="de").to(mod.device, dtype=mod.dtype)
            out = mod.generate(**e)
        text = p.decode(out, skip_special_tokens=True, audio_chunk_index=e["audio_chunk_index"])[0]
        print(f"{m.split('/')[-1]} | {os.path.basename(datei)} | {len(y)/16000:.1f} s Ton | {time.time()-t0:.2f} s | {text}", flush=True)
    del mod
PY
echo FERTIG
