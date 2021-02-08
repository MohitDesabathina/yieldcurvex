"""Build an isolated environment from a checked runtime and hash-locked wheels."""
import os
import pathlib
import subprocess
import sys

if sys.version_info[:3] != (3, 14, 11):
    raise SystemExit("Wrong CPython version")
if sys.argv[1:] not in (["online"], ["offline"]):
    raise SystemExit("Use online or offline")
cache = pathlib.Path(".tools/cache/wheels")
cache.mkdir(exist_ok=True, parents=True)
python = pathlib.Path(".venv") / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
if not python.exists():
    subprocess.run([sys.executable, "-I", "-m", "venv", ".venv"], check=True)
pip = [str(python), "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "--no-cache-dir"]
args = ["--only-binary=:all:", "--require-hashes", "-r", "requirements.lock"]
if sys.argv[1] == "online":
    subprocess.run(pip + ["download", "--dest", str(cache)] + args, check=True)
subprocess.run(pip + ["install", "--no-index", "--find-links", str(cache), "--no-compile"] + args, check=True)
subprocess.run(pip + ["check"], check=True)
