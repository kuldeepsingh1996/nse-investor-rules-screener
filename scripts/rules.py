import pandas as pd, numpy as np, json
df,mkt=pd.read_pickle("/tmp/base.pkl")
CR=1e7
def nn(x): return x is not None and not (isinstance(x,float) and np.isnan(x))
# banks/NBFCs: Yahoo reports no current liabilities for them, so use that when the sector lookup failed
FIN=lambda r: r.sector=="Financial Services" or (r.sector=="n/a" and bool(r.no_cl))
THEME={"Consumer Cyclical","Consumer Defensive","Financial Services","Healthcare"}
SIMPLE={"Consumer Defensive","Consumer Cyclical","Industrials","Basic Materials"}
def R(name, val): return (name, None if val is None else bool(val))
def rules(r):
    mc=r.mcap/CR if nn(r.mcap) else None
    roe=list(r.roe.values()); roce=list(r.roce.values())
    de_ok=None if FIN(r) or not nn(r.de) else r.de<0.5
    g=r.ni_cagr if nn(r.ni_cagr) else None
    near_hi=(r.h52-r.px)/r.h52
    above_lo=r.px/r.l52-1
    tt=[r.px>r.d150 and r.px>r.d200, r.d150>r.d200, r.d200>r.d200_1m, r.px>r.d50, above_lo>=0.30, near_hi<=0.25, r.rs>=70]
    tight_box = r.r20<=0.12 and (r.h52-r.bh20)/r.h52<=0.06
    darvas_bo = r.px>r.bh20 and r.upvol
    vcp = r.r10<r.r20<r.r40 and r.r10<=0.10
    pivot_bo = r.px>=r.bh20*0.995
    eps_acc = nn(r.qyoy) and nn(g) and r.qyoy>g and r.qyoy>0.15
    out={
    "Peter Lynch":[R("PEG<=1",r.peg<=1 if nn(r.peg) else None),R("D/E<0.5",de_ok),R("EPS growth>=20%",g>=0.20 if nn(g) else None),R("Small/mid cap (<Rs1L cr)",mc<100000 if mc else None)],
    "Philip Fisher":[R("Sales growth>=15% (3y CAGR)",r.rev_cagr>=0.15 if nn(r.rev_cagr) else None),R("Op margin>=15%",r.opm>=0.15 if nn(r.opm) else None),R("No heavy dilution (<5% in 3y)",r.dil<0.05 if nn(r.dil) else None),R("Profit growth>=12%",g>=0.12 if nn(g) else None)],
    "Buffett/Munger":[R("ROE>15% every yr available",min(roe)>0.15 if roe else None),R("ROCE>15% every yr",(min(roce)>0.15 if roce else None) if not FIN(r) else None),R("Low debt (D/E<0.5)",de_ok),R("FCF positive all yrs",None if FIN(r) else r.fcf_pos_all),R("Price<conservative IV",r.px<r.iv if nn(r.iv) else False)],
    "O'Neil CAN SLIM":[R("Qtr EPS yoy>25%",r.qyoy>0.25 if nn(r.qyoy) else None),R("Annual EPS growth>25%",(r.ni_g1>0.25 if nn(r.ni_g1) else None)),R("Within 15% of 52w high",near_hi<=0.15),R("RS rank>=80",r.rs>=80),R("Market uptrend (Nifty>50&200DMA)",mkt["up"]),R("Volume >=40% above avg on up day (5d)",r.upvol)],
    "Darvas":[R("Tight box (20d range<=12%) near 52w high",tight_box),R("Breakout above box on volume",darvas_bo)],
    "Minervini":[R("Trend template 7/7",all(tt)),R("EPS accelerating",eps_acc),R("VCP tightening",vcp)],
    "Jhunjhunwala":[R("India consumption/finance/health theme",r.sector in THEME),R("Market leader (mcap>Rs20k cr)",mc>20000 if mc else None),R("ROE>15% latest",roe[-1]>0.15 if roe else None),R("Pricing power (op margin>=15% or financial)",True if FIN(r) else (r.opm>=0.15 if nn(r.opm) else None)),R("Buying on correction (10-30% off high)",0.10<=near_hi<=0.30)],
    "Damani":[R("Simple business sector",r.sector in SIMPLE),R("FCF positive all yrs",None if FIN(r) else r.fcf_pos_all),R("Strong B/S (D/E<0.3 or net cash)",None if FIN(r) else ((r.de<0.3) if nn(r.de) else None)),R("ROE>15% latest",roe[-1]>0.15 if roe else None),R("Low attention (mcap<Rs25k cr)",mc<25000 if mc else None)],
    "Chris Mayer":[R("ROCE>18% latest",(roce[-1]>0.18 if roce else None) if not FIN(r) else None),R("ROE>18% latest",roe[-1]>0.18 if roe else None),R("Runway: sales CAGR>=15%",r.rev_cagr>=0.15 if nn(r.rev_cagr) else None),R("Small cap (<Rs25k cr)",mc<25000 if mc else None)],
    "Livermore":[R("Uptrend (px>50>200 DMA)",r.px>r.d50>r.d200),R("Consolidation (40d range<=20%)",r.r40<=0.20),R("Breakout at pivot",pivot_bo),R("Volume confirmation",r.upvol)],
    }
    return out
res={}
for _,r in df.iterrows():
    res[r.sym]=rules(r)
pd.to_pickle(res,"/tmp/rules.pkl")
inv=list(next(iter(res.values())).keys())
summ=[]
for s,o in res.items():
    row={"sym":s}
    for i in inv:
        ev=[v for _,v in o[i] if v is not None]; p=sum(ev)
        row[i+"_p"]=p; row[i+"_n"]=len(ev); row[i+"_all"]= len(ev)>=max(2,len(o[i])-1) and p==len(ev)
    summ.append(row)
S=pd.DataFrame(summ)
for i in inv: print(f"{i:18s} full-pass: {S[i+'_all'].sum():3d}  ", list(S[S[i+'_all']].sym)[:25])
S.to_pickle("/tmp/summ.pkl")
