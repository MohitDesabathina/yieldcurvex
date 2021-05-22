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


