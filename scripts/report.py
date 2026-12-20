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
OUT=os.environ.get("OUT","/mnt/project-files/screener/")
st=getSampleStyleSheet()
B=ParagraphStyle('b',parent=st['Normal'],fontName='DV',fontSize=7.6,leading=9.6)
SM=ParagraphStyle('s',parent=B,fontSize=6.6,leading=8)
H1=ParagraphStyle('h1',parent=st['Title'],fontName='DVB',fontSize=16,leading=20,spaceAfter=4)
H2=ParagraphStyle('h2',parent=st['Heading2'],fontName='DVB',fontSize=11.5,leading=14,spaceBefore=6,spaceAfter=4,textColor=colors.HexColor('#1F3A5F'))
def T(data,widths,hdr=colors.HexColor('#1F3A5F'),fs=SM):
    d=[[Paragraph(str(c),fs) for c in row] for row in data]
    t=Table(d,colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),hdr),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),0.3,colors.HexColor('#B0B7C3')),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F2F5F9')]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),3),('RIGHTPADDING',(0,0),(-1,-1),3)]))
    for i in range(len(data[0])): pass
    return t
def hdrrow(row): return ["<font color='white'><b>%s</b></font>"%c for c in row]
story=[]
W=landscape(A4)[0]-24*mm
story.append(Paragraph("10 Legendary Investor Rules - NSE/BSE Screen & Top 10 Ideas",H1))
story.append(Paragraph(f"<b>Prices (CMP) as of close {ASOF}</b> &nbsp;|&nbsp; Report generated {dt.date.today().strftime("%d-%b-%Y")} &nbsp;|&nbsp; Universe: {len(df)} liquid NSE/BSE stocks (Nifty 200 + popular mid/small caps) &nbsp;|&nbsp; Nifty 50: {mkt['nifty']:,.0f} (50 DMA {mkt['n50']:,.0f}, 200 DMA {mkt['n200']:,.0f}) - market in <b>{'uptrend' if mkt['up'] else 'downtrend'}</b>.",B))
story.append(Paragraph("<b>Educational research only - not investment advice.</b> Sources: Yahoo Finance chart API (NSE '.NS' and BSE '.BO' prices, daily OHLCV) and Yahoo Finance fundamentals-timeseries (company filings, FY2023-FY2026 annual + last 5 quarters). Every number below comes from those sources; 'n/a' = data not available. Verify on NSE/BSE/Screener before acting.",B))
story.append(Spacer(1,4))
story.append(Paragraph("1. Top 10 stock ideas (stocks passing the most investor rule-sets, in an uptrend, max 2 per sector)",H2))
rows=[hdrrow(["#","Stock (NSE code)","NSE CMP ₹","BSE CMP ₹","Mcap ₹ cr","Investor rule-sets fully passed","Style","Buy level","Stop-loss mandatory?","Stop-loss ₹","Target / exit","Holding"])]
csvrows=[]
for k,(_,r) in enumerate(P.iterrows(),1):
    L=levels(r); b=bse_px(r.sym)
    hold=HOLD[[i for i in r.which if i in TECH][0]] if L['tech'] else HOLD[r.which[0]]
    rows.append([k,f"<b>{r['name'].replace(' Limited','')}</b><br/>({r.sym})",f"{r.px:,.2f}",f"{b:,.2f}" if b else "n/a (NSE only)",f0(r.mcap/1e7),", ".join(r.which)+f"<br/><font size=5.5>composite score {r.comp:.1f}/10</font>",
        "Breakout / momentum" if L['tech'] else "Long-term quality",L['buy'],("<b><font color='#B00020'>YES</font></b> - momentum rules (O'Neil/Minervini) require it" if L['tech'] else "<b>No</b> - per Fisher/Mayer rules exit on thesis break; optional review level shown"),
        f"₹{f0(L['sl'])} ({L['slp']*100:.0f}% risk)" if L['tech'] else f"Optional review: weekly close < ₹{f0(L['sl'])}",L['tgt'],hold])
    csvrows.append(dict(rank=k,stock=r['name'],nse_code=r.sym,nse_cmp=round(r.px,2),bse_cmp=b,asof=ASOF,mcap_cr=round(r.mcap/1e7),sector=r.sector,rule_sets_passed="; ".join(r.which),style="Breakout" if L['tech'] else "Long-term",buy_level=L['buy'],sl_mandatory="Yes" if L['tech'] else "No",stop_loss=round(L['sl'],1),target_exit=L['tgt'],holding=hold,
        roe_latest=round(list(r.roe.values())[-1],3) if r.roe else None,roce_latest=round(list(r.roce.values())[-1],3) if r.roce else None,pe=round(r.pe,1) if r.pe==r.pe else None,de=round(r.de,2) if r.de==r.de else None,rs_rank=round(r.rs)))
