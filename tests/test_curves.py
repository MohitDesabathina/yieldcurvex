import numpy as np
import pytest
from scipy.integrate import quad
from curves import BP,T,DT,OIS,TERM,Curve,bootstrap,segment,swap,price,historical
from reference import reference


@pytest.mark.parametrize("n",[1,5,10])
def test_attribution(n):
    result=price(n=n,discount=23,projection=-17,twist=6)
    a=result["attribution"]
    assert a["discount"]+a["projection"]==pytest.approx(result["pnl"],abs=1e-8)
    assert sum(k["linear_pnl"] for k in result["keys"])==pytest.approx(result["linear"])
    assert all(k["linear_pnl"]==0 for k in result["keys"][n:])
    assert price(n=n,projection=0)["attribution"]["projection"]==pytest.approx(0,abs=1e-8)
    opposite=price(n=n,discount=23,projection=-17,twist=6,receive=False)
    for k,v in a.items():
        assert opposite["attribution"][k]==pytest.approx(-v)


def test_quantlib():
    for d,p in [(OIS,TERM),(OIS+.002,TERM-.001),(OIS[::-1],TERM[::-1])]:
        curves=bootstrap(d,p)
        np.testing.assert_allclose(curves,reference(d,p),rtol=0,atol=1e-9)
        for n in range(1,11):
            assert swap(curves,n,p[n-1],1e6,True)["pv"]==pytest.approx(0,abs=1e-7)
            assert 1-curves[0][n]==pytest.approx(d[n-1]*(DT[:n]@curves[0][1:n+1]))


@pytest.mark.parametrize("a,b",[(0,0),(1,-1),(-1,4),(5,-1),(1,3),(-2,-1),(0,3),(2,0)])
def test_regions(a,b):
    assert segment(a,b,0)[0]==pytest.approx(a)
    assert segment(a,b,1)[0]==pytest.approx(b)
    for x in (.15,.5,.89,1):
        assert quad(lambda t:segment(a,b,t)[0],0,x)[0]==pytest.approx(segment(a,b,x)[1],abs=2e-8)
    assert segment(a,b,1)[1]==pytest.approx(0)


def test_interpolation():
    for factors in (*bootstrap(OIS,TERM),np.exp(-.04*T)):
        c=Curve(factors)
        for j,t in enumerate(T):
            assert c.at(t)[0]==pytest.approx(factors[j],abs=1e-12)
            if 0<j<10:
                assert abs(c.at(t-1e-8)[1]-c.at(t+1e-8)[1])<1e-8
        grid=np.linspace(0,T[-1],501)
        assert min(c.at(t)[1] for t in grid)>0
        assert np.all(np.diff([c.at(t)[0] for t in grid])<0)
    assert c.at(4.2)[1]==pytest.approx(.04)
    with pytest.raises(ValueError):c.at(11)
    with pytest.raises(ValueError):bootstrap(OIS*0,TERM)


def test_risk():
    p=price(discount=0,projection=0)
    assert p["pnl"]==0 and p["linear"]==0
    assert p["parallel"]==pytest.approx(sum(k["ois"]+k["term"] for k in p["keys"]),abs=.001)
    assert p["parallel"]>0
    assert all(abs(k["ois"])+abs(k["term"])==0 for k in p["keys"][5:])
    a=price(twist=5);b=price(receive=False,twist=5)
    for key in ("pv","parallel","pnl","linear"):
        assert a[key]==pytest.approx(-b[key])
    assert price(discount=0,projection=1)["pnl"]==pytest.approx(-p["annuity"]*1e6*BP,abs=1e-6)


def test_nss():
    fit=historical()
    assert len(fit["observed"])==13 and fit["observed"][0]==pytest.approx(.0555)
    assert fit["rmse"]<10 and np.isfinite(fit["params"]).all()
