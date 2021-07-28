"""Loopback-only interface. The QuantLib comparison runs outside the server."""
import os
from pathlib import Path
import sqlite3
import numpy as np
from fastapi import FastAPI,Request
from fastapi.responses import FileResponse,JSONResponse
from pydantic import BaseModel,ConfigDict,Field,ValidationError
from settings import load,save
from curves import bootstrap,Curve,T,OIS,TERM,price,historical

class Inputs(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True,allow_inf_nan=False)
    n:int=Field(5,ge=1,le=10)
    coupon:float=Field(.045,ge=0,le=.25)
    amount:int=Field(1000000,ge=1,le=10_000_000_000)
    receive:bool=True
    discount:int=Field(10,ge=-100,le=100)
    projection:int=Field(10,ge=-100,le=100)
    twist:int=Field(0,ge=-100,le=100)

class Order(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    revision:int=Field(ge=0)
    inputs:Inputs

def results(args):
    return price(**args.model_dump())

def create(port,path):
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    host=f"127.0.0.1:{port}"
    def error(code):
        return JSONResponse({"error":"Request unavailable"},status_code=code)
    @app.middleware("http")
    async def guard(req:Request,call):
        if req.headers.get("host")!=host or req.headers.get("origin","http://"+host)!="http://"+host:
            return error(403)
        if req.method=="POST":
            if req.headers.get("x-lab")!="synthetic" or req.headers.get("content-type")!="application/json":
                return error(403)
            size=req.headers.get("content-length","")
            if not size.isdigit() or len(size)>5 or int(size)>4096 or "transfer-encoding" in req.headers:
                return error(413)
        try:
            response=await call(req)
        except Exception:
            return error(503)
        response.headers.update({"Cache-Control":"no-store","Referrer-Policy":"no-referrer",
        "X-Content-Type-Options":"nosniff","Content-Security-Policy":"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"})
        return response
    @app.exception_handler(Exception)
    async def unknown(req,exc):
        return error(503)
    @app.get("/")
    def index():
        return FileResponse("ui/index.html")
    @app.get("/app.js")
    def bundle():
        return FileResponse(".runtime/app.js",media_type="text/javascript")
    @app.get("/app.css")
    def css():
        return FileResponse("ui/app.css",media_type="text/css")
    @app.get("/_stcore/health")
    def health():
        return {"ready":True}
    @app.get("/snapshot")
    def snapshot():
        revision,prefs=load(path,Inputs().model_dump())
        args=Inputs(**prefs)
        d,p=map(Curve,bootstrap(OIS,TERM))
        grid=[[float(t),*d.at(t),*p.at(t)] for t in np.linspace(0,T[-1],121)]
        return dict(revision=revision,inputs=args.model_dump(),result=results(args),points=grid,
                    ois=OIS.tolist(),term=TERM.tolist(),fit=historical())
    @app.post("/{action}")
    async def action(action:str,req:Request):
        if action not in ("price","save"):
            return error(404)
        try:
            order=Order.model_validate_json(await req.body())
            outcome=results(order.inputs)
        except (ValidationError,ValueError,ArithmeticError):
            return error(422)
        revision=order.revision
        if action=="save":
            try:
                revision=save(path,revision,order.inputs.model_dump())
            except ValueError:
                return error(409)
            except sqlite3.Error:
                return error(503)
        return dict(revision=revision,result=outcome,inputs=order.inputs.model_dump())
    return app

if __name__=="__main__":
    import uvicorn
    test=os.environ.get("LAB_BROWSER")=="1"
    port=int(os.environ["LAB_PORT"]) if test else 8811
    db=Path(".runtime")/(f"test-{port}.db" if test else "scenario.db")
    if test: (db.parent/f"pid-{port}").write_text(str(os.getpid()),encoding="ascii")
    uvicorn.run(create(port,db),host="127.0.0.1",port=port,access_log=False,log_level="warning")
