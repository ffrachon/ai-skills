#!/usr/bin/env python3
"""Check that everything tap-circles needs is installed. Installs nothing.

usage: check.py        prints "ready", or what is missing and the command to install it
"""
import importlib.util, os, platform, shutil, subprocess, sys, sysconfig

PACKAGES = {"cv2": "opencv-python-headless", "numpy": "numpy"}

def problems():
    """Return a list of (what is missing, how to install it)."""
    out, system = [], platform.system()
    if sys.version_info < (3, 8):
        out.append((f"Python 3.8 or newer (this is {platform.python_version()})", "https://www.python.org/downloads/"))
    get = {"Windows": "winget install Gyan.FFmpeg   (then open a new terminal)",
           "Darwin": "brew install ffmpeg"}.get(system)
    if not get:
        get = next((c for t, c in (("apt-get", "sudo apt install ffmpeg"), ("dnf", "sudo dnf install ffmpeg"),
                                   ("pacman", "sudo pacman -S ffmpeg")) if shutil.which(t)), "https://ffmpeg.org/download.html")
    if not shutil.which("ffmpeg"):
        out.append(("ffmpeg", get))
    else:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True)
        if "libx264" not in r.stdout:
            out.append(("an ffmpeg build with H.264 (libx264); the installed one has none", get))
    need = [p for m, p in PACKAGES.items() if importlib.util.find_spec(m) is None]
    if need:
        py = f'"{sys.executable}"' if " " in sys.executable else sys.executable
        managed = sys.prefix == sys.base_prefix and os.path.exists(
            os.path.join(sysconfig.get_path("stdlib"), "EXTERNALLY-MANAGED"))
        if managed:       # this Python refuses pip installs, so use a virtual environment
            how = (f"{py} -m venv ~/.venvs/tap-circles && ~/.venvs/tap-circles/bin/python -m pip install {' '.join(need)}"
                   "\n      then run the scripts with ~/.venvs/tap-circles/bin/python"
                   "\n      (on Debian or Ubuntu, venv may first need: sudo apt install python3-venv)")
        else:
            how = f"{py} -m pip install {' '.join(need)}"
        out.append(("Python packages: " + ", ".join(need), how))
    return out

def require():
    """Stop with install instructions if something is missing."""
    p = problems()
    if p:
        raise SystemExit("tap-circles can't run yet. Missing:\n" + "\n".join(f"  - {a}\n      {b}" for a, b in p))

if __name__ == "__main__":
    require(); print("ready")
