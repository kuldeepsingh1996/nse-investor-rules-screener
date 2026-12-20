import json, time, urllib.request, urllib.parse, concurrent.futures as cf, os
UA={"User-Agent":"Mozilla/5.0"}
def get(url):
    err=None
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=30) as r: return json.load(r)
        except Exception as e: err=e; time.sleep(1+i)
    return {"error":str(err)}
types="annualOperatingRevenue,quarterlyOperatingRevenue,annualNetIncomeCommonStockholders,quarterlyNetIncomeCommonStockholders,annualCostOfRevenue,quarterlyOperatingIncome"
def one(sym):
    p="/tmp/data/%s.json"%sym; d=json.load(open(p))
    if "ts2" in d: return
    y=urllib.parse.quote(sym+".NS")
    d["ts2"]=get("https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/%s?type=%s&period1=1262304000&period2=1800000000"%(y,types))
    q={}
    for i in range(4):  # search endpoint is flaky on CI runners: retry until a sector comes back
        s=get("https://query1.finance.yahoo.com/v1/finance/search?q=%s&quotesCount=1&newsCount=0"%y)
        q=(s.get("quotes") or [{}])[0]
        if q.get("sector"): break
        time.sleep(2+2*i)
    d["sector"]=q.get("sector"); d["industry"]=q.get("industry"); d["name"]=q.get("longname") or q.get("shortname")
    json.dump(d,open(p,"w"))
syms=[f[:-5] for f in os.listdir("/tmp/data")]
with cf.ThreadPoolExecutor(8) as ex: list(ex.map(one,syms))
for idx in ["^NSEI","^CRSLDX"]:
    json.dump(get("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=2y&interval=1d"%urllib.parse.quote(idx)),open("/tmp/%s.json"%idx.strip("^"),"w"))
print("done")
