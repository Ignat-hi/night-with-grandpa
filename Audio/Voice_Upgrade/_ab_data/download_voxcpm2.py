# -*- coding: utf-8 -*-
"""Fetch VoxCPM2 weights into .tools/tts/models/VoxCPM2 (Apache-2.0)."""
import os, sys
sys.stdout.reconfigure(encoding="utf-8")
os.environ.setdefault("HF_ENDPOINT", "https://huggingface.co")
from huggingface_hub import snapshot_download

DEST = r"E:\GNight\.tools\tts\models\VoxCPM2"
p = snapshot_download(
    repo_id="openbmb/VoxCPM2",
    local_dir=DEST,
    allow_patterns=[
        "config.json",
        "model.safetensors",
        "audiovae.pth",
        "tokenizer.json",
        "tokenizer_config.json",
        "special_tokens_map.json",
        "tokenization_voxcpm2.py",
    ],
    max_workers=4,
)
print("OK ->", p)
for f in sorted(os.listdir(p)):
    fp = os.path.join(p, f)
    if os.path.isfile(fp):
        print(f"  {f:34s} {os.path.getsize(fp)/1048576:9.1f} MB")
