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


def price(n=5,coupon=.045,amount=1_000_000,receive=True,discount=10,projection=10,twist=0):
    def value(a,b):
        return swap(bootstrap(a,b),n,coupon,amount,receive)["pv"]
    base=swap(bootstrap(OIS,TERM),n,coupon,amount,receive)
    buckets=[]
    for i,h in enumerate(np.eye(10)*BP):
        # Annual knot cash flows depend only on quotes through maturity.
        if i>=n:
            buckets.append(dict(year=i+1,ois=0.,term=0.))
            continue
        buckets.append(dict(year=i+1,ois=(value(OIS-h,TERM)-value(OIS+h,TERM))/2,
                             term=(value(OIS,TERM-h)-value(OIS,TERM+h))/2))
    slope=np.linspace(-1,1,10)*twist
    a=(discount+slope)*BP
    b=(projection+slope)*BP
    pnl=value(OIS+a,TERM+b)-base["pv"]
    linear=-sum((r["ois"]*a[i]+r["term"]*b[i])/BP for i,r in enumerate(buckets))
    parallel=(value(OIS-BP,TERM-BP)-value(OIS+BP,TERM+BP))/2
    for row,da,db in zip(buckets,a,b,strict=True):
        row["linear_pnl"]=float(-(row["ois"]*da+row["term"]*db)/BP)
    # Rebootstrap both curves at each corner. Allocate mixed P&L equally
    # between moving discount first and moving projection first.
    attribution=None
    try:
        ois=value(OIS+a,TERM)-base["pv"]
        term=value(OIS,TERM+b)-base["pv"]
    except ValueError:
        pass  # An isolated leg may leave the calibration domain.
    else:
        interaction=pnl-ois-term
        attribution=dict(ois=ois,term=term,interaction=interaction,
                         discount=ois+interaction/2,projection=term+interaction/2)
    return dict(**base,keys=buckets,parallel=parallel,pnl=pnl,linear=linear,error=pnl-linear,
                attribution=attribution)


def nss(t,params):
    b0,b1,b2,b3,t1,t2=params
    x,y=t/t1,t/t2
    f=-np.expm1(-x)/x
    return b0+b1*f+b2*(f-np.exp(-x))+b3*(-np.expm1(-y)/y-np.exp(-y))


@lru_cache(maxsize=1)
def historical():
    raw=np.loadtxt(Path(__file__).parent/"data/treasury.csv",delimiter=",",skiprows=1,usecols=(1,2))
    t=raw[:,0]/12
    y=raw[:,1]/100
    fits=[least_squares(lambda p:(nss(t,p)-y)/BP,[.04,.02,.01,-.02,u,v],
            bounds=([0,-.3,-.3,-.3,.05,.2],[.2,.3,.3,.3,10,30]),max_nfev=3000)
          for u,v in [(.35,2.),(.7,6.),(2.,12.)]]
    best=min((f for f in fits if f.success),key=lambda f:f.cost)
    return dict(params=best.x.tolist(),years=t.tolist(),observed=y.tolist(),
                fitted=nss(t,best.x).tolist(),residuals=best.fun.tolist(),
                rmse=float(np.sqrt(np.mean(best.fun**2))))
