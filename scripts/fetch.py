import json, sys, time, urllib.request, concurrent.futures as cf, os
UA={"User-Agent":"Mozilla/5.0"}
def get(url):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=30) as r: return json.load(r)
        except Exception as e:
            err=e; time.sleep(1+i)
    return {"error":str(err)}
A="NetIncome,StockholdersEquity,TotalDebt,FreeCashFlow,TotalRevenue,DilutedEPS,EBIT,InvestedCapital,OperatingIncome,GrossProfit,ResearchAndDevelopment,OrdinarySharesNumber,TotalAssets,CurrentLiabilities,CashAndCashEquivalents,OperatingCashFlow"
types=",".join("annual"+t for t in A.split(","))+",quarterlyDilutedEPS,quarterlyTotalRevenue,quarterlyNetIncome,trailingMarketCap,trailingPeRatio,trailingPegRatio"
def one(sym):
    out="/tmp/data/%s.json"%sym
    if os.path.exists(out): return sym,True
    y=sym+".NS"
    ch=get("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=2y&interval=1d"%urllib.parse.quote(y))
    ts=get("https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/%s?type=%s&period1=1262304000&period2=1800000000"%(urllib.parse.quote(y),types))
    ok = bool(ch.get("chart",{}).get("result"))
    json.dump({"chart":ch,"ts":ts},open(out,"w"))
    return sym,ok
import urllib.parse
syms=open("universe.txt").read().split()
with cf.ThreadPoolExecutor(8) as ex:
    res=list(ex.map(one,syms))
print("fail:",[s for s,o in res if not o]); print(len(res))
