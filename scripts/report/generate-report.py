import runpy
from pathlib import Path
import sys
sys.argv.insert(1,"report")
runpy.run_path(str(Path(__file__).resolve().parents[1]/"lab.py"),run_name="__main__")
