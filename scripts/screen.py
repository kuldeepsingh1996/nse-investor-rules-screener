import json, os, math, statistics as st, datetime as dt
import pandas as pd, numpy as np
def series(ts, typ):
    out={}
    for blk in (ts or {}).get("timeseries",{}).get("result",[]) or []:
        t=blk["meta"]["type"][0]
        if t==typ:
            for x in blk.get(t) or []:
                if x and x.get("reportedValue"): out[x["asOfDate"]]=x["reportedValue"]["raw"]
    return dict(sorted(out.items()))
def chart(d):
    r=d["chart"]["chart"]["result"][0]; q=r["indicators"]["quote"][0]
    df=pd.DataFrame({"t":pd.to_datetime(r["timestamp"],unit="s"),"o":q["open"],"h":q["high"],"l":q["low"],"c":q["close"],"v":q["volume"]}).dropna()
    return r["meta"], df.reset_index(drop=True)
nifty=json.load(open("/tmp/NSEI.json"))["chart"]["result"][0]
nc=pd.Series(nifty["indicators"]["quote"][0]["close"]).dropna()
market_up = nc.iloc[-1]>nc.rolling(50).mean().iloc[-1] and nc.iloc[-1]>nc.rolling(200).mean().iloc[-1]
mkt={"nifty":nc.iloc[-1],"n50":nc.rolling(50).mean().iloc[-1],"n200":nc.rolling(200).mean().iloc[-1],"up":bool(market_up)}
rows=[]
for f in sorted(os.listdir("/tmp/data")):
    sym=f[:-5]; d=json.load(open("/tmp/data/"+f))
    try: meta,df=chart(d)
    except Exception: continue
    if len(df)<260: continue
    c=df.c; px=meta.get("regularMarketPrice") or c.iloc[-1]
    asof=dt.datetime.utcfromtimestamp(meta["regularMarketTime"]+19800).strftime("%d-%b-%Y")
    last=df.iloc[-252:]
    h52=max(last.h.max(),px); l52=min(last.l.min(),px)
    sma=lambda n,off=0: c.iloc[:len(c)-off].rolling(n).mean().iloc[-1]
    d50,d150,d200=sma(50),sma(150),sma(200); d200_1m=sma(200,22)
    av50=df.v.iloc[-51:-1].mean()
    def ret(n): return c.iloc[-1]/c.iloc[-1-n]-1
    rsraw=0.4*ret(63)+0.2*ret(126)+0.2*ret(189)+0.2*ret(251)
    # consolidation box: prior 20 sessions excluding last 1
    def box(n,skip=1):
        w=df.iloc[-n-skip:-skip] if skip else df.iloc[-n:]
        return w.h.max(), w.l.min()
    bh20,bl20=box(20); bh15,bl15=box(15)
    vmax5=(df.v.iloc[-5:]/av50).max()
    upvol=any((df.c.iloc[i]>df.c.iloc[i-1]) and df.v.iloc[i]>=1.4*av50 for i in range(len(df)-5,len(df)))
    rng=lambda n: (df.h.iloc[-n:].max()-df.l.iloc[-n:].min())/df.l.iloc[-n:].min()
    r10,r20,r40,r60=rng(10),rng(20),rng(40),rng(60)
    ts=d["ts"]; ts2=d.get("ts2",{})
    NI=series(ts2,"annualNetIncomeCommonStockholders") or series(ts,"annualNetIncome")
    EQ=series(ts,"annualStockholdersEquity"); DEBT=series(ts,"annualTotalDebt"); FCF=series(ts,"annualFreeCashFlow")
    EBIT=series(ts,"annualEBIT") or series(ts,"annualOperatingIncome"); TA=series(ts,"annualTotalAssets"); CL=series(ts,"annualCurrentLiabilities")
    REV=series(ts2,"annualOperatingRevenue"); OPI=series(ts,"annualOperatingIncome"); SH=series(ts,"annualOrdinarySharesNumber"); CASH=series(ts,"annualCashAndCashEquivalents")
    QNI=series(ts2,"quarterlyNetIncomeCommonStockholders") or series(ts,"quarterlyNetIncome")
    yrs=sorted(set(NI)&set(EQ))
    roe={y:NI[y]/EQ[y] for y in yrs if EQ[y]>0}
    roce={y:EBIT[y]/(TA[y]-CL[y]) for y in sorted(set(EBIT)&set(TA)&set(CL)) if TA[y]-CL[y]>0}
    ly=max(EQ) if EQ else None
    de=(DEBT.get(ly,0)/EQ[ly]) if ly and EQ[ly]>0 else None
    shares=SH[max(SH)] if SH else None
    mcap=px*shares if shares else None
    nis=list(NI.values())
    def cagr(v):
        v=[x for x in v if x is not None]
        if len(v)<2 or v[0]<=0 or v[-1]<=0: return None
        return (v[-1]/v[0])**(1/(len(v)-1))-1
    ni_cagr=cagr(nis[-4:]); rev_cagr=cagr(list(REV.values())[-4:])
    ni_g1=(nis[-1]/nis[-2]-1) if len(nis)>=2 and nis[-2]>0 else None
    # quarterly yoy: latest quarter with a quarter 1y earlier
    qyoy=None; qacc=None
    qd=list(QNI.keys())
    for qq in reversed(qd):
        y0=str(int(qq[:4])-1)+qq[4:]
        if y0 in QNI and QNI[y0]>0: qyoy=QNI[qq]/QNI[y0]-1; break
    ttm=sum(list(QNI.values())[-4:]) if len(QNI)>=4 else (nis[-1] if nis else None)
    # if quarterly has gaps, fall back to annual
    if len(QNI)>=4:
        ks=list(QNI.keys())[-4:]
        span=(dt.date.fromisoformat(ks[-1])-dt.date.fromisoformat(ks[0])).days
        if span>300: ttm=nis[-1] if nis else None
    pe=(mcap/ttm) if (mcap and ttm and ttm>0) else None
    g=ni_cagr if ni_cagr is not None else ni_g1
    peg=(pe/(g*100)) if (pe and g and g>0) else None
    opm=(OPI[max(OPI)]/REV[max(REV)]) if OPI and REV and REV[max(REV)]>0 and max(OPI)==max(REV) else None
    dil=(list(SH.values())[-1]/list(SH.values())[0]-1) if len(SH)>=2 else None
    fcf_pos_all=all(v>0 for v in FCF.values()) if FCF else None
    netcash=(CASH.get(ly,0)-DEBT.get(ly,0)) if ly else None
    # Graham-style conservative IV (EPS*(8.5+2g)*4.4/Y), g capped 15, Y=India AAA ~7.3
    eps=(ttm/shares) if (ttm and shares) else None
    gg=min(max((g or 0)*100,0),15)
    iv=eps*(8.5+2*gg)*4.4/7.3 if eps and eps>0 else None
    rows.append(dict(sym=sym,name=d.get("name") or sym,sector=d.get("sector") or "n/a",industry=d.get("industry") or "n/a",asof=asof,px=px,h52=h52,l52=l52,
      d50=d50,d150=d150,d200=d200,d200_1m=d200_1m,av50=av50,vmax5=vmax5,upvol=upvol,rsraw=rsraw,ret12=ret(251),bh20=bh20,bl20=bl20,bh15=bh15,bl15=bl15,
      r10=r10,r20=r20,r40=r40,r60=r60,roe=roe,roce=roce,de=de,mcap=mcap,ni_cagr=ni_cagr,rev_cagr=rev_cagr,ni_g1=ni_g1,qyoy=qyoy,pe=pe,peg=peg,opm=opm,
      dil=dil,fcf_pos_all=fcf_pos_all,fcf_last=FCF[max(FCF)] if FCF else None,netcash=netcash,iv=iv,eps=eps,fy=ly,nyrs=len(roe),no_cl=not CL))
df=pd.DataFrame(rows)
df["rs"]=df.rsraw.rank(pct=True)*99
pd.to_pickle((df,mkt),"/tmp/base.pkl")
print(len(df), mkt); print(df[["sym","px","mcap","pe","peg","de","rs"]].head())
