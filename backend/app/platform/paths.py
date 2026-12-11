"""Part 4. Where shared files live, locally and in the Docker image. Override with KIT_DIR if needed.

Locally:  <repo>/backend/app/platform/paths.py  ->  <repo>/kit_hackathon_networking
In image: /app/app/platform/paths.py            ->  /app/kit_hackathon_networking
"""
from __future__ import annotations

import os
from pathlib import Path

_here = Path(__file__).resolve()
_candidates = [_here.parents[3], _here.parents[2]]  # repo root locally, /app in the image
_default = next((p / "kit_hackathon_networking" for p in _candidates if (p / "kit_hackathon_networking").is_dir()),
                _candidates[0] / "kit_hackathon_networking")

KIT_DIR = Path(os.getenv("KIT_DIR", _default))
CSV_DIR = KIT_DIR / "csv"
JSON_DIR = KIT_DIR / "json"
