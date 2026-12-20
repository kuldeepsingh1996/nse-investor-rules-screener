"""Evals for the investor-rules screen. Usage: python3 run_evals.py  (after run_screen.sh / pick.py)"""
import json, os, subprocess, datetime as dt, glob
import pandas as pd, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
OUT=os.environ.get("OUT","/mnt/project-files/screener/")
S,P,inv=pd.read_pickle('/tmp/final.pkl'); res=pd.read_pickle('/tmp/rules.pkl'); df,mkt=pd.read_pickle('/tmp/base.pkl')
import sys; sys.path.insert(0, os.path.join(HERE,"../scripts"))
TECH={"O'Neil CAN SLIM","Minervini","Darvas","Livermore"}
checks=[]
def chk(name, ok, detail=""): checks.append((name, bool(ok), detail))
csvp=OUT+"top10_picks.csv"; C=pd.read_csv(csvp)
chk("1. exactly 10 picks", len(C)==10, f"{len(C)} rows")
asof=dt.datetime.strptime(C["asof"].iloc[0],"%d-%b-%Y").date()
chk("2. CMP fresh (<=5 days)", (dt.date.today()-asof).days<=5, f"as of {asof}")
bad=[r.nse_code for r in C.itertuples() if pd.notna(r.bse_cmp) and abs(r.bse_cmp/r.nse_cmp-1)>0.03]
chk("3. NSE vs BSE CMP within 3%", not bad, ",".join(bad))
tb=[]; lb=[]
for r in C.itertuples():
    if r.style=="Breakout":
        ref=float(str(r.buy_level).split("₹")[1].split()[0].split("-")[0].replace(",","")) if "₹" in r.buy_level else r.nse_cmp
        ref=max(ref, r.nse_cmp) if "zone" in r.buy_level else ref
        risk=1-r.stop_loss/ref
        if r.sl_mandatory!="Yes" or not (0.03<=risk<=0.105): tb.append(f"{r.nse_code}({risk:.1%})")
    elif r.sl_mandatory!="No": lb.append(r.nse_code)
chk("4. breakout picks: SL mandatory, risk 3-10%", not tb, ",".join(tb))
chk("5. long-term picks: SL not mandatory", not lb, ",".join(lb))
m=df.set_index('sym')
above=all(m.loc[s,'px']>m.loc[s,'d200'] for s in C.nse_code); cap=C.sector.value_counts().max()<=2
chk("6. picks above 200 DMA, <=2 per sector", above and cap, f"max/sector={C.sector.value_counts().max()}")
chk("7. no missing CMP/buy/SL", C[['nse_cmp','buy_level','stop_loss']].notna().all().all())
pdfs=sorted(glob.glob(OUT+"Top10_Investor_Rules_NSE_BSE_*.pdf"),key=os.path.getmtime)
txt=subprocess.run(["pdftotext",pdfs[-1],"-"],capture_output=True,text=True).stdout if pdfs else ""
chk("8. PDF has disclaimer + as-of date", "not investment advice" in txt.lower() and C["asof"].iloc[0] in txt, os.path.basename(pdfs[-1]) if pdfs else "no pdf")
cases=json.load(open(os.path.join(HERE,"cases/calibration.json")))
for c in cases:
    if c["sym"] not in res: chk("9. "+c["id"], False, "symbol missing"); continue
    got=dict(res[c["sym"]][c["investor"]]).get(c["rule"],"RULE-NOT-FOUND")
    exp=mkt["up"] if c["expect"]=="nifty" else c["expect"]
    chk("9. "+c["id"], got==exp, f"got {got}, expected {exp}")
d=json.load(open('/tmp/data/TCS.json'))
def last(ts,typ):
    for b in ts["timeseries"]["result"]:
        t=b["meta"]["type"][0]
        if t==typ: v=[x for x in b.get(t) or [] if x]; return v[-1]["asOfDate"], v[-1]["reportedValue"]["raw"]
y,ni=last(d.get("ts2",d["ts"]),"annualNetIncomeCommonStockholders"); _,eq=last(d["ts"],"annualStockholdersEquity")
eng=m.loc["TCS","roe"].get(y)
chk("10. TCS ROE hand-recompute", eng is not None and abs(eng-ni/eq)<1e-9, f"{ni/eq:.3f} vs {eng}")
# ---- backtest (price-only rules), informational
def chart(sym):
    r=json.load(open(f"/tmp/data/{sym}.json"))["chart"]["chart"]["result"][0]; q=r["indicators"]["quote"][0]
    x=pd.DataFrame({"h":q["high"],"l":q["low"],"c":q["close"],"v":q["volume"]},index=pd.to_datetime(r["timestamp"],unit="s")).dropna(); return x
