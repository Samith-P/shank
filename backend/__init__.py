import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VAR = ROOT / "var"
VAR.mkdir(exist_ok=True)
sys.path.insert(0, str(VAR / "deps"))
