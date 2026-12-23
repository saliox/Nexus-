"""Relevé d'échantillons (outil de développement, lancé à la main)."""
import json
from pathlib import Path
import carte
r = carte.collecter()
Path('sonde.json').write_text(json.dumps(r.annexes['carte'], ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