story.append(T(rows,[6*mm,30*mm,16*mm,17*mm,15*mm,34*mm,18*mm,36*mm,30*mm,24*mm,30*mm,13*mm]))
story.append(Spacer(1,3))
story.append(Paragraph("<b>How levels are set.</b> Breakout picks: pivot = highest high of the prior 20 sessions; buy within 5% above pivot, never chase further; stop = max(8% below entry, just under the 20-day box low) - the O'Neil 7-8% / Minervini 5-10% rule. Long-term picks: accumulate between 50 DMA and CMP; Buffett/Fisher/Mayer/Damani do not use price stops, so the stop is marked not mandatory and a 'review' level (5% under 200 DMA) is shown only as a prompt to re-check the thesis. Position size for breakout trades: risk 1.25-2.5% of capital per trade (Minervini).",SM))
story.append(PageBreak())
story.append(Paragraph("2. Key numbers, risks and what would prove each pick wrong (Task D)",H2))
rows=[hdrrow(["Stock","ROE FY23-26","ROCE latest","D/E","Sales CAGR 3y","Profit CAGR 3y","Latest qtr profit yoy","PE (TTM)","PEG","RS rank","% from 52w high","Risks / thesis breaker"])]
for _,r in P.iterrows():
    rows.append([f"<b>{r.sym}</b>"," / ".join(pc(v) for v in r.roe.values()),pc(list(r.roce.values())[-1]) if r.roce else "n/a (fin.)",f1(r.de) if r.sector!="Financial Services" else "n/a (fin.)",pc(r.rev_cagr),pc(r.ni_cagr),pc(r.qyoy),f1(r.pe),f1(r.peg),f0(r.rs),f"-{(r.h52-r.px)/r.h52*100:.1f}%",RISK.get(r.sym,"")])
story.append(T(rows,[19*mm,30*mm,15*mm,12*mm,15*mm,15*mm,17*mm,13*mm,11*mm,12*mm,15*mm,95*mm]))
story.append(Paragraph(f"Fundamentals: latest fiscal year in data (mostly FY ending Mar-2026). Profit growth is used as the EPS-growth proxy (share counts stable, dilution checked separately). RS rank = percentile of weighted 3/6/9/12-month return within the {len(df)}-stock universe.",SM))
# Pass count table
story.append(Paragraph("3. Rule pass-count table - stocks appearing under multiple investors (Task C)",H2))
S2=S.sort_values(['full','comp'],ascending=False).head(25)
short={"Peter Lynch":"Lyn","Philip Fisher":"Fis","Buffett/Munger":"Buf","O'Neil CAN SLIM":"ONe","Darvas":"Dar","Minervini":"Min","Jhunjhunwala":"RJ","Damani":"RKD","Chris Mayer":"May","Livermore":"Liv"}
rows=[hdrrow(["Stock","Sector","CMP ₹"]+[short[i] for i in inv]+["Full passes","Score"])]
for _,r in S2.iterrows():
    cells=[]
    for i in inv:
        n=len(res[r.sym][i]); p=r[i+'_p']
        cells.append(("<b><font color='#0B7A3B'>✔ %d/%d</font></b>" if r[i+'_all'] else "%d/%d")%(p,n))
    rows.append([r.sym,r.sector,f"{r.px:,.1f}"]+cells+[int(r.full),f"{r.comp:.1f}"])
story.append(T(rows,[24*mm,30*mm,15*mm]+[17*mm]*10+[15*mm,12*mm]))
story.append(Paragraph("✔ = all evaluable rules of that investor passed (needs at least N-1 rules with data). x/y = rules passed / rules in set. Lyn=Lynch, Fis=Fisher, Buf=Buffett/Munger, ONe=O'Neil, Dar=Darvas, Min=Minervini, RJ=Jhunjhunwala, RKD=Damani, May=Mayer, Liv=Livermore.",SM))
story.append(PageBreak())
# Task B: per investor top 10
story.append(Paragraph("4. Top 10 current candidates per investor (Task B)",H2))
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
    story.append(KeepTogether([Paragraph(f"<b>{i}</b>",B),T(rows,[32*mm,20*mm,15*mm,15*mm,50*mm,42*mm,38*mm,24*mm,26*mm,14*mm]),Spacer(1,5)]))