prices={s:chart(s) for s in df.sym}
idx=max(prices.values(),key=len).index
dates=[idx[i] for i in range(260,len(idx)-63,21)]
rows=[]
for t in dates:
    fw={}; flags={}
    rets={}
    for s,x in prices.items():
        x0=x[x.index<=t]; x1=x[x.index>t]
        if len(x0)<253 or len(x1)<63: continue
        c=x0.c; px=c.iloc[-1]
        d50,d150,d200=c.rolling(50).mean().iloc[-1],c.rolling(150).mean().iloc[-1],c.rolling(200).mean().iloc[-1]; d200m=c.iloc[:-22].rolling(200).mean().iloc[-1]
        h52=x0.h.iloc[-252:].max(); l52=x0.l.iloc[-252:].min()
        rets[s]=0.4*(px/c.iloc[-64]-1)+0.2*(px/c.iloc[-127]-1)+0.2*(px/c.iloc[-190]-1)+0.2*(px/c.iloc[-252]-1)
        av=x0.v.iloc[-51:-1].mean(); bh=x0.h.iloc[-21:-1].max(); bl=x0.l.iloc[-21:-1].min()
        upv=any(x0.c.iloc[i]>x0.c.iloc[i-1] and x0.v.iloc[i]>=1.4*av for i in range(len(x0)-5,len(x0)))
        flags[s]=dict(tt=[px>d150 and px>d200,d150>d200,d200>d200m,px>d50,px/l52-1>=0.30,(h52-px)/h52<=0.25],
                      darvas=(bh-bl)/bl<=0.12 and (h52-bh)/h52<=0.06 and px>bh and upv,
                      liver=px>d50>d200 and (x0.h.iloc[-40:].max()-x0.l.iloc[-40:].min())/x0.l.iloc[-40:].min()<=0.20 and px>=bh*0.995 and upv)
        fw[s]=x1.c.iloc[62]/px-1
    rs=pd.Series(rets).rank(pct=True)*99
    allr=np.mean(list(fw.values()))
    for name,f in [("Minervini trend template",lambda s:all(flags[s]['tt']) and rs[s]>=70),("Darvas breakout",lambda s:flags[s]['darvas']),("Livermore pivot",lambda s:flags[s]['liver'])]:
        sel=[s for s in fw if f(s)]
        rows.append(dict(date=t.date(),rule=name,n=len(sel),fwd63=np.mean([fw[s] for s in sel]) if sel else np.nan,universe=allr))
BT=pd.DataFrame(rows); BT["excess"]=BT.fwd63-BT.universe
held=sorted(BT.date.unique())[-2:]
tune=BT[~BT.date.isin(held)]
summ=tune.groupby("rule").agg(dates=("date","nunique"),avg_picks=("n","mean"),avg_fwd63=("fwd63","mean"),avg_excess=("excess","mean"),beat_rate=("excess",lambda e:(e>0).mean()))
# ---- write results
passed=sum(ok for _,ok,_ in checks); total=len(checks)
today=dt.date.today().isoformat()
lines=[f"# Eval results {today}", f"Data as of {asof}", "", f"**Integrity + calibration pass rate: {passed}/{total} = {passed/total:.0%}**", "", "| Check | Result | Detail |","|---|---|---|"]
lines+= [f"| {n} | {'PASS' if ok else 'FAIL'} | {d} |" for n,ok,d in checks]
lines+= ["", "## Backtest of price-only rules (tuning dates; last 2 dates held back)", "Forward return = next 63 sessions. Excess = vs equal-weight universe average.", "", "| Rule | Dates | Avg picks | Avg fwd 63d | Avg excess | Beat universe |","|---|---|---|---|---|---|"]
for r_,v in summ.iterrows(): lines.append(f"| {r_} | {v.dates} | {v.avg_picks:.1f} | {v.avg_fwd63:.1%} | {v.avg_excess:+.1%} | {v.beat_rate:.0%} |")
lines+= ["", f"Held-back dates (do not tune on these): {', '.join(str(h) for h in held)}", "", "Caveats: survivorship bias (today's universe), no costs/slippage, only ~2 years of prices, fundamentals not backtested (no point-in-time data)."]
os.makedirs(os.path.join(HERE,"results"),exist_ok=True)
open(os.path.join(HERE,f"results/{today}.md"),"w").write("\n".join(lines))
BT.to_csv(os.path.join(HERE,f"results/{today}_backtest_detail.csv"),index=False)
print("\n".join(lines))
