"""Send the weekly top-10 summary + PDF to Telegram.
Needs env TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID (GitHub repo secrets)."""
import os, glob, sys, html, json, urllib.request, uuid
import pandas as pd
OUT=os.environ.get("OUT","output/"); HIST=os.environ.get("HIST","history/")
tok=os.environ.get("TELEGRAM_BOT_TOKEN"); chat=os.environ.get("TELEGRAM_CHAT_ID")
DRY=os.environ.get("DRY_RUN")
if (not tok or not chat) and not DRY:
    print("TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID not set - skipping alert"); sys.exit(0)
C=pd.read_csv(OUT+"top10_picks.csv")
prev=sorted(glob.glob(HIST+"*_top10.csv"))
iso=str(pd.to_datetime(C["asof"].iloc[0]).date())
prev=[p for p in prev if os.path.basename(p)<iso+"_top10.csv"]
old=set(pd.read_csv(prev[-1]).nse_code) if prev else set()
new=set(C.nse_code)
ev=open(OUT+"eval_summary.md").read() if os.path.exists(OUT+"eval_summary.md") else ""
rate=next((l.strip("* ") for l in ev.splitlines() if "pass rate" in l),"eval: n/a")
e=html.escape
lines=[f"<b>Weekly 10-Investor Screen</b> (CMP as of {e(C['asof'].iloc[0])})",""]
for r in C.itertuples():
    sl=f"SL ₹{r.stop_loss:,.0f} (mandatory)" if r.sl_mandatory=="Yes" else f"SL not mandatory (review &lt; ₹{r.stop_loss:,.0f})"
    tag=" 🆕" if old and r.nse_code not in old else ""
    lines.append(f"{r.rank}. <b>{e(r.nse_code)}</b>{tag} ₹{r.nse_cmp:,.2f}\n   {e(r.buy_level)}\n   {sl}")
if old:
    dropped=sorted(old-new)
    lines+=["",f"Dropped vs last week: {e(', '.join(dropped)) if dropped else 'none'}"]
lines+=["",e(rate),"<i>Educational research only - not investment advice.</i>"]
text="\n".join(lines)
if DRY:
    print(text); sys.exit(0)
def call(method, data=None, files=None):
    url=f"https://api.telegram.org/bot{tok}/{method}"
    if files:
        b=uuid.uuid4().hex; body=b""
        for k,v in data.items(): body+=f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
        for k,(fn,content) in files.items():
            body+=f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"; filename=\"{fn}\"\r\nContent-Type: application/pdf\r\n\r\n".encode()+content+b"\r\n"
        body+=f"--{b}--\r\n".encode(); hdr={"Content-Type":f"multipart/form-data; boundary={b}"}
    else:
        body=json.dumps(data).encode(); hdr={"Content-Type":"application/json"}
    with urllib.request.urlopen(urllib.request.Request(url,data=body,headers=hdr),timeout=60) as r:
        res=json.load(r); assert res.get("ok"), res; return res
call("sendMessage",{"chat_id":chat,"text":text,"parse_mode":"HTML","disable_web_page_preview":True})
pdf=sorted(glob.glob(OUT+"Top10_Investor_Rules_NSE_BSE_*.pdf"),key=os.path.getmtime)
if pdf: call("sendDocument",{"chat_id":chat,"caption":"Full report"},{"document":(os.path.basename(pdf[-1]),open(pdf[-1],"rb").read())})
print("Telegram alert sent")