story.append(PageBreak())
story.append(Paragraph("5. Verification of the investors' example stocks (Task A)",H2))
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
story.append(T(rows,[26*mm,34*mm,70*mm,32*mm,28*mm,80*mm]))
story.append(Paragraph("Multiples use Yahoo Finance split- and dividend-adjusted monthly closes; they approximate the stock's move over the period, not the investor's actual realised return. Western examples are for calibration only.",SM))
story.append(Paragraph("6. Method notes - how each rule was turned into data",H2))
notes=["<b>Lynch</b>: PEG = TTM P/E ÷ 3-yr profit CAGR; D/E < 0.5 (skipped for banks/NBFCs); profit growth ≥ 20%; mcap < ₹1 lakh cr. 'Understandable business' is judgment - not scored.",
"<b>Fisher</b>: 3-yr sales CAGR ≥ 15%; op margin ≥ 15%; share count up < 5% in 3 yrs; profit growth ≥ 12%. R&D and management quality: data not available - not scored.",
"<b>Buffett/Munger</b>: ROE & ROCE > 15% in every year available (only 4 yrs in source, not 10); D/E < 0.5; FCF positive all years; price < conservative intrinsic value = EPS × (8.5 + 2g) × 4.4 / 7.3 (Graham, India AAA yield ~7.3%, g capped 15%). Moat: judgment.",
"<b>O'Neil</b>: latest quarter profit yoy > 25%; latest annual profit growth > 25%; within 15% of 52w high; RS ≥ 80; Nifty above 50 & 200 DMA; an up-day in last 5 sessions with volume ≥ 1.4× 50-day average. Institutional buying: data not available.",
"<b>Darvas</b>: 20-day range ≤ 12% with box top within 6% of 52w high; breakout = close above prior 20-day high on ≥ 1.4× volume.",
"<b>Minervini</b>: all 7 price conditions of the Trend Template (RS ≥ 70); EPS accelerating = latest qtr growth > 3-yr CAGR and > 15%; VCP = 10-day range < 20-day < 40-day and ≤ 10%.",
"<b>Jhunjhunwala</b>: consumer / financial / healthcare sector; mcap > ₹20k cr; ROE > 15%; op margin ≥ 15%; price 10-30% below 52w high (buy on correction). Promoter strength: judgment.",
"<b>Damani</b>: simple-business sectors; FCF positive all years; D/E < 0.3; ROE > 15%; mcap < ₹25k cr (low attention). <b>Mayer</b>: ROCE & ROE > 18%; sales CAGR ≥ 15%; mcap < ₹25k cr. <b>Livermore</b>: price > 50 DMA > 200 DMA; 40-day range ≤ 20%; at/above 20-day pivot; volume confirmation."]
for n_ in notes: story.append(Paragraph(n_,SM))
story.append(Paragraph("7. Limitations (Task E)",H2))
lim=f"<b>Universe:</b> {len(df)} liquid stocks, not all ~5,000 NSE/BSE listings (the full NSE list was not downloadable from this environment); small illiquid names are excluded. <b>Data depth:</b> only 4 annual and ~5 quarterly periods were available, so the Buffett '10-year ROE' and Fisher/Mayer long-run tests use 4 years. Yahoo 'total debt' includes leases (and gold loans for jewellers), which can overstate D/E. <b>Survivorship bias:</b> the universe is today's listed winners; example stocks are famous because they succeeded. <b>Liquidity risk:</b> small caps like PARAS/ASTRAMICRO can gap through stops. <b>Qualitative rules</b> (moat, management, promoter quality) are not scored. <b>Past results do not predict future results.</b> Prices move daily - refresh CMP before any decision."
story.append(Paragraph(lim,SM))
story.append(Paragraph("8. CSV (top 10) - also attached as top10_picks.csv",H2))
keys=list(csvrows[0].keys())
csvtxt=[",".join(keys)]+[",".join('"%s"'%str(c.get(k,"")).replace('"',"'") for k in keys) for c in csvrows]
for line in csvtxt: story.append(Paragraph(line.replace("&","&amp;").replace("<","&lt;"),ParagraphStyle('m',parent=SM,fontName='DV',fontSize=5.6,leading=7)))
doc=SimpleDocTemplate(OUT+f"Top10_Investor_Rules_NSE_BSE_{ASOF.replace('-','')}.pdf",pagesize=landscape(A4),leftMargin=12*mm,rightMargin=12*mm,topMargin=10*mm,bottomMargin=10*mm,title="10 Investor Rules - NSE/BSE Top 10",author="Claude (research)")
def foot(c,d):
    c.setFont("DV",6.5); c.setFillColor(colors.grey)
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
