"""Independent QuantLib bootstrap in a single-threaded test or measurement process."""
import QuantLib as q
import numpy as np
from curves import ASOF, DATES, OIS, TERM


def reference(ois=OIS,term=TERM):
    settings=q.Settings.instance()
    previous=settings.evaluationDate
    try:
        base=q.Date.from_date(ASOF)
        settings.evaluationDate=base
        cal=q.NullCalendar()
        dc=q.Actual365Fixed()
        overnight=q.OvernightIndex("DemoON",0,q.USDCurrency(),cal,dc)
        annual=q.IborIndex("DemoAnnual",q.Period(1,q.Years),0,q.USDCurrency(),cal,q.Unadjusted,False,dc)
        durations=[q.Period(i,q.Years) for i in range(1,11)]
        discounts=q.PiecewiseLogLinearDiscount(base,[
            q.OISRateHelper(0,t,float(r),overnight,q.YieldTermStructureHandle(),True,0,q.Unadjusted,q.Annual,cal)
            for t,r in zip(durations,ois)],dc)
        projections=q.PiecewiseLogLinearDiscount(base,[
            q.SwapRateHelper(float(r),t,cal,q.Annual,q.Unadjusted,dc,annual,q.QuoteHandle(),
                             q.Period(0,q.Days),q.YieldTermStructureHandle(discounts),0)
            for t,r in zip(durations,term)],dc)
        return np.array([[curve.discount(q.Date.from_date(d)) for d in DATES]
                         for curve in (discounts,projections)])
    finally:
        settings.evaluationDate=previous
