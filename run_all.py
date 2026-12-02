from pathlib import Path
import subprocess, sys, os
root=Path(__file__).resolve().parent
for p in sorted(root.iterdir()):
    if p.is_dir() and (p/'analysis.py').exists():
        subprocess.run([sys.executable,str(p/'analysis.py')],check=True,env={**os.environ,'MPLBACKEND':'Agg'})
subprocess.run([sys.executable,str(root/'advanced.py')],check=True)
