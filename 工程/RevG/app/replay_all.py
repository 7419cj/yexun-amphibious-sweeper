"""Reproduce the bundled vision, range and clearance checks from any working directory."""
import subprocess,sys
from pathlib import Path
p=Path(__file__).resolve().parent
for script in ['demo.py','inspection.py','stereo.py','check.py','firmware_check.py','around_check.py']:
    subprocess.run([sys.executable,str(p/script)],check=True)
subprocess.run([sys.executable,str(p.parent/'planning/coverage.py')],check=True)
