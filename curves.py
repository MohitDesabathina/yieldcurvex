"""Annual synthetic swap analytics. Rates are decimal, shocks in bp."""
from datetime import date
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares

ASOF=date(2024,1,2)
DATES=[date(2024+i,1,2) for i in range(11)]
T=np.array([(d-ASOF).days/365 for d in DATES])
DT=np.diff(T)
OIS=np.array([5.10,4.78,4.45,4.26,4.12,4.05,4.03,4.04,4.08,4.13])/100
TERM=OIS+np.linspace(.0028,.0016,10)
BP=.0001


def bootstrap(ois,term):
    ois,term=map(lambda r:np.asarray(r,dtype=float),(ois,term))
    if any(r.shape!=(10,) or not np.isfinite(r).all() or min(r)<=0 or max(r)>.25 for r in (ois,term)):
        raise ValueError("Use ten finite positive annual quotes per curve.")
    d,p=np.ones(11),np.ones(11)
    annuity=floating=0.
    for j,(r,q,dt) in enumerate(zip(ois,term,DT),1):
        d[j]=(1-r*annuity)/(1+r*dt)
        if not 0<d[j]<d[j-1]:
            raise ValueError("Discount curve outside the positive-forward domain.")
        annuity+=dt*d[j]
        payment=q*annuity-floating
        if payment<=0:
            raise ValueError("Projection curve outside the positive-forward domain.")
        p[j]=p[j-1]/(1+payment/d[j])
        floating+=payment
    return d,p


