import pandas as pd, numpy as np, json, urllib.request, csv, datetime as dt, os
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont("DV","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
from reportlab.lib.fonts import addMapping
addMapping("DV",0,0,"DV"); addMapping("DV",1,0,"DVB")
S,P,inv=pd.read_pickle('/tmp/final.pkl'); res=pd.read_pickle('/tmp/rules.pkl'); df,mkt=pd.read_pickle('/tmp/base.pkl')
hist=json.load(open('/tmp/hist.json'))
ASOF=df['asof'].iloc[0]
TECH={"O'Neil CAN SLIM","Minervini","Darvas","Livermore"}
HOLD={"Peter Lynch":"3-10 yrs","Philip Fisher":"10+ yrs","Buffett/Munger":"10+ yrs","O'Neil CAN SLIM":"Weeks-2 yrs","Darvas":"Weeks-months","Minervini":"Weeks-months","Jhunjhunwala":"5-20 yrs","Damani":"10+ yrs","Chris Mayer":"10-25 yrs","Livermore":"Days-months"}
EXIT={"Peter Lynch":"Exit if PEG>2, story breaks or growth slows sharply","Philip Fisher":"Exit only if thesis breaks / better idea","Buffett/Munger":"Exit if moat erodes, mgmt fails or far above IV","O'Neil CAN SLIM":"Book 20-25% (hold 8 wks if +20% in 3 wks)","Darvas":"Trail stop under each new box","Minervini":"Sell into strength or on 50 DMA break","Jhunjhunwala":"Exit if business/promoter quality changes or extreme valuation","Damani":"Rarely sell; only if thesis breaks","Chris Mayer":"Exit if ROCE falls or runway ends","Livermore":"Cut failed breakout fast; exit when trend breaks"}
def bse_px(sym):
    try:
        r=json.load(urllib.request.urlopen(urllib.request.Request('https://query1.finance.yahoo.com/v8/finance/chart/%s.BO?range=5d&interval=1d'%sym,headers={'User-Agent':'Mozilla/5.0'}),timeout=20))['chart']['result'][0]['meta']
        return r.get('regularMarketPrice')
    except Exception: return None
def f0(x): return "n/a" if x is None or (isinstance(x,float) and np.isnan(x)) else f"{x:,.0f}"
def f1(x): return "n/a" if x is None or (isinstance(x,float) and np.isnan(x)) else f"{x:,.1f}"
def pc(x): return "n/a" if x is None or (isinstance(x,float) and np.isnan(x)) else f"{x*100:.0f}%"
def levels(r, style_inv=None):
    tech = (style_inv in TECH) if style_inv else bool(set(r.which)&TECH)
    pivot=r.bh20; px=r.px
    if tech:
        if px>=pivot*1.05: buy=f"Extended: wait for pullback to ₹{f0(pivot)}-{f0(pivot*1.05)}"; ref=pivot*1.02
        elif px>=pivot: buy=f"Buy zone ₹{f0(pivot)}-{f0(pivot*1.05)} (above pivot)"; ref=px
        else: buy=f"Buy above ₹{f0(pivot*1.002)} on volume ≥1.4x avg"; ref=pivot*1.002
        if style_inv=="Darvas": sl=r.bl20*0.99
        elif style_inv=="Livermore": sl=max(r.bl20*0.99, ref*0.90)
        else: sl=max(r.bl20*0.995, ref*0.92)
        return dict(tech=True,buy=buy,ref=ref,sl=sl,slm="YES - mandatory",slp=1-sl/ref,tgt=f"₹{f0(ref*1.20)}-{f0(ref*1.25)} (+20-25%) or trail 50 DMA")
    lo=min(r.d50,px)
    return dict(tech=False,buy=f"Accumulate ₹{f0(lo)}-{f0(px)} in 2-3 tranches",ref=px,sl=r.d200*0.95,slm="Not mandatory (thesis-based exit)",slp=1-r.d200*0.95/px,tgt="No fixed target; hold while ROCE/growth intact")
RISK={
"VIJAYA":"Valuation rich (PE about 79); diagnostics price competition from large chains and online players; revenue concentrated in Telangana/AP. Wrong if: sales growth <15% or op margin <25% for 2 qtrs, or close below SL.",
"CARERATING":"Rating revenue tied to bond issuance cycle; SEBI regulatory risk; smaller than CRISIL/ICRA. Wrong if: profit growth <12% for a year or market share falls.",
"ENGINERSIN":"PSU with lumpy order inflow; depends on oil & gas / govt capex; FCF negative in at least one recent year. Wrong if: order book shrinks or margins fall; close below SL.",
"KFINTECH":"Revenue linked to market AUM; SEBI expense-ratio cuts squeeze RTA fees; latest quarter profit -3% yoy. Wrong if: growth stalls <12% or ROCE drops below 18%.",
"CAMS":"Same RTA risks as KFin: AUM-linked revenue, SEBI fee pressure. Wrong if: growth stalls <12% or ROCE drops.",
"BSE":"Earnings driven by equity derivatives volumes; any SEBI curb on F&O / weekly expiries is the main risk; PE about 57. Wrong if: derivatives premium turnover falls sharply; close below SL.",
"PARAS":"Very expensive (PE about 116) with ROE only about 12%; small-cap defence order lumpiness; momentum can reverse fast. Wrong if: breakout fails or close below SL.",
"PETRONET":"LNG volumes and regas tariffs, new terminal/petchem capex can pressure FCF; low growth (fails Lynch/Fisher). Wrong if: Dahej utilisation drops or close below SL.",
"ASTRAMICRO":"Defence electronics with lumpy orders and heavy working capital; PE high. Wrong if: orders slip, margins fall or close below SL.",
"MANKIND":"ROE fell to about 12% after the Bharat Serums acquisition (higher debt); integration and drug-price control risk. Wrong if: margins keep falling or close below SL.",
"EICHERMOT":"Royal Enfield faces new 350-500cc rivals; export and commodity cost risk; PE about 39. Wrong if: volume growth stalls or ROCE falls below 18%.",
}
OUT=os.environ.get("OUT","/mnt/project-files/screener/"); os.makedirs(OUT,exist_ok=True)
from reportlab.platypus import Flowable
from reportlab.lib.pagesizes import A4
# ---------- dark theme ----------
BG=colors.HexColor('#0B1437'); CARD=colors.HexColor('#141E4A'); CARD2=colors.HexColor('#101A42'); LINE=colors.HexColor('#2A3670')
TXT=colors.HexColor('#E6E9F5'); MUT=colors.HexColor('#A9B1D6'); RED=colors.HexColor('#FF6B6B'); GRN=colors.HexColor('#4ADE80')
GOLD=colors.HexColor('#F5C542'); ACC=colors.HexColor('#7C8CFF'); BADGE=colors.HexColor('#E5533D')
st=getSampleStyleSheet()
B=ParagraphStyle('b',parent=st['Normal'],fontName='DV',fontSize=8,leading=10.5,textColor=TXT)
SM=ParagraphStyle('s',parent=B,fontSize=6.4,leading=8,textColor=TXT)
MU=ParagraphStyle('mu',parent=B,fontSize=7.2,leading=9.5,textColor=MUT)
H1=ParagraphStyle('h1',parent=B,fontName='DVB',fontSize=20,leading=24,spaceAfter=6,textColor=colors.white)
H2=ParagraphStyle('h2',parent=B,fontName='DVB',fontSize=13,leading=16,spaceBefore=10,spaceAfter=6,textColor=colors.white)
def T(data,widths,hdr=None,fs=SM):
    d=[[Paragraph(str(c),fs) for c in row] for row in data]
    t=Table(d,colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),CARD2),('LINEBELOW',(0,0),(-1,-1),0.4,LINE),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[BG,CARD2]),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),3),('RIGHTPADDING',(0,0),(-1,-1),3),('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3)]))
    return t
def hdrrow(row): return ["<font color='#A9B1D6'><b>%s</b></font>"%c for c in row]
W=A4[0]-24*mm
def plan(r):
    """Trade-plan numbers in the RSI-60 report format."""
    L=levels(r)
    if L['tech']:
        buy=r.bh20*1.002; sl1=L['sl']; sl1lab=f"{(1-sl1/buy)*100:.0f}% rule"
    else:
        buy=r.px; sl1=buy*0.90; sl1lab="10%"
    gap=buy/r.px-1
    if L['tech'] and r.px>=buy*1.05: status="Extended (>5% above buy)"
    elif L['tech'] and r.px>=buy: status="Triggered (in buy zone)"
    elif abs(gap)<=0.10: status="Near (within 10%)"
    else: status="Far (over 10% away)"
    return dict(L=L,buy=buy,gap=gap,sl=[sl1,buy*0.80,buy*0.70],sllab=[sl1lab,"20%","30%"],t=[buy*1.5,buy*2,buy*3,buy*5],status=status,
                score=r.comp*10,must="YES" if L['tech'] else "No",buytxt=(f"{buy:,.1f}" if L['tech'] else f"<font size=5.5>Accumulate zone</font><br/>{min(r.d50,r.px):,.0f}-{r.px:,.0f}"))
def candles(sym,n=120):
    rr=json.load(open(f"/tmp/data/{sym}.json"))["chart"]["chart"]["result"][0]; q=rr["indicators"]["quote"][0]
    x=pd.DataFrame({"t":pd.to_datetime(rr["timestamp"],unit="s"),"o":q["open"],"h":q["high"],"l":q["low"],"c":q["close"]}).dropna()
    x["d50"]=x.c.rolling(50).mean(); x["d200"]=x.c.rolling(200).mean()
    return x.iloc[-n:].reset_index(drop=True)
class StockCard(Flowable):
    def __init__(self,k,r,bse,w=W,h=128*mm):
        super().__init__(); self.k,self.r,self.bse,self.w,self.h=k,r,bse,w,h; self.p=plan(r)
    def wrap(self,*a): return self.w,self.h
    def draw(self):
        c=self.canv; r=self.r; p=self.p; w,h=self.w,self.h
        c.setFillColor(CARD); c.setStrokeColor(LINE); c.roundRect(0,0,w,h,8,fill=1,stroke=1)
        y=h-12*mm
        c.setFillColor(colors.white); c.setFont("DVB",14); c.drawString(6*mm,y,r['name'].replace(' Limited','')[:46])
        badge=f"#{self.k} · Score {p['score']:.1f}/100"; bw=c.stringWidth(badge,"DVB",8)+8*mm
        c.setFillColor(BADGE); c.roundRect(w-6*mm-bw,y-2*mm,bw,7*mm,3.5*mm,fill=1,stroke=0)
        c.setFillColor(colors.white); c.setFont("DVB",8); c.drawCentredString(w-6*mm-bw/2,y,badge)
        c.setFillColor(MUT); c.setFont("DV",7.5)
        bse=f"BSE ₹{self.bse:,.2f}" if self.bse else "BSE: n/a"
        meta=f"NSE: {r.sym} · {bse} · {r.industry} · Mcap ₹{r.mcap/1e7:,.0f} Cr · {', '.join(r.which)}"
        while c.stringWidth(meta,"DV",7.5)>w-12*mm: meta=meta[:-2]
        c.drawString(6*mm,y-6*mm,meta)
        # four boxes
        bx=6*mm; by=h-58*mm; bh=40*mm; gap=3*mm; bw=(w-12*mm-3*gap)/4
        def box(i,hl=False):
            x=bx+i*(bw+gap); c.setFillColor(CARD2); c.setStrokeColor(ACC if hl else LINE); c.setLineWidth(1.4 if hl else 0.6)
            c.roundRect(x,by,bw,bh,6,fill=1,stroke=1); c.setLineWidth(0.6); return x
        x=box(0); c.setFillColor(MUT); c.setFont("DV",7.5); c.drawString(x+4*mm,by+bh-7*mm,f"CMP ({ASOF})")
        c.setFillColor(colors.white); c.setFont("DVB",16); c.drawString(x+4*mm,by+bh-16*mm,f"₹{r.px:,.1f}")
        c.setFillColor(MUT); c.setFont("DV",7); c.drawString(x+4*mm,by+bh-23*mm,p['status'])
        c.drawString(x+4*mm,by+10*mm,f"50 DMA ₹{r.d50:,.0f}"); c.drawString(x+4*mm,by+5*mm,f"200 DMA ₹{r.d200:,.0f}")
        x=box(1,True)
        if p['L']['tech']:
            c.setFillColor(MUT); c.setFont("DV",7.5); c.drawString(x+4*mm,by+bh-7*mm,"Buy above (pivot)")
            c.setFillColor(colors.white); c.setFont("DVB",16); c.drawString(x+4*mm,by+bh-16*mm,f"₹{p['buy']:,.1f}")
            c.setFillColor(MUT); c.setFont("DV",7); c.drawString(x+4*mm,by+bh-23*mm,f"{p['gap']*100:+.1f}% from CMP")
            c.drawString(x+4*mm,by+6*mm,"on volume ≥1.4x 50-day avg")
        else:
            c.setFillColor(MUT); c.setFont("DV",7.5); c.drawString(x+4*mm,by+bh-7*mm,"Accumulate zone")
            c.setFillColor(colors.white); c.setFont("DVB",12.5); c.drawString(x+4*mm,by+bh-16*mm,f"₹{min(r.d50,r.px):,.0f}-{r.px:,.0f}")
            c.setFillColor(MUT); c.setFont("DV",7); c.drawString(x+4*mm,by+bh-23*mm,"2-3 tranches, 50 DMA to CMP")
            c.drawString(x+4*mm,by+6*mm,"long-term quality pick")
        x=box(2); c.setFont("DV",7.5)
        for i,(lab,v) in enumerate(zip(p['sllab'],p['sl'])):
            yy=by+bh-8*mm-i*7*mm; c.setFillColor(MUT); c.drawString(x+4*mm,yy,f"SL{i+1} {lab}"); c.setFillColor(RED); c.setFont("DVB",8); c.drawRightString(x+bw-4*mm,yy,f"₹{v:,.1f}"); c.setFont("DV",7.5)
        c.setFillColor(RED if p['must']=="YES" else MUT); c.setFont("DVB",7.5)
        c.drawString(x+4*mm,by+5*mm,"SL1 MANDATORY" if p['must']=="YES" else "SL not mandatory")
        x=box(3); c.setFont("DV",7.5)
        for i,(lab,v) in enumerate(zip(["T1 1.5x","T2 2x","T3 3x","T4 5x"],p['t'])):
            yy=by+bh-8*mm-i*7*mm; c.setFillColor(MUT); c.drawString(x+4*mm,yy,lab); c.setFillColor(GRN); c.setFont("DVB",8); c.drawRightString(x+bw-4*mm,yy,f"₹{v:,.1f}"); c.setFont("DV",7.5)
        c.setFillColor(MUT); c.setFont("DV",6.3); c.drawString(x+4*mm,by+5*mm,"reference levels, not forecasts")
        # chart
        cx,cy,cw,ch=6*mm,14*mm,w-12*mm,by-cy-4*mm if False else (by-18*mm)
        x_=candles(r.sym); lo=min(x_.l.min(),p['sl'][0],x_.d50.min(),x_.d200.min())*0.98; hi=max(x_.h.max(),p['buy'],x_.d50.max(),x_.d200.max())*1.02
        Y=lambda v: cy+(v-lo)/(hi-lo)*ch
        c.setStrokeColor(LINE); c.setLineWidth(0.3)
        for g in np.linspace(lo,hi,5):
            c.line(cx+12*mm,Y(g),cx+cw,Y(g)); c.setFillColor(MUT); c.setFont("DV",5.5); c.drawString(cx,Y(g)-1.5,f"{g:,.0f}")
        n=len(x_); step=(cw-14*mm)/n; x0=cx+13*mm
        for i,row in x_.iterrows():
            xx=x0+i*step+step/2; up=row.c>=row.o; col=GRN if up else RED
            c.setStrokeColor(col); c.setLineWidth(0.5); c.line(xx,Y(row.l),xx,Y(row.h))
            c.setFillColor(col); bt,bb=Y(max(row.o,row.c)),Y(min(row.o,row.c)); c.rect(xx-step*0.32,bb,step*0.64,max(bt-bb,0.4),fill=1,stroke=0)
        for col_,key in [(GOLD,"d50"),(ACC,"d200")]:
            pts=[(x0+i*step+step/2,Y(v)) for i,v in enumerate(x_[key]) if v==v]
            c.setStrokeColor(col_); c.setLineWidth(0.7)
            for a,b in zip(pts,pts[1:]): c.line(a[0],a[1],b[0],b[1])
        c.setDash(3,2); c.setLineWidth(0.8)
        c.setStrokeColor(ACC); c.line(x0,Y(p['buy']),cx+cw,Y(p['buy'])); c.setStrokeColor(RED); c.line(x0,Y(p['sl'][0]),cx+cw,Y(p['sl'][0])); c.setDash()
        c.setFont("DVB",6.5); c.setFillColor(ACC); c.drawString(x0+2*mm,Y(p['buy'])+1.5,("Buy above " if p['L']['tech'] else "CMP ")+f"{p['buy']:,.0f}")
        c.setFillColor(RED); c.drawString(x0+2*mm,Y(p['sl'][0])-7,f"SL1 {p['sl'][0]:,.0f}")
        c.setFillColor(MUT); c.setFont("DV",6); c.drawRightString(cx+cw,cy-4*mm,f"Last {n} sessions to {ASOF} · gold = 50 DMA · blue = 200 DMA")
        c.setFont("DV",6.6); c.setFillColor(TXT)
        risk=RISK.get(r.sym,"")
        from reportlab.lib.utils import simpleSplit
        for i,ln in enumerate(simpleSplit("Risk: "+risk,"DV",6.6,w-12*mm)[:2]): c.drawString(6*mm,7.5*mm-i*3*mm,ln)
story=[]
favs=[]
rows_plan=[]
bsemap={}
for k,(_,r) in enumerate(P.iterrows(),1):
    bsemap[r.sym]=bse_px(r.sym)
Pp=P.copy(); Pp['score']=Pp.comp*10
order=Pp.sort_values('score',ascending=False)
story.append(Paragraph("Best NSE + BSE ideas from 10 legendary investors' rules",H1))
story.append(Paragraph(f"Week of {dt.date.today().isoformat()}. {len(df)} liquid NSE/BSE stocks scanned against the buy rules of Lynch, Fisher, Buffett/Munger, O'Neil, Darvas, Minervini, Jhunjhunwala, Damani, Mayer and Livermore. Top 10 in an uptrend (above 200 DMA), max 2 per sector, scored out of 100 (= share of all 10 investors' rules passed). Nifty 50 {mkt['nifty']:,.0f} - market {'in uptrend' if mkt['up'] else 'in downtrend'}.",B))
story.append(Paragraph(f"Prices to {ASOF}, Yahoo Finance. Research ideas, not investment advice. Targets are reference levels, not forecasts.",MU))
near=[ (k,r) for k,(_,r) in enumerate(order.iterrows(),1) if plan(r)['status'].startswith(("Near","Triggered"))]
fav=near[:2] if len(near)>=2 else [(k,r) for k,(_,r) in enumerate(order.iterrows(),1)][:2]
story.append(Paragraph("My 2 favourites this week",H2))
class FavCard(Flowable):
    def __init__(self,r,w,h=40*mm): super().__init__(); self.r,self.w,self.h=r,w,h; self.p=plan(r)
    def wrap(self,*a): return self.w,self.h
    def draw(self):
        c=self.canv; r=self.r; p=self.p
        c.setFillColor(CARD2); c.setStrokeColor(GOLD); c.setLineWidth(1.4); c.roundRect(0,0,self.w,self.h,7,fill=1,stroke=1)
        c.setFillColor(GOLD); c.setFont("DVB",11); c.drawString(5*mm,self.h-9*mm,"★ "+r['name'].replace(' Limited','')[:30])
        c.setFillColor(MUT); c.setFont("DV",7); c.drawString(5*mm,self.h-14*mm,f"{r.sym}.NS · score {p['score']:.1f} · {', '.join(r.which)}"[:70])
        c.setFillColor(TXT); c.setFont("DV",8)
        bt=f"Buy above ₹{p['buy']:,.1f}" if p['L']['tech'] else f"Accumulate ₹{min(r.d50,r.px):,.0f}-{r.px:,.0f}"
        c.drawString(5*mm,self.h-20*mm,f"CMP ₹{r.px:,.1f} · {bt} ({p['status'].split(' (')[0]})")
        c.drawString(5*mm,self.h-25.5*mm,"SL ₹"+" / ".join(f"{v:,.1f}" for v in p['sl'])+("  (SL1 mandatory)" if p['must']=="YES" else "  (not mandatory)"))
        c.drawString(5*mm,self.h-31*mm,"Targets ₹"+" / ".join(f"{v:,.0f}" for v in p['t']))
        c.setFillColor(MUT); c.setFont("DV",6.6)
        roe=list(r.roe.values())[-1] if r.roe else None
        c.drawString(5*mm,4.5*mm,f"{abs(p['gap'])*100:.1f}% {'below' if p['gap']>0 else 'above'} buy level, ROE {pc(roe)}, D/E {f1(r.de)}, latest qtr profit {pc(r.qyoy)}, RS {r.rs:.0f}"[:90])
fw=(W-4*mm)/2
ft=Table([[FavCard(fav[0][1],fw),FavCard(fav[1][1],fw)]],colWidths=[fw+2*mm,fw+2*mm]); ft.setStyle(TableStyle([('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),0)]))
story.append(ft)
story.append(Paragraph("Trade plan at a glance (₹)",H2))
fx=lambda v: f"{v:,.0f}" if v>=1000 else f"{v:,.1f}"
rows=[hdrrow(["Stock","Scr","CMP","Buy above","SL1 rule","SL2 20%","SL3 30%","T1 1.5x","T2 2x","T3 3x","T4 5x","SL must?","Status"])]
favsyms={f[1].sym for f in fav}
csvrows=[]
for k,(_,r) in enumerate(order.iterrows(),1):
    p=plan(r); L=p['L']; b=bsemap[r.sym]
    star="<font color='#F5C542'>★</font> " if r.sym in favsyms else ""
    rows.append([f"{star}{r['name'].replace(' Limited','')}<br/><font color='#A9B1D6'>{r.sym}.NS</font>",f"{p['score']:.1f}",f"{r.px:,.1f}",f"<b>{p['buytxt']}</b>"]+
        [f"<font color='#FF6B6B'>{fx(v)}</font>" for v in p['sl']]+[f"<font color='#4ADE80'>{fx(v)}</font>" for v in p['t']]+
        [("<font color='#FF6B6B'><b>YES</b></font>" if p['must']=="YES" else "No"),p['status']])
    hold=HOLD[[i for i in r.which if i in TECH][0]] if L['tech'] else HOLD[r.which[0]]
    csvrows.append(dict(rank=k,stock=r['name'],nse_code=r.sym,nse_cmp=round(r.px,2),bse_cmp=b,asof=ASOF,mcap_cr=round(r.mcap/1e7),sector=r.sector,rule_sets_passed="; ".join(r.which),score=round(p['score'],1),style="Breakout" if L['tech'] else "Long-term",buy_level=L['buy'],buy_above=round(p['buy'],1),sl_mandatory="Yes" if L['tech'] else "No",stop_loss=round(L['sl'],1),sl1=round(p['sl'][0],1),sl2=round(p['sl'][1],1),sl3=round(p['sl'][2],1),t1=round(p['t'][0],1),t2=round(p['t'][1],1),t3=round(p['t'][2],1),t4=round(p['t'][3],1),status=p['status'],target_exit=L['tgt'],holding=hold,
        roe_latest=round(list(r.roe.values())[-1],3) if r.roe else None,roce_latest=round(list(r.roce.values())[-1],3) if r.roce else None,pe=round(r.pe,1) if r.pe==r.pe else None,de=round(r.de,2) if r.de==r.de else None,rs_rank=round(r.rs)))
story.append(T(rows,[31*mm,9*mm,13*mm,19*mm,12*mm,12*mm,12*mm,12*mm,12*mm,12*mm,12*mm,10*mm,20*mm]))
story.append(Spacer(1,3))
story.append(Paragraph("SL1 = the investor-rule stop: for breakout picks (O'Neil/Minervini/Darvas/Livermore) it is max(8% below entry, under the 20-day box low) and is <b>mandatory</b>; for long-term quality picks (Buffett/Fisher/Mayer/Lynch/Damani) exits are thesis-based, so stops are a reference only. SL2/SL3 and T1-T4 follow the 20/30% and 1.5x-5x ladder. Buy above = prior 20-session high (pivot) + 0.2%; only valid on volume ≥1.4x the 50-day average. Status: Near = CMP within 10% of the buy level.",MU))
story.append(PageBreak())
for k,(_,r) in enumerate(order.iterrows(),1):
    story.append(StockCard(k,r,bsemap[r.sym])); story.append(Spacer(1,6*mm))
story.append(PageBreak())
story.append(Paragraph("Key numbers, risks and what would prove each pick wrong",H2))
rows=[hdrrow(["Stock","ROE FY23-26","ROCE","D/E","Sales CAGR","Profit CAGR","Qtr profit yoy","PE","PEG","RS","Risks / thesis breaker"])]
for _,r in order.iterrows():
    rows.append([f"<b>{r.sym}</b>"," / ".join(pc(v) for v in r.roe.values()),pc(list(r.roce.values())[-1]) if r.roce else "n/a",f1(r.de) if r.sector!="Financial Services" else "n/a",pc(r.rev_cagr),pc(r.ni_cagr),pc(r.qyoy),f1(r.pe),f1(r.peg),f0(r.rs),RISK.get(r.sym,"")])
story.append(T(rows,[21*mm,24*mm,10*mm,9*mm,11*mm,11*mm,12*mm,10*mm,9*mm,8*mm,61*mm]))
story.append(Paragraph(f"Fundamentals: latest fiscal year in source (mostly FY ending Mar-2026). Profit growth is the EPS-growth proxy. RS = percentile of weighted 3/6/9/12-month return within the {len(df)}-stock universe.",MU))
story.append(PageBreak()); story.append(Paragraph("Rule pass-count table - stocks appearing under multiple investors",H2))
S2=S.sort_values(['full','comp'],ascending=False).head(25)
short={"Peter Lynch":"Lyn","Philip Fisher":"Fis","Buffett/Munger":"Buf","O'Neil CAN SLIM":"ONe","Darvas":"Dar","Minervini":"Min","Jhunjhunwala":"RJ","Damani":"RKD","Chris Mayer":"May","Livermore":"Liv"}
rows=[hdrrow(["Stock","Sector","CMP ₹"]+[short[i] for i in inv]+["Full passes","Score"])]
for _,r in S2.iterrows():
    cells=[]
    for i in inv:
        n=len(res[r.sym][i]); p=r[i+'_p']
        cells.append(("<b><font color='#4ADE80'>✔ %d/%d</font></b>" if r[i+'_all'] else "%d/%d")%(p,n))
    rows.append([r.sym,r.sector,f"{r.px:,.1f}"]+cells+[int(r.full),f"{r.comp:.1f}"])
story.append(T(rows,[20*mm,26*mm,13*mm]+[11*mm]*10+[9*mm,8*mm]))
story.append(Paragraph("✔ = all evaluable rules of that investor passed (needs at least N-1 rules with data). x/y = rules passed / rules in set. Lyn=Lynch, Fis=Fisher, Buf=Buffett/Munger, ONe=O'Neil, Dar=Darvas, Min=Minervini, RJ=Jhunjhunwala, RKD=Damani, May=Mayer, Liv=Livermore.",SM))
story.append(PageBreak())
# Task B: per investor top 10
story.append(Paragraph("Top 10 current candidates per investor",H2))
for i in inv:
    sub=S.copy()
    sub['p']=sub[i+'_p']; n=len(next(iter(res.values()))[i])
    tb = 'rs' if i in TECH else 'comp'
    sub=sub.sort_values(['p',i+'_all',tb],ascending=False).head(10)
    rows=[hdrrow(["Stock","NSE code","Mcap ₹ cr","CMP ₹","Rules passed","Rules failed / n/a","Entry trigger","Stop-loss","Target / exit rule","Holding"])]
    for _,r in sub.iterrows():
        o=res[r.sym][i]; L=levels(r,i)
        passed="; ".join(a for a,v in o if v); failed="; ".join(a+(" (n/a)" if v is None else "") for a,v in o if not v)
        esc=lambda x:x.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        rows.append([r['name'].replace(' Limited',''),r.sym,f0(r.mcap/1e7),f"{r.px:,.1f}",f"<b>{r.p}/{n}</b> {esc(passed)}",esc(failed) or "-",L['buy'],(f"₹{f0(L['sl'])} (mandatory)" if L['tech'] else "Thesis-based (not mandatory)"),EXIT[i],HOLD[i]])
    story.append(KeepTogether([Paragraph(f"<b>{i}</b>",B),T(rows,[23*mm,17*mm,11*mm,11*mm,33*mm,21*mm,22*mm,14*mm,24*mm,10*mm]),Spacer(1,5)]))
story.append(PageBreak())
story.append(Paragraph("Verification of the investors' example stocks",H2))
H={(h['inv'],h['sym'].split('.')[0]):h for h in hist}
def hx(inv_,s):
    h=H.get((inv_,s)); return (h['entry'],h['exit'],f"{h['mult']:,.0f}x") if h and 'mult' in h else None
ex=[
("Peter Lynch","Fannie Mae","Bought for Magellan in the 1980s (his largest holding); per One Up on Wall Street.","n/a","Not confirmed with price data here (now OTC, in conservatorship since 2008)."),
("Peter Lynch","Dunkin' Donuts","Cited by Lynch as a tenbagger in his books.","n/a","Cannot confirm - company was taken private in 1990; no price data."),
("Philip Fisher","Motorola","Bought 1955, reportedly held until his death in 2004.",("Jan-1985","Mar-2004","8x (1985-2004 only)"),"Partly confirmed: Yahoo data starts 1985, so the 1955 entry multiple cannot be checked."),
("Philip Fisher","Texas Instruments","Bought ~1955 per his writings; exit date not confirmed.",hx("Fisher","TXN"),"Entry/exit not confirmed; multiple shown is Dec-1984 to now only."),
("Buffett/Munger","Coca-Cola","Berkshire bought 1988-89; still held.",hx("Buffett","KO"),"Confirmed holding; multiple is dividend-adjusted total return since Oct-1988."),
("Buffett/Munger","Apple","First bought Q1-2016 (13F May-2016); large trims 2023-25.",hx("Buffett","AAPL"),"Confirmed; Berkshire's realised multiple differs because of trims."),
("O'Neil","Syntex","1963 trade described in How to Make Money in Stocks.","n/a","Not confirmed - no price data (acquired by Roche 1994)."),
("O'Neil","Xerox","Cited as a 1960s CAN SLIM model stock.","n/a","Cannot confirm his personal entry/exit."),
("Darvas","Texas Gulf Sulphur; E.L. Bruce","1950s trades in How I Made $2,000,000 in the Stock Market.","n/a","Not confirmed with data - pre-electronic records."),
("Minervini","-","No documented trade verified.","n/a","Not shown: no primary source could be fetched and cited in this run. Do not rely on unverified claims."),
("Jhunjhunwala","Titan","Bought ~2002-03; held until his death (Aug-2022).",hx("Jhunjhunwala","TITAN"),"Confirmed widely reported; entry month approximate."),
("Jhunjhunwala","CRISIL","Long-term holding from mid-2000s (entry date approximate).",hx("Jhunjhunwala","CRISIL"),"Holding confirmed; entry period approximate (sources vary)."),
("Damani","Avenue Supermarts (DMart)","Founder/promoter; listed Mar-2017.",hx("Damani","DMART"),"Confirmed; multiple is from IPO-month close (his cost is far lower)."),
("Damani","VST Industries","Stake built in the 2000s (entry approximate).",hx("Damani","VSTIND"),"Holding confirmed; entry approximate."),
("Chris Mayer","Home Depot","Example in 100 Baggers (IPO 1981).",hx("Mayer","HD"),"Confirmed 100-bagger; data from Dec-1984."),
("Chris Mayer","Monster Beverage (Hansen)","Example in 100 Baggers (from mid-1990s).",hx("Mayer","MNST"),"Confirmed 100-bagger."),
("Livermore","Union Pacific; Anaconda Copper","1906-08 trades in Reminiscences of a Stock Operator.","n/a","Not confirmed with data - pre-1985 history unavailable."),
]
rows=[hdrrow(["Investor","Example","Public account (entry / holding)","Entry → exit used","Multiple (Yahoo adj. close)","Verification status"])]
for a,b,c,d,e in ex:
    if isinstance(d,tuple): rows.append([a,b,c,f"{d[0]} → {d[1]}",d[2],e])
    else: rows.append([a,b,c,"n/a","n/a",e])
story.append(T(rows,[20*mm,24*mm,46*mm,26*mm,18*mm,52*mm]))
story.append(Paragraph("Multiples use Yahoo Finance split- and dividend-adjusted monthly closes; they approximate the stock's move over the period, not the investor's actual realised return. Western examples are for calibration only.",SM))
story.append(Paragraph("Method notes - how each rule was turned into data",H2))
notes=["<b>Lynch</b>: PEG = TTM P/E ÷ 3-yr profit CAGR; D/E < 0.5 (skipped for banks/NBFCs); profit growth ≥ 20%; mcap < ₹1 lakh cr. 'Understandable business' is judgment - not scored.",
"<b>Fisher</b>: 3-yr sales CAGR ≥ 15%; op margin ≥ 15%; share count up < 5% in 3 yrs; profit growth ≥ 12%. R&D and management quality: data not available - not scored.",
"<b>Buffett/Munger</b>: ROE & ROCE > 15% in every year available (only 4 yrs in source, not 10); D/E < 0.5; FCF positive all years; price < conservative intrinsic value = EPS × (8.5 + 2g) × 4.4 / 7.3 (Graham, India AAA yield ~7.3%, g capped 15%). Moat: judgment.",
"<b>O'Neil</b>: latest quarter profit yoy > 25%; latest annual profit growth > 25%; within 15% of 52w high; RS ≥ 80; Nifty above 50 & 200 DMA; an up-day in last 5 sessions with volume ≥ 1.4× 50-day average. Institutional buying: data not available.",
"<b>Darvas</b>: 20-day range ≤ 12% with box top within 6% of 52w high; breakout = close above prior 20-day high on ≥ 1.4× volume.",
"<b>Minervini</b>: all 7 price conditions of the Trend Template (RS ≥ 70); EPS accelerating = latest qtr growth > 3-yr CAGR and > 15%; VCP = 10-day range < 20-day < 40-day and ≤ 10%.",
"<b>Jhunjhunwala</b>: consumer / financial / healthcare sector; mcap > ₹20k cr; ROE > 15%; op margin ≥ 15%; price 10-30% below 52w high (buy on correction). Promoter strength: judgment.",
"<b>Damani</b>: simple-business sectors; FCF positive all years; D/E < 0.3; ROE > 15%; mcap < ₹25k cr (low attention). <b>Mayer</b>: ROCE & ROE > 18%; sales CAGR ≥ 15%; mcap < ₹25k cr. <b>Livermore</b>: price > 50 DMA > 200 DMA; 40-day range ≤ 20%; at/above 20-day pivot; volume confirmation."]
for n_ in notes: story.append(Paragraph(n_,SM))
story.append(Paragraph("Limitations",H2))
lim=f"<b>Universe:</b> {len(df)} liquid stocks, not all ~5,000 NSE/BSE listings (the full NSE list was not downloadable from this environment); small illiquid names are excluded. <b>Data depth:</b> only 4 annual and ~5 quarterly periods were available, so the Buffett '10-year ROE' and Fisher/Mayer long-run tests use 4 years. Yahoo 'total debt' includes leases (and gold loans for jewellers), which can overstate D/E. <b>Survivorship bias:</b> the universe is today's listed winners; example stocks are famous because they succeeded. <b>Liquidity risk:</b> small caps like PARAS/ASTRAMICRO can gap through stops. <b>Qualitative rules</b> (moat, management, promoter quality) are not scored. <b>Past results do not predict future results.</b> Prices move daily - refresh CMP before any decision."
story.append(Paragraph(lim,SM))
story.append(Paragraph("CSV (top 10) - also attached as top10_picks.csv",H2))
keys=list(csvrows[0].keys())
csvtxt=[",".join(keys)]+[",".join('"%s"'%str(c.get(k,"")).replace('"',"'") for k in keys) for c in csvrows]
for line in csvtxt: story.append(Paragraph(line.replace("&","&amp;").replace("<","&lt;"),ParagraphStyle('m',parent=SM,fontName='DV',fontSize=5,leading=6.2)))
doc=SimpleDocTemplate(OUT+f"Top10_Investor_Rules_NSE_BSE_{ASOF.replace('-','')}.pdf",pagesize=A4,leftMargin=12*mm,rightMargin=12*mm,topMargin=10*mm,bottomMargin=10*mm,title="10 Investor Rules - NSE/BSE Top 10",author="Claude (research)")
def foot(c,d):
    c.setFillColor(BG); c.rect(0,0,A4[0],A4[1],fill=1,stroke=0)
    c.setFont("DV",6.5); c.setFillColor(MUT)
    c.drawString(12*mm,6*mm,f"Educational research only - not investment advice. Data: Yahoo Finance (NSE/BSE), as of {ASOF}. Page {d.page}")
doc.build(story,onFirstPage=foot,onLaterPages=foot)
with open(OUT+"top10_picks.csv","w",newline="") as fh:
    w=csv.DictWriter(fh,fieldnames=keys); w.writeheader(); w.writerows(csvrows)
# full screen csv
allrows=[]
for _,r in S.iterrows():
    d={"nse_code":r.sym,"name":r['name'],"sector":r.sector,"cmp":round(r.px,2),"mcap_cr":round(r.mcap/1e7) if r.mcap==r.mcap else None,"full_passes":int(r.full),"score":round(r.comp,2)}
    for i in inv: d[i]=f"{r[i+'_p']}/{len(res[r.sym][i])}"+(" PASS" if r[i+'_all'] else "")
    allrows.append(d)
pd.DataFrame(allrows).sort_values(['full_passes','score'],ascending=False).to_csv(OUT+"full_screen_all_stocks.csv",index=False)
for c in csvrows: print(c['nse_code'],c['nse_cmp'],c['bse_cmp'],c['buy_level'],c['sl_mandatory'],c['stop_loss'])
