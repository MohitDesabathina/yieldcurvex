"""Query only public dependency names and pinned versions. No user inputs."""
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import distributions
from pathlib import Path
import re
import time

def inspect(dist):
    name = dist.metadata["Name"]
    version = dist.version
    if not re.fullmatch("[A-Za-z0-9._+-]+",name+version):
        raise ValueError("Unexpected package name")
    url = f"https://pypi.org/pypi/{name}/{version}/json"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=20) as response:
                meta=json.load(response)
            break
        except OSError:
            if attempt==2:
                return {"package":name,"version":version,"error":"registry unavailable"}
            time.sleep(2)
    info=meta["info"]
    license=info.get("license_expression") or (info.get("license") or "").split("\n")[0][:120]
    if not license:
        license=" / ".join(c.rsplit(" :: ",1)[-1] for c in info["classifiers"] if c.startswith("License ::"))
    return {"package":name,"version":version,"url":url,"license":license,
            "vulnerabilities":meta["vulnerabilities"]}

if __name__=="__main__":
    with ThreadPoolExecutor(5) as pool:
        rows=list(pool.map(inspect,sorted(distributions(),key=lambda x:x.metadata["Name"].lower())))
    Path("docs/audit.json").write_text(json.dumps(rows,indent=2),encoding="utf8")
    issues=[r for r in rows if r.get("error") or r.get("vulnerabilities")]
    print(len(rows),"packages",len(issues),"affected or unresolved")
    for r in issues:
        print(r["package"],r.get("error"),[v["id"] for v in r.get("vulnerabilities",[])])
    print("Review license metadata:",[r["package"] for r in rows if not r.get("license")])
    raise SystemExit(int(bool(issues)))
