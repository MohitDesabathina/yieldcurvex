"""Exercise real offline launcher processes using Chrome's local DevTools endpoint."""
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
from urllib.request import urlopen

ROOT=Path.cwd()
folder=Path(tempfile.mkdtemp(prefix="browser-", dir=ROOT/".runtime"))
print(folder.name,flush=True)
flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
with socket.socket() as sock:
    sock.bind(("127.0.0.1",0))
    port=sock.getsockname()[1]
url=f"http://127.0.0.1:{port}"
def wait(fn,seconds=80):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        try:
            value=fn()
            if value:
                return value
        except (OSError,ValueError,IndexError):
            pass
        time.sleep(.2)
    raise TimeoutError("Browser or server condition unavailable")

def session(dark):
    exe=[os.environ["ComSpec"],"/d","/c","run.bat"] if os.name=="nt" else ["sh","run.sh"]
    env=dict(os.environ,LAB_BROWSER="1",LAB_PORT=str(port),LAB_DARK=str(int(dark)))
    log=(folder/f"server-{int(dark)}.log").open("wb")
    app=subprocess.Popen(exe,env=env,creationflags=flags,stdout=log,stderr=subprocess.STDOUT)
    pidfile=ROOT/".runtime"/f"pid-{port}"
    start=0
    try:
        def ready():
            if app.poll() is not None:
                raise RuntimeError("Launcher exited before the health check")
            if not pidfile.exists():
                return False
            return urlopen(url+"/_stcore/health",timeout=2).status==200
        wait(ready)
        start=int(pidfile.read_text())
        subprocess.run([os.environ.get("LAB_NODE","node"),"scripts/chrome.mjs",str(folder),url,str(int(dark))],check=True,creationflags=flags,stdout=log,stderr=log)
    finally:
        if app.poll() is None:
            if os.name=="nt" and start:
                # Only stop a verified descendant of this launch, with this runtime.
                script=f"""$p=Get-CimInstance Win32_Process -Filter 'ProcessId={start}'
if(!$p -or $p.CommandLine -notlike '*launch.py*'){{exit 1}}
$parent=Get-CimInstance Win32_Process -Filter "ProcessId=$($p.ParentProcessId)"
if($p.ParentProcessId -ne {app.pid} -and $parent.ParentProcessId -ne {app.pid}){{exit 1}}
Stop-Process -Id {start}"""
                subprocess.run(["powershell.exe","-NoProfile","-Command",script],check=True,creationflags=flags)
            else:
                app.terminate()
            app.wait(timeout=20)
        log.close()

session(False)
session(True)
print("PASS launcher, keyboard, offline restart, both themes and narrow width")
