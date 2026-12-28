"""取得 pymupdf。当前 Python 没装时，在本机的 conda 环境里找一个装了的，用它重新运行本脚本；都没有就给出安装办法。"""
import glob, os, subprocess, sys

CACHE = os.path.join(os.path.expanduser("~"), ".cache", "nbphysics")


def fitz():
    for m in ("pymupdf", "fitz"):
        try: return __import__(m)
        except ImportError: pass
    if os.environ.get("NBPHYSICS_REEXEC"): sys.exit("需要 pymupdf：pip install pymupdf")
    note = os.path.join(CACHE, "python.txt"); C = [os.environ.get("NBPHYSICS_PYTHON", "")] + ([open(note).read().strip()] if os.path.exists(note) else [])
    for r in (sys.prefix, os.path.dirname(os.path.dirname(sys.prefix)), *(os.path.expanduser(f"~/{n}") for n in ("miniconda3", "anaconda3", "miniforge3")), "/opt/miniconda3", "/opt/anaconda3"): C += sorted(glob.glob(os.path.join(r, "envs", "*", "bin", "python")))
    for p in dict.fromkeys(C):
        if p and os.path.exists(p) and subprocess.run([p, "-c", "import pymupdf"], capture_output=True).returncode == 0:
            os.makedirs(CACHE, exist_ok=True); open(note, "w").write(p); os.environ["NBPHYSICS_REEXEC"] = "1"; sys.stdout.flush(); os.execv(p, [p, *sys.argv])
    sys.exit("需要 pymupdf：pip install pymupdf")
