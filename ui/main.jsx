import React,{useState,useEffect} from "react"
import {createRoot} from "react-dom/client"
const num=(x,k=2)=>((Math.abs(x)<0.5*10**(-k))?0:x).toLocaleString("en-US",{minimumFractionDigits:k,maximumFractionDigits:k})
const pct=x=>num(100*x,3)+"%"
function Chart({series}){
 const vals=series.flatMap(s=>s.points.map(p=>p[1]))
 const max=Math.max(...vals)+.001,min=Math.min(...vals)-.001
 const last=Math.max(...series.flatMap(s=>s.points.map(p=>p[0])))
 const x=t=>64+600*t/last,y=v=>16+172*(max-v)/(max-min)
 return <><div className="scroll"><svg role="img" aria-label={series.map(s=>s.label).join(' versus ')} viewBox="0 0 690 230">
 {[0,1,2,3,4].map(i=><g key={i}><text x="0" y={21+i*43} fill="currentColor">{num(100*(max-i/4*(max-min)),2)}%</text>
 <path stroke="var(--border)" d={'M64 '+(16+i*43)+'h600'}/></g>)}
 {[0,1,2,3,4,5].map(i=><text key={i} x={x(i*last/5)} y="215" textAnchor="middle" fill="currentColor">{Math.round(i*last/5)}y</text>)}
 {series.map((s,i)=><polyline key={s.label} fill="none" stroke={i?'var(--gold)':'var(--blue)'} strokeWidth="3" strokeDasharray={i?'8 4':'none'} points={s.points.map(p=>x(p[0])+','+y(p[1])).join(' ')}/>)}
 </svg></div><p>Solid · {series[0].label}   Dashed · {series[1].label}</p></>
}
function Table({heads,rows}){
 return <div className="scroll"><table><thead><tr>{heads.map(h=><th key={h}>{h}</th>)}</tr></thead>
 <tbody>{rows.map((row,i)=><tr key={i}>{row.map((v,j)=><td key={j}>{v}</td>)}</tr>)}</tbody></table></div>
}
function App(){
 const [data,set]=useState(null),[note,msg]=useState('Loading'),[busy,lock]=useState(false)
 useEffect(()=>{fetch('/snapshot').then(r=>{if(!r.ok)throw Error();return r.json()}).then(d=>{set(d);msg('Ready')}).catch(()=>msg('Check settings storage and restart.'))},[])
 if(!data)return <main>{note}</main>
 const {result:r,inputs:v,fit:f,points,revision}=data
 async function submit(e){
 e.preventDefault()
 const form=new FormData(e.currentTarget)
 const inputs=Object.fromEntries([...form].map(([k,val])=>[k,k==='receive'?val==='yes':k==='coupon'?Number(val)/100:Number(val)]))
 lock(true)
 try{
 const resp=await fetch(e.nativeEvent.submitter?.id==='save'?'/save':'/price',{method:'POST',headers:{'Content-Type':'application/json','X-Lab':'synthetic'},body:JSON.stringify({inputs,revision})})
 if(!resp.ok)throw Error(resp.status===409?'Newer settings exist. Reload.':'Check inputs and forward rates.')
 const next=await resp.json()
 set({...data,...next});msg('Calculated')
 }catch(err){msg(err.message)}finally{lock(false)}
 }
 const field=(k,label,min,max,step=1)=><label key={k}>{label}<input name={k} id={k==='n'?'tenor':k} type="number" required min={min} max={max} step={step} defaultValue={k==='coupon'?Number((v[k]*100).toFixed(4)):v[k]}/></label>
 return <main><header><b>YieldCurveX</b><span>02 JAN 2024 · ANNUAL SWAP LAB</span></header>
 <div className="grid"><section><h2>Trade & shocks</h2>
 <form onSubmit={submit} onChange={()=>msg('Inputs changed · recalculate')}><fieldset disabled={busy}><div className="params">
 {field('n','Tenor · years',1,10)}{field('amount','Notional',1,1e10)}
 {field('coupon','Fixed rate · %',0,25,.0001)}
 <label>Direction<select name="receive" defaultValue={v.receive?'yes':'no'}><option value="yes">Receive fixed</option><option value="no">Pay fixed</option></select></label>
 {field('discount','OIS shift · bp',-100,100)}{field('projection','Projection shift · bp',-100,100)}{field('twist','Twist · ±bp',-100,100)}
 </div><div className="row"><button>Calculate</button><button id="save">Save</button></div></fieldset></form>
 <div role="status">{note} · Saved revision {revision}</div>
 <p>Twist subtracts the input at year 1 and adds it at year 10. Intermediate shocks are linear.</p></section>
 <div><h1>Swap valuation</h1><p>Synthetic quotes · {v.n} years · {v.receive?'Receive':'Pay'} fixed at {pct(v.coupon)} · {num(v.amount,0)} demo units</p>
 <div className="metrics">{[['Present value',num(r.pv)],['Fair rate',pct(r.fair)],['Parallel DV01',num(r.parallel)],['Scenario P&L',num(r.pnl)]].map(([k,z])=><div key={k}><small>{k}</small><b>{z}</b></div>)}</div>
 <section><h2>Instantaneous forward rates</h2>
 <Chart series={[{label:'OIS discount',points:points.map(p=>[p[0],p[2]])},{label:'Projection',points:points.map(p=>[p[0],p[4]])}]}/>
 <details><summary>Annual par inputs and interpolated factors</summary>
 <Table heads={['Year','OIS','Projection']} rows={data.ois.map((a,i)=>[i+1,pct(a),pct(data.term[i])])}/>
 <Table heads={['Time','Discount','Projection']} rows={points.map(p=>[num(p[0],4),num(p[1],6),num(p[3],6)])}/></details></section>
 <section><h2>Key-rate DV01</h2><p>Gain on a 1 bp quote drop · Annuity {num(r.annuity,5)}</p>
 <Table heads={['Year','OIS','Projection','Sum','Linear P&L']} rows={r.keys.map(k=>[k.year,num(k.ois),num(k.term),num(k.ois+k.term),num(k.linear_pnl)])}/>
 <p>Linear P&L {num(r.linear)} · Full revaluation minus linear {num(r.error)}</p>
 <h2>Scenario attribution</h2>
 {r.attribution?<><Table heads={['Curve','Isolated move','Allocated P&L']} rows={[
 ['OIS',num(r.attribution.ois),num(r.attribution.discount)],
 ['Projection',num(r.attribution.term),num(r.attribution.projection)],
 ['Combined','—',num(r.pnl)]]}/>
 <p>Interaction {num(r.attribution.interaction,4)}. Each allocation includes half the interaction.
 The contributions add to the full scenario before rounding. Both curves include the twist.</p></>:
 <p>An isolated shock leaves the calibration range. Reduce the twist or shifts to see attribution.</p>}
 </section>
 <section><h2>Treasury par yield fit</h2><p>Historical US Treasury · 2 January 2024 · NSS RMSE {num(f.rmse)} bp. Separate from the synthetic swap curves.</p>
 <Chart series={[{label:'Observed',points:f.years.map((y,i)=>[y,f.observed[i]])},{label:'Fitted',points:f.years.map((y,i)=>[y,f.fitted[i]])}]}/>
 <details><summary>Fit parameters and residuals</summary><p>β0–β3, τ1, τ2 · {f.params.map(p=>num(p,6)).join(', ')}</p>
 <Table heads={['Months','Observed','Fit','Error bp']} rows={f.years.map((y,i)=>[Math.round(y*12),pct(f.observed[i]),pct(f.fitted[i]),num(f.residuals[i])])}/></details></section>
 <p>Null calendar · Actual/365 Fixed · Annual payments · No settlement lag. Educational simulation only.</p></div></div></main>
}
createRoot(document.querySelector('#root')).render(<App/>)
