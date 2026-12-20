import json,urllib.request,urllib.parse,datetime as dt
UA={"User-Agent":"Mozilla/5.0"}
def ch(s,rng="max",iv="1mo"):
    u="https://query1.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=%s&events=split"%(urllib.parse.quote(s),rng,iv)
    return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30))["chart"]["result"][0]
def px(r,date):
    ts=r["timestamp"]; c=r["indicators"]["adjclose"][0]["adjclose"] if "adjclose" in r["indicators"] else r["indicators"]["quote"][0]["close"]
    t=dt.datetime.fromisoformat(date).timestamp()
    best=None
    for a,b in zip(ts,c):
        if b is None: continue
        if a>=t: return dt.datetime.utcfromtimestamp(a).strftime("%b-%Y"),b
        best=(dt.datetime.utcfromtimestamp(a).strftime("%b-%Y"),b)
    return best
cases=[("Buffett","KO","1988-09-01","2026-12-01"),("Buffett","AAPL","2016-05-01","2026-12-01"),("Jhunjhunwala","TITAN.NS","2003-01-01","2022-08-01"),
("Jhunjhunwala","CRISIL.NS","2005-01-01","2022-08-01"),("Damani","DMART.NS","2017-03-01","2026-12-01"),("Damani","VSTIND.NS","2005-01-01","2026-12-01"),
("Mayer","HD","1981-10-01","2026-12-01"),("Mayer","MNST","1995-01-01","2026-12-01"),("Fisher","MSI","1955-01-01","2004-03-01"),("Fisher","TXN","1955-01-01","2026-12-01")]
out=[]
for inv,s,a,b in cases:
    try:
        r=ch(s); first=dt.datetime.utcfromtimestamp(r["timestamp"][0]).strftime("%b-%Y")
        pa=px(r,a); pb=px(r,b)
        out.append(dict(inv=inv,sym=s,first=first,entry=pa[0],pe=pa[1],exit=pb[0],px=pb[1],mult=pb[1]/pa[1]))
    except Exception as e: out.append(dict(inv=inv,sym=s,err=str(e)))
for o in out: print(o)
json.dump(out,open("/tmp/hist.json","w"))
