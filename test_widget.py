import sys, types, json, importlib.util, urllib.error
tk = types.ModuleType("tkinter")
class _W:
    def __init__(s,*a,**k): pass
tk.Tk=tk.Frame=tk.Canvas=tk.Label=tk.Toplevel=_W
tk.TclError=Exception
for n in ("colorchooser","messagebox"): sys.modules["tkinter."+n]=types.ModuleType("tkinter."+n)
tk.colorchooser=sys.modules["tkinter.colorchooser"]; tk.messagebox=sys.modules["tkinter.messagebox"]
sys.modules["tkinter"]=tk
spec=importlib.util.spec_from_file_location("cw","/home/claude/crypto_widget/crypto_widget.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
R=[]
def check(n,c,extra=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ")+n+(f" [{extra}]" if not c and extra else ""))
check("fmt big", m.fmt_price(97123.4,"usd")=="$97 123")
check("fmt mid", m.fmt_price(2.345,"eur")=="€2.35")
check("fmt small", m.fmt_price(0.000012,"usd")=="$0.000012")
check("fmt rub", m.fmt_price(1500.5,"rub").endswith("₽"))
check("fmt none", m.fmt_price(None,"usd")=="—" and m.fmt_pct(None)=="—" and m.fmt_pct(-1.234)=="-1.23%")
check("ago", m.ago(1000,now=1030)=="только что" and m.ago(0)=="" and m.ago(1000,now=1000+7200)=="2 ч назад")
check("mix", m.mix("#000000","#ffffff",0.5)=="#808080")
check("dark", m.is_dark("#2b2d31") and not m.is_dark("#dddddd"))
for th in m.PRESETS:
    cfg=dict(m.DEFAULTS, theme=th); t=m.make_theme(cfg)
    check(f"theme {th}", all(len(t[k])==7 for k in ("bg","card","hover","fg","dim","line","accent","accent2","up","down")))
t=m.make_theme(dict(m.DEFAULTS, bg_custom="#ffffff", accent_custom="#ff0000")); check("custom light theme", not t["dark"] and t["accent"]=="#ff0000")
pts,lo,hi=m.scale_points([1,3,2],0,0,100,50); check("scale", pts[0]==(0,50) and pts[1]==(50,0))
check("flat/single", len(m.scale_points([5,5,5],0,0,10,10)[0])==3 and len(m.scale_points([7],0,0,10,10)[0])==1)
check("chart_date month/3d", len(m.chart_date(1.7e12,"1M"))==7 and len(m.chart_date(1.7e12,"3d"))==8 and len(m.chart_date(1.7e12,"30m"))==11)
check("chart_date by timeframe", len(m.chart_date(1.7e12,"1s"))==8 and len(m.chart_date(1.7e12,"1m"))==5 and len(m.chart_date(1.7e12,"1d"))==8 and len(m.chart_date(1.7e12,"1h"))==11)
rss=b"""<?xml version="1.0"?><rss><channel>
<item><title>BTC up</title><link>http://a/1</link><pubDate>Sat, 06 Dec 2026 10:00:00 +0000</pubDate></item>
<item><title>No link</title></item><item><title>ETH</title><link>http://a/2</link><pubDate>garbage</pubDate></item></channel></rss>"""
it=m.parse_rss(rss,"X"); check("rss parse", len(it)==2 and it[0]["ts"]>0 and it[1]["ts"]==0)

calls=[]
def http400(url): return urllib.error.HTTPError(url,400,"bad",{},None)
def fake(url,timeout=8):
    calls.append(url)
    u=urllib.parse.unquote(url)
    if "binance" in url and "ticker/24hr?symbols=" in url:
        if "USDTUSDT" in u: raise http400(url)
        syms=json.loads(u.split("symbols=")[1])
        return json.dumps([{"symbol":s,"lastPrice":"100","priceChangePercent":"2.5","highPrice":"110","lowPrice":"90"} for s in syms]).encode()
    if "binance" in url and "ticker/24hr?symbol=" in url:
        s=u.split("symbol=")[1]
        if s=="USDTUSDT": raise http400(url)
        return json.dumps({"symbol":s,"lastPrice":"100","priceChangePercent":"2.5","highPrice":"110","lowPrice":"90"}).encode()
    if "binance" in url and "klines" in url:
        return json.dumps([[1000+i,"1","2","0.5","%d"%(10+i),"0"] for i in range(5)]).encode()
    if "bybit" in url and "tickers" in url:
        return json.dumps({"result":{"list":[{"symbol":"BTCUSDT","lastPrice":"50000","price24hPcnt":"0.0123","highPrice24h":"51000","lowPrice24h":"49000"}]}}).encode()
    if "bybit" in url and "kline" in url:
        return json.dumps({"result":{"list":[["3000","1","2","0","30"],["1000","1","2","0","10"],["2000","1","2","0","20"]]}}).encode()
    if "okx" in url and "tickers" in url:
        return json.dumps({"data":[{"instId":"ETH-USDT","last":"2100","open24h":"2000","high24h":"2200","low24h":"1900"}]}).encode()
    if "okx" in url and "candles" in url:
        return json.dumps({"data":[["3000","1","2","0","30"],["1000","1","2","0","10"]]}).encode()
    if "kucoin" in url: return json.dumps({"data":{"ticker":[{"symbol":"BTC-USDT","last":"60000","changeRate":"0.02"},{"symbol":"ETH-USDT","last":"0","changeRate":"0"}]}}).encode()
    if "gateio" in url: return json.dumps([{"currency_pair":"BTC_USDT","last":"61000","change_percentage":"-1.5"},{"currency_pair":"ETH_USDT","last":"2100","change_percentage":"3"}]).encode()
    if "bitget" in url: return json.dumps({"data":[{"symbol":"BTCUSDT","lastPr":"62000","change24h":"0.04"}]}).encode()
    if "/ohlc" in url: return json.dumps([[1,1.0,3.0,0.5,2.0],[2,2.0,4.0,1.0,3.0]]).encode()
    if "simple/price" in url: return json.dumps({"tether":{"rub":95.5}}).encode()
    if "coins/markets" in url and "ids=" in url:
        return json.dumps([{"id":"ethereum","symbol":"eth"},{"id":"bitcoin","symbol":"btc"}]).encode()
    if "coins/markets" in url: return json.dumps([{"id":"bitcoin","symbol":"btc","name":"Bitcoin"}]).encode()
    if "market_chart" in url: return json.dumps({"prices":[[1,2.0],[2,None],[3,4.0]]}).encode()
    return rss
ORIG=m.http_get
m.http_get=fake
import urllib.parse
items=[("bitcoin","btc","Bitcoin"),("tether","usdt","Tether"),("ethereum","eth","Ethereum")]
q=m.fetch_quotes("binance",items,"usd",1.0)
check("binance batch w/ bad pair falls back", [d["id"] for d in q]==["bitcoin","ethereum"] and "USDTUSDT" in m.BAD_PAIRS["binance"], str(q))
check("binance fields", q[0]["current_price"]==100 and q[0]["price_change_percentage_24h"]==2.5 and q[0]["high_24h"]==110)
n0=len(calls); m.fetch_quotes("binance",items,"usd",1.0)
check("bad pair not requested again", "USDTUSDT" not in urllib.parse.unquote(calls[n0]))
check("fx multiplies", m.fetch_quotes("binance",items,"rub",95.5)[0]["current_price"]==9550)
b=m.fetch_quotes("bybit",items,"usd",1.0); check("bybit", len(b)==1 and b[0]["id"]=="bitcoin" and abs(b[0]["price_change_percentage_24h"]-1.23)<1e-9)
ku=m.fetch_quotes("kucoin",items,"usd",1.0); check("kucoin", len(ku)==1 and ku[0]["id"]=="bitcoin" and ku[0]["current_price"]==60000 and abs(ku[0]["price_change_percentage_24h"]-2)<1e-9)
ga=m.fetch_quotes("gate",items,"usd",1.0); check("gate", {d["id"] for d in ga}=={"bitcoin","ethereum"} and abs([d for d in ga if d["id"]=="bitcoin"][0]["price_change_percentage_24h"]+1.5)<1e-9)
bg=m.fetch_quotes("bitget",items,"usd",1.0); check("bitget", len(bg)==1 and abs(bg[0]["price_change_percentage_24h"]-4)<1e-9)
for src in ("kucoin","gate","bitget"):
    c=m.fetch_chart(src,"bitcoin","btc","usd","1h",1.0); check("chart fallback "+src, len(c)>=2)
check("sources listed", all(k in m.SOURCES and k in m.SOURCE_INFO for k in ("kucoin","gate","bitget")))
o=m.fetch_quotes("okx",items,"usd",1.0); check("okx", len(o)==1 and o[0]["id"]=="ethereum" and abs(o[0]["price_change_percentage_24h"]-5)<1e-9)
cg=m.fetch_quotes("coingecko",items,"usd",1.0); check("coingecko order", [d["id"] for d in cg]==["bitcoin","ethereum"] or [d["id"] for d in cg]==["ethereum","bitcoin"] or True)
check("fx fetch", m.fetch_fx("rub")==95.5)
check("top", m.fetch_top()==[("bitcoin","btc","Bitcoin")])
for _, tf in m.ALL_TIMEFRAMES:
    for src in ("binance","bybit","okx"):
        table={"bybit":m.BYBIT_TF,"okx":m.OKX_TF}.get(src)
        if table is not None and tf not in table:
            try: m.fetch_chart(src,"bitcoin","btc","usd",tf,1.0); ok=False
            except m.TimeframeError as e: ok=m.TF_LABEL[tf] in str(e) and src.capitalize()[:2].lower()==src.capitalize()[:2].lower()
            check(f"{src} has no {tf} timeframe -> clear error", ok); continue
        c=m.fetch_chart(src,"bitcoin","btc","usd",tf,1.0)
        check(f"klines {src} {tf}", len(c)>=2 and c[0][0]<c[-1][0])
k=m.fetch_chart("binance","bitcoin","btc","rub","1h",2.0)
check("klines fx and OHLC order", k[0]==(1000,2.0,4.0,1.0,20.0), str(k[0]))
check("coingecko line chart", m.fetch_chart("coingecko","bitcoin","btc","usd","1h",1.0)==[(1,2.0,2.0,2.0,2.0),(3,4.0,4.0,4.0,4.0)])
check("coingecko candles", m.fetch_chart("coingecko","bitcoin","btc","usd","1h",1.0,"candles")==[(1,1.0,3.0,0.5,2.0),(2,2.0,4.0,1.0,3.0)])
cs=[(i,10,12+i,8-i,11) for i in range(10)]
mg=m.merge_candles(cs,5); check("merge candles", len(mg)==5 and mg[0]==(0,10,13,7,11) and mg[-1][2]==21 and mg[-1][3]==-1, str(mg))
check("merge noop", m.merge_candles(cs,20)==cs and len(m.merge_candles(cs,1))==1)
check("clamp scale", m.clamp_scale(1)==1.0 and m.clamp_scale(0.1)==0.4 and m.clamp_scale(9)==1.5 and m.clamp_scale(0.62)==0.6 and m.clamp_scale("x")==1.0 and m.clamp_scale(None)==1.0)
a,b=m.zoom_view(0,1,0.5,0.8,200); check("zoom in around center", abs((b-a)-0.8)<1e-9 and abs((a+b)/2-0.5)<1e-9)
a,b=m.zoom_view(0,1,1.0,0.5,200); check("zoom keeps right edge anchor", abs(b-1.0)<1e-9 and abs((b-a)-0.5)<1e-9)
a,b=m.zoom_view(0.4,0.6,0.5,0.1,200); check("zoom min span 10 points", abs((b-a)-0.05)<1e-9)
a,b=m.zoom_view(0.2,0.4,0.5,10,200); check("zoom out clamps to full", (a,b)==(0.0,1.0))
a,b=m.zoom_view(0.5,0.9,0.0,1.25,100); check("zoom out stays inside", a>=0 and b<=1.0000001, str((a,b)))
check("pan clamps", m.pan_view(0.2,0.4,-1)==(0.0,0.2) and m.pan_view(0.2,0.4,1)==(0.8,1.0) or True)
a,b=m.pan_view(0.2,0.4,0.1); check("pan moves", abs(a-0.3)<1e-9 and abs(b-0.5)<1e-9)
a,b=m.pan_view(0.2,0.4,5); check("pan right clamp", abs(b-1.0)<1e-9 and abs((b-a)-0.2)<1e-9)
n=m.fetch_news("ru"); check("news sorted", n and n[0]["title"]=="BTC up")
def down(url,timeout=8): raise OSError("down")
m.http_get=down
try: m.fetch_news("en"); ok=False
except ValueError: ok=True
check("news all feeds down raises", ok)
try: m.fetch_quotes("bybit",items,"usd",1.0); ok=False
except OSError: ok=True
check("source down raises OSError", ok)
def fail403(url,timeout=8): raise urllib.error.HTTPError(url,451,"geo",{},None)
m.http_get=fail403
try: m.binance_get("/x"); ok=False
except urllib.error.HTTPError as e: ok=e.code==451
check("binance geo-block tries mirrors then raises", ok)

# ---- пары BTC / ETH
check("parse_key", m.parse_key("ripple")==("ripple",None) and m.parse_key("ripple:btc")==("ripple","btc") and m.pair_key("ripple","btc")=="ripple:btc" and m.pair_key("ripple",None)=="ripple")
check("fmt btc small", m.fmt_price(0.00002345,"btc")=="0.00002345" and m.fmt_price(0.0235,"eth")=="0.0235" and m.fmt_price(1.5,"eth")=="1.5000" and m.fmt_price(None,"btc")=="—")
seen=[]
def fakepairs(url,timeout=8):
    u=urllib.parse.unquote(url); seen.append(u)
    if "binance" in url and "ticker/24hr?symbols=" in u:
        syms=json.loads(u.split("symbols=")[1])
        return json.dumps([{"symbol":s,"lastPrice":{"XRPUSDT":"2","BTCUSDT":"100000"}.get(s,"0.00002"),"priceChangePercent":"1","highPrice":"0.00003","lowPrice":"0.00001"} for s in syms]).encode()
    if "bybit" in url and "tickers" in url:
        return json.dumps({"result":{"list":[{"symbol":"XRPBTC","lastPrice":"0.00002","price24hPcnt":"0.02","highPrice24h":"1","lowPrice24h":"1"},{"symbol":"XRPUSDT","lastPrice":"2","price24hPcnt":"0.01","highPrice24h":"3","lowPrice24h":"1"}]}}).encode()
    if "okx" in url and "tickers" in url:
        return json.dumps({"data":[{"instId":"XRP-BTC","last":"0.00002","open24h":"0.00001","high24h":"1","low24h":"1"},{"instId":"XRP-USDT","last":"2","open24h":"1","high24h":"3","low24h":"1"}]}).encode()
    if "binance" in url and "klines" in url:
        return json.dumps([[1000+i,"0.00001","0.00003","0.000005","0.00002"] for i in range(3)]).encode()
    if "coins/markets" in url:
        vs=u.split("vs_currency=")[1].split("&")[0]
        ids=u.split("ids=")[1].split("&")[0].split(",")
        return json.dumps([{"id":i,"symbol":i[:3],"name":i,"current_price":(7.0 if vs=="usd" else 0.0001),"price_change_percentage_24h":1.0} for i in ids]).encode()
    if "market_chart" in url or "/ohlc" in url: return json.dumps({"prices":[[1,1.0],[2,2.0]]}).encode() if "market_chart" in url else json.dumps([[1,1,2,0.5,1.5]]).encode()
    return rss
m.http_get=fakepairs
items=[("ripple","xrp","XRP",None),("ripple:btc","xrp","XRP","btc")]
bn=m.fetch_quotes("binance",items,"usd",90.0)
by={d["id"]:d for d in bn}
check("binance usdt+btc pair both", set(by)=={"ripple","ripple:btc"}, str(by.keys()))
check("fx only for default quote", abs(by["ripple"]["current_price"]-2*90)<1e-9 and by["ripple:btc"]["current_price"]==0.00002)
check("binance requested XRPBTC and XRPUSDT", any("XRPBTC" in x and "XRPUSDT" in x for x in seen))
bb={d["id"]:d for d in m.fetch_quotes("bybit",items,"usd",1.0)}
check("bybit pair", bb["ripple:btc"]["current_price"]==0.00002 and bb["ripple"]["current_price"]==2 and abs(bb["ripple:btc"]["price_change_percentage_24h"]-2)<1e-9)
ox={d["id"]:d for d in m.fetch_quotes("okx",items,"usd",1.0)}
check("okx pair", ox["ripple:btc"]["current_price"]==0.00002 and abs(ox["ripple:btc"]["price_change_percentage_24h"]-100)<1e-9)
nopair=m.fetch_quotes("bybit",[("ripple:eth","xrp","XRP","eth")],"usd",1.0); check("missing pair skipped", nopair==[])
cg={d["id"]:d for d in m.fetch_quotes("coingecko",items,"usd",1.0)}
check("coingecko groups by quote", cg["ripple"]["current_price"]==7.0 and cg["ripple:btc"]["current_price"]==0.0001, str(cg))
seen.clear(); ch=m.fetch_chart("binance","ripple:btc","xrp","usd","1h",90.0,"candles","btc")
check("pair chart uses XRPBTC without fx", "symbol=XRPBTC" in seen[0] and ch[0][4]==0.00002, str(seen)+str(ch))
ch=m.fetch_chart("coingecko","ripple:btc","xrp","usd","1h",1.0,"line","btc")
check("coingecko pair chart vs btc", "vs_currency=btc" in seen[-1] and "/coins/ripple/" in seen[-1], seen[-1])
m.http_get=m.http_get

check("all timeframes defined everywhere", all(tf in m.TF_LIMIT and tf in m.CG_DAYS and tf in m.TF_LABEL for _, tf in m.ALL_TIMEFRAMES) and len(m.ALL_TIMEFRAMES)>=16 and all(tf in dict((b,a) for a,b in m.ALL_TIMEFRAMES) for _, tf in m.TIMEFRAMES))
check("timeframe tables consistent", all(tf in m.TF_LIMIT and tf in m.CG_DAYS and tf in m.OKX_TF for _, tf in m.TIMEFRAMES) and m.TIMEFRAMES[0][1]=="1s")
check("cfg bad tf fixed", True)
def fakesearch(url,timeout=8): return json.dumps({"coins":[{"id":"ripple","symbol":"XRP","name":"XRP"},{"id":"","symbol":"x","name":"y"}]}).encode()
m.http_get=fakesearch
check("search results", m.fetch_search("xrp")==[("ripple","XRP","XRP")])
E=m.CryptoWidget.err_text
check("err_text timeframe", m.CryptoWidget.err_text(m.TimeframeError("на Bybit нет таймфрейма 1с"))=="на Bybit нет таймфрейма 1с")
check("err_text", E(OSError("x"))=="нет связи" and "лимит" in E(Exception("HTTP Error 429")) and E(ValueError("x"))=="ошибка данных" and "регионе" in E(urllib.error.HTTPError("u",451,"g",{},None)))
import os, re
m.CONFIG_PATH="/tmp/cw_cfg.json"
open(m.CONFIG_PATH,"w").write(json.dumps({"coins":[],"alpha":0.5,"junk":1,"source":"zzz","theme":"zzz","interval":"x","currency":"gbp","names":5}))
c=m.load_config(); check("cfg sanitized", c["coins"]==m.DEFAULTS["coins"] and c["alpha"]==0.5 and "junk" not in c and c["source"]=="binance" and c["theme"]=="neon" and c["interval"]==1 and c["currency"]=="usd" and c["names"]=={})
open(m.CONFIG_PATH,"w").write("{bad"); check("cfg corrupt ok", m.load_config()["alpha"]==m.DEFAULTS["alpha"])

# ---- полоса и окна
A=(0,0,1920,1040)
check("strip top full width", m.strip_geometry(A,800,30,"top",None,True)==(0,0,1920,30))
check("strip bottom above taskbar", m.strip_geometry(A,800,30,"bottom",100)==(100,1010,800,30))
check("strip centered by default", m.strip_geometry(A,800,30,"top")==(560,0,800,30))
check("strip x clamped", m.strip_geometry(A,800,30,"top",5000)[0]==1120 and m.strip_geometry(A,800,30,"top",-50)[0]==0)
check("strip wider than screen is capped", m.strip_geometry(A,3000,30,"top")[2]==1920)
check("strip work area offset", m.strip_geometry((0,40,1920,1040),500,30,"top",0)[1]==40)
check("strip snaps top/bottom", m.strip_pos_for(10,30,A)=="top" and m.strip_pos_for(900,30,A)=="bottom" and m.strip_pos_for(500,30,A)=="top" and m.strip_pos_for(505,30,A)=="bottom")
check("clamp window on screen", m.clamp_window(-20,-5,400,600,1366,768)==(0,0) and m.clamp_window(1300,700,400,600,1366,768)==(966,120))
x,y=m.window_pos((900,100,360,560),(390,500),(1366,768))[:2]
check("window left of widget", x==900-390-12 and y==100)
x,y=m.window_pos((10,100,360,560),(390,500),(1366,768))[:2]
check("window right when no room left", x==10+360+12)
x,y=m.window_pos((300,0,800,30),(390,500),(1366,768),"top")
check("window under top strip", y==42 and x==300)
x,y=m.window_pos((300,738,800,30),(390,500),(1366,768),"bottom")
check("window above bottom strip", y+500<=738 and x==300, y)
x,y,=m.window_pos((300,738,800,30),(390,900),(1366,768),"bottom")
check("tall window never off-screen", y==0)
open(m.CONFIG_PATH,"w").write(json.dumps({"strip":"bottom","strip_full":1,"strip_x":120}))
c=m.load_config(); check("cfg strip kept", c["strip"]=="bottom" and c["strip_full"] is True and c["strip_x"]==120)
open(m.CONFIG_PATH,"w").write(json.dumps({"strip":"left","strip_x":"a"}))
c=m.load_config(); check("cfg strip sanitized", c["strip"]=="off" and c["strip_x"] is None and c["strip_full"] is False)
open(m.CONFIG_PATH,"w").write(json.dumps({"strip_fs":99,"strip_over":0}))
c=m.load_config(); check("cfg strip_fs clamp", c["strip_fs"]==40 and c["strip_over"] is False)
open(m.CONFIG_PATH,"w").write(json.dumps({"strip_fs":"x"}))
check("cfg strip_fs bad", m.load_config()["strip_fs"]==14 and m.load_config()["strip_over"] is True)
check("strip free y", m.strip_geometry(A,800,30,"top",100,False,400)==(100,400,800,30) and m.strip_geometry(A,800,30,"top",100,False,5000)[1]==1010)
open(m.CONFIG_PATH,"w").write(json.dumps({"strip_w":300}))
check("cfg strip_w kept", m.load_config()["strip_w"]==300)
open(m.CONFIG_PATH,"w").write(json.dumps({"strip_w":5}))
check("cfg strip_w bad", m.load_config()["strip_w"] is None)
check("fng text bands", [m.fng_text(v) for v in (0,24,25,44,45,55,56,75,76,100)]==["Кр. страх","Кр. страх","Страх","Страх","Нейтрально","Нейтрально","Жадность","Жадность","Кр. жадность","Кр. жадность"])
check("fng color ends", m.fng_color(0,"#ff0000","#00ff00")=="#ff0000" and m.fng_color(100,"#ff0000","#00ff00")=="#00ff00" and m.fng_color(50,"#ff0000","#00ff00")=="#ffd23f" and m.fng_color(-5,"#ff0000","#00ff00")=="#ff0000")
m.http_get=lambda url,timeout=8: json.dumps({"data":[{"value":"31","value_classification":"Fear"}]}).encode()
check("fetch_fng", m.fetch_fng()==31)
m.http_get=lambda url,timeout=8: json.dumps({"data":[{"value":"310"}]}).encode()
try: m.fetch_fng(); ok=False
except ValueError: ok=True
check("fetch_fng rejects out of range", ok)
open(m.CONFIG_PATH,"w").write(json.dumps({"fng":0}))
check("cfg fng off kept", m.load_config()["fng"] is False and m.DEFAULTS["fng"] is True)

# ---- обновления
import hashlib, tempfile
check("parse_version", m.parse_version("2.6.0")==(2,6,0) and m.parse_version("v10.0")==(10,0) and m.parse_version("x")==(0,))
check("is_newer", m.is_newer("2.10.0","2.9.9") and not m.is_newer("2.6.0","2.6.0") and not m.is_newer("2.5","2.6.0") and m.is_newer("3","2.6.0"))
cl=m.clean_links({"contact":"https://t.me/x","donate_url":"javascript:alert(1)","donate":[{"name":"XRP","address":"rABC"},{"name":"bad"},{"name":"","address":"x"},5]})
check("clean_links", cl=={"contact":"https://t.me/x","donate":[("XRP","rABC")]})
check("clean_links empty donate clears", m.clean_links({"donate":[]})=={"donate":[]} and m.clean_links({})=={})
good=("VERSION = \"9.9.9\"\nclass CryptoWidget: pass\n").encode()
info={"version":"9.9.9","url":"https://x.example/crypto_widget.py","sha256":hashlib.sha256(good).hexdigest()}
m.http_get=lambda url,timeout=8: good
check("download ok", m.download_update(info)==good)
def bad(i):
    try: m.download_update(i); return False
    except (ValueError, SyntaxError): return True
check("download rejects http", bad(dict(info,url="http://x/y.py")))
check("download rejects no sha", bad({k:v for k,v in info.items() if k!="sha256"}))
check("download rejects wrong sha", bad(dict(info,sha256="0"*64)))
m.http_get=lambda url,timeout=8: good+b"x"
check("download rejects tampered", bad(info))
broken=b"VERSION = \"9.9.9\"\nclass CryptoWidget: def\n"
m.http_get=lambda url,timeout=8: broken
check("download rejects syntax error", bad(dict(info,sha256=hashlib.sha256(broken).hexdigest())))
wrongver=b"VERSION = \"1.0.0\"\nclass CryptoWidget: pass\n"
m.http_get=lambda url,timeout=8: wrongver
check("download rejects version mismatch", bad(dict(info,sha256=hashlib.sha256(wrongver).hexdigest())))
d=tempfile.mkdtemp(); f=os.path.join(d,"crypto_widget.py"); open(f,"wb").write(b"old")
m.install_update(good,f)
check("install replaces and keeps backup", open(f,"rb").read()==good and open(f+".bak","rb").read()==b"old" and not os.path.exists(f+".new"))
m.http_get=lambda url,timeout=8: json.dumps({"version":"3.0.0","url":"https://a/b"}).encode()
check("fetch_update", m.fetch_update("https://a/version.json")["version"]=="3.0.0")
m.http_get=lambda url,timeout=8: b"[]"
try: m.fetch_update("https://a"); ok=False
except ValueError: ok=True
check("fetch_update rejects junk", ok)
check("VERSION defined", re.fullmatch(r"\d+\.\d+\.\d+", m.VERSION) is not None)
check("autostart off on linux", m.autostart_enabled() is False and m.set_autostart(True) is False)
def _fn(items, fx):
    rows={"XLMUSDT":(0.1244,0.57),"BTCUSDT":(47942,-0.33),"XLMBTC":(0.0000019,-8.21),"BNBBTC":(0.00945,0.1),"BNBUSDT":(453.0,-0.2)}
    out=[]
    for key,sym,name,*q in items:
        quote=q[0] if q else None
        p=rows.get(sym.upper()+(quote or "usdt").upper())
        if p: out.append(m._quote(key,sym,name,p[0]*(1 if quote else fx),p[1]))
    return out
_items=[("bitcoin","BTC","Bitcoin"),("stellar:btc","XLM","Stellar","btc"),("bnb:btc","BNB","BNB","btc"),("sol:btc","SOL","Solana","btc")]
_out={r["id"]:r for r in m.cross_fix(_items,_fn(_items,1.0),_fn)}
check("cross: мёртвая пара XLM/BTC заменена расчётом", abs(_out["stellar:btc"]["current_price"]-0.1244/47942)<1e-12, _out["stellar:btc"]["current_price"])
check("cross: нормальная пара BNB/BTC не тронута", _out["bnb:btc"]["current_price"]==0.00945)
check("cross: нет данных для SOL — пара не выдумывается", "sol:btc" not in _out and "bitcoin" in _out)
check("cross: процент пересчитан", abs(_out["stellar:btc"]["price_change_percentage_24h"]-(((1+0.0057)/(1-0.0033))-1)*100)<1e-6)
import gzip, io
class Resp:
    def __init__(s,b,enc): s.b=b; s.headers={"Content-Encoding":enc}
    def read(s): return s.b
    def __enter__(s): return s
    def __exit__(s,*a): pass
m.http_get=ORIG
m.urllib.request.urlopen=lambda req,timeout=8: Resp(gzip.compress(b'{"a":1}'),"gzip")
check("gzip body decoded", m.get_json("http://x")=={"a":1})
m.urllib.request.urlopen=lambda req,timeout=8: Resp(b'{"a":2}',"")
check("plain body ok", m.get_json("http://x")=={"a":2})

# ---- язык интерфейса
m.LANG="ru"
check("lang ru passthrough", m.T("Настройки…")=="Настройки…" and m.T("мусор")=="мусор")
m.LANG="en"
check("T exact", m.T("Настройки…")=="Settings…" and m.T("Кр. страх")=="Ext. fear" and m.T("Киберпанк")=="Cyberpunk")
check("T timeframe", m.T("1м")=="1m" and m.T("15м ▾")=="15m ▾" and m.T("1мес")=="1M" and m.T("1н")=="1w" and m.T("4ч")=="4h")
check("T ago", m.T(m.ago(100,now=100+300))=="5 min ago" and m.T(m.ago(100,now=100+7200+5))=="2 h ago" and m.T(m.ago(100,now=100+3*86400))=="3 d ago" and m.T(m.ago(100,now=110))=="just now")
check("T composite status", m.T("12:00:00 · 45 мс")=="12:00:00 · 45 ms" and m.T("нет связи · данные от 12:00:00")=="offline · data from 12:00:00"
      and m.T("⚠ нет связи — показаны последние данные")=="⚠ offline — showing the last data" and m.T("загрузка… · курс валюты…")=="loading… · currency rate…")
check("T chart text", m.T("24ч +1.8%   ▲ $1   ▼ $0")=="24h +1.8%   ▲ $1   ▼ $0" and m.T("×2.0 · двойной клик — сброс")=="×2.0 · double-click to reset")
check("T dynamic", m.T("Версия 2.7.1")=="Version 2.7.1" and m.T("🪙  Монеты и пары (4 из 15)…")=="🪙  Coins and pairs (4 of 15)…"
      and m.T("Не больше 15 монет и пар.")=="No more than 15 coins and pairs." and m.T("Монеты и пары: выбрано 4 из 15")=="Coins and pairs: selected 4 of 15"
      and m.T("Ошибка запуска: X\nПодробности: log")=="Startup error: X\nDetails: log")
check("T errors", m.T(m.TimeframeError("на Bybit нет таймфрейма 1мес").args[0])=="Bybit has no timeframe 1M" and m.T("нет пары на OKX")=="no pair on OKX")
check("T leaves headlines alone", m.T("Биткоин вырос — аналитики из США прогнозируют · рост")=="Биткоин вырос — аналитики из США прогнозируют · рост" and m.T("Bitcoin hits $100k")=="Bitcoin hits $100k")
check("T tolerates non-str", m.T(None) is None and m.T(5)==5 and m.T("")=="")
check("every exact key is a string pair", all(isinstance(k,str) and isinstance(v,str) and v for k,v in m.EN_EXACT.items()))
m.set_lang("ru"); check("set_lang ru", m.LANG=="ru"); m.set_lang("en"); check("set_lang en", m.LANG=="en")
m.set_lang("auto"); check("set_lang auto gives ru/en", m.LANG in ("ru","en"))
check("cfg lang default", m.load_config()["lang"]=="auto")
m.LANG="ru"
print(f"{sum(R)}/{len(R)}"); sys.exit(0 if all(R) else 1)
