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


def segment(a,b,x):
    """Forward deviation and integral on the normalized interval."""
    if abs(a)+abs(b)<1e-14:
        return 0.,0.
    if a*b<=0:
        if abs(b)>2*abs(a):
            width=-3*a/(b-a)
            if width<1e-14:
                return (b if x>=1 else a),0.
            y=max(0.,1-(1-x)/width)
            return a+(b-a)*y*y, a*x+(b-a)*width*y**3/3
        if abs(a)>2*abs(b):
            f,i=segment(b,a,1-x)
            return f,-i
        return a-2*(2*a+b)*x+3*(a+b)*x*x,x*(1-x)*(a*(1-x)-b*x)
    pivot=b/(a+b)
    mid=-a*b/(a+b)
    if x<=pivot:
        y=1-x/pivot
        return mid+(a-mid)*y*y,mid*x+(a-mid)*pivot*(1-y**3)/3
    y=(x-pivot)/(1-pivot)
    return mid+(b-mid)*y*y,mid*x+((a-mid)*pivot+(b-mid)*(1-pivot)*y**3)/3


class Curve:
    def __init__(self,df):
        self.df=np.asarray(df)
        if self.df.shape!=T.shape or not np.isfinite(self.df).all() or self.df[0]!=1 or min(df)<=0 or np.any(np.diff(df)>=0):
            raise ValueError("Require decreasing positive knots.")
        avg=self.avg=-np.diff(np.log(self.df))/DT
        nodes=np.zeros_like(T)
        nodes[1:-1]=np.clip((avg[:-1]*DT[1:]+avg[1:]*DT[:-1])/(DT[:-1]+DT[1:]),0,2*np.minimum(avg[:-1],avg[1:]))
        nodes[0]=np.clip(1.5*avg[0]-.5*nodes[1],0,2*avg[0])
        nodes[-1]=np.clip(1.5*avg[-1]-.5*nodes[-2],0,2*avg[-1])
        self.nodes=nodes

    def at(self,t):
        if not 0<=t<=T[-1]:
            raise ValueError("No extrapolation")
        j=min(9,np.searchsorted(T,t,side="right")-1)
        x=(t-T[j])/DT[j]
        avg=self.avg[j]
        offset,area=segment(self.nodes[j]-avg,self.nodes[j+1]-avg,x)
        return float(self.df[j]*np.exp(-DT[j]*(x*avg+area))),float(avg+offset)


def swap(curves,n,coupon,amount,receive):
    if not isinstance(n,int) or not 1<=n<=10 or not (0<=coupon<=.25 and 0<amount<=1e10):
        raise ValueError("Invalid swap terms.")
    d,p=curves
    annuity=d[1:n+1]@DT[:n]
    floatleg=d[1:n+1]@(p[:n]/p[1:n+1]-1)
    return dict(pv=float((1 if receive else -1)*amount*(coupon*annuity-floatleg)),
                fair=float(floatleg/annuity),annuity=float(annuity))


