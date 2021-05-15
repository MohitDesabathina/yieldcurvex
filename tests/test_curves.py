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


