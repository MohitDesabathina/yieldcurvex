import numpy as np
import json,sys,platform,time,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from curves import OIS,TERM,bootstrap,price,historical
from reference import reference
import QuantLib as q
rng=np.random.default_rng(2021)
obs=[];err=[]
for i in range(1000):
    args=dict(n=i%10+1,discount=int(rng.integers(-30,31)),projection=int(rng.integers(-30,31)),twist=int(rng.integers(-10,11)))
    t=time.perf_counter_ns()
    result=price(**args)
    obs.append((time.perf_counter_ns()-t)/1e6)
    assert np.isfinite(result["pnl"])
for i in range(20):
    d,p=OIS+rng.normal(0,.0001,10),TERM+rng.normal(0,.0001,10)
    err.append(float(abs(reference(d,p)-bootstrap(d,p)).max()))
assert max(err)<1e-9
data=dict(host=platform.processor(),cores=os.cpu_count(),os=platform.system(),python=platform.python_version(),
          quantlib=q.__version__,max_error=err,rmse_bp=historical()["rmse"],timing_ms=obs,
          percentiles=np.percentile(obs,[50,95,99]).tolist())
Path("docs/raw.json").write_text(json.dumps(data,indent=2))
print(max(err),data["rmse_bp"],data["percentiles"])
