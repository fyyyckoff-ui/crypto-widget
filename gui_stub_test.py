import sys, types, json, importlib.util, time, queue, urllib.parse
class W:
    def __init__(s,*a,**k): s.cfgd=dict(k)
    def __getattr__(s,n):
        if n.startswith("__"): raise AttributeError(n)
        if n in ("winfo_x","winfo_y","winfo_screenwidth","winfo_screenheight"): return lambda *a: 1000
        if n in ("winfo_width","winfo_height","winfo_reqheight"): return lambda *a: 300
        if n=="winfo_exists": return lambda: True
        if n=="winfo_children": return lambda: []
        if n=="bbox": return lambda *a: (0,0,10,10)
        if n=="after": return lambda ms,fn=None,*a: "job"
        if n=="cget": return lambda k: 2
        return lambda *a,**k: 1
    def __getitem__(s,k): return W()
class Var:
    def __init__(s,value="",**k): s.v=value
    def get(s): return s.v
    def set(s,v): s.v=v
    def trace_add(s,*a): pass
tk=types.ModuleType("tkinter")
for n in ("Tk","Frame","Canvas","Label","Toplevel","OptionMenu","Scale","Button","Checkbutton","Entry","Menu","Scrollbar"): setattr(tk,n,type(n,(W,),{}))
tk.StringVar=tk.BooleanVar=tk.DoubleVar=Var; tk.TclError=Exception
cc=types.ModuleType("tkinter.colorchooser"); cc.askcolor=lambda **k:(None,"#112233")
mb=types.ModuleType("tkinter.messagebox"); mb.showinfo=mb.showerror=lambda *a,**k:None
tk.colorchooser,tk.messagebox=cc,mb
sys.modules.update({"tkinter":tk,"tkinter.colorchooser":cc,"tkinter.messagebox":mb})
spec=importlib.util.spec_from_file_location("cw","crypto_widget.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.CONFIG_PATH="/tmp/cw2.json"; m.CACHE_PATH="/tmp/cw2c.json"
tick=[0]
def fake(url,timeout=8):
    u=urllib.parse.unquote(url)
    tick[0]+=1
    if "binance" in url and "ticker/24hr" in url:
        syms=json.loads(u.split("symbols=")[1])
        return json.dumps([{"symbol":s,"lastPrice":str(100+tick[0]),"priceChangePercent":"-1.5","highPrice":"2","lowPrice":"1"} for s in syms]).encode()
    if "alternative.me" in url: return json.dumps({"data":[{"value":"27","value_classification":"Fear"}]}).encode()
    if "/ohlc" in url: return json.dumps([[1700000000000+i*3600000,1.0,3.0,0.5,2.0] for i in range(40)]).encode()
    if "klines" in url: return json.dumps([[1700000000000+i*3600000,"1","2","0","%d"%(100+i)] for i in range(60)]).encode()
    if "bybit" in url and "tickers" in url: return json.dumps({"result":{"list":[{"symbol":"BTCUSDT","lastPrice":"5","price24hPcnt":"0.01","highPrice24h":"6","lowPrice24h":"4"}]}}).encode()
    if "simple/price" in url: return json.dumps({"tether":{"rub":90.0}}).encode()
    if "coins/markets" in url and "ids=" in url:
        ids=u.split("ids=")[1].split("&")[0].split(",")
        return json.dumps([{"id":i,"symbol":i[:3],"name":i,"current_price":1.5,"price_change_percentage_24h":-2.1,"sparkline_in_7d":{"price":[1+0.1*k for k in range(168)]}} for i in ids]).encode()
    if "coins/markets" in url: return json.dumps([{"id":"bitcoin","symbol":"btc","name":"Bitcoin"}]).encode()
    return b'<rss><channel><item><title>T</title><link>http://x</link></item></channel></rss>'
m.http_get=fake
def drain(w,wait=1.0):
    while True:
        try: k,key,d,e,t=w.q.get(timeout=wait)
        except queue.Empty: break
        getattr(w,"on_"+k)(key,d,e,t); wait=0.3
w=m.CryptoWidget(); drain(w)
print("binance markets",len(w.markets),"rows",len(w.rows),"hist",{k:len(v) for k,v in w.hist.items()})
for _ in range(3): w.refresh_markets(); drain(w,0.5)
print("hist len after 3 ticks", len(w.hist["bitcoin"]))
w.show_tab("chart"); drain(w); w.canvas.winfo_width=lambda:300; w.canvas.winfo_height=lambda:200
w.draw_chart(); print("chart", bool(w.chart), w.chart_error)
w._chart_hover(type("E",(),{"x":100})())
w.set_source("bybit"); drain(w); print("bybit markets", list(w.markets))
w.set_source("coingecko"); drain(w); print("cg markets", len(w.markets), "interval", w.interval())
w.set_source("binance"); w._set_currency("RUB"); drain(w,1.5); print("rub fx", w.fx.get("rub"), "disp", w.disp_cur(), "price", w.markets["bitcoin"]["current_price"])
w.set_chart_type("line"); drain(w); w.draw_chart(); w._chart_hover(type("E",(),{"x":50})())
w.set_chart_type("candles"); drain(w); w.draw_chart(); print("candles", len(w._hover_items)); w._chart_hover(type("E",(),{"x":120})())
for sc in (0.4, 0.75, 1.0, 1.5, 9):
    w.apply_scale(sc); print("scale", sc, "->", w.scale, w.F("Consolas",14), w.win_w(), w.win_h())
w.root.winfo_x=lambda:100; w.root.winfo_y=lambda:100
w._resize_drag(type("E",(),{"x_root":100+180,"y_root":100+280})()); print("drag pending", w._pending_scale)
w._resize_drag(type("E",(),{"x_root":100+720,"y_root":100+10})()); print("drag pending clamp", w._pending_scale)
w.apply_scale(w._pending_scale); w._scale_slider("60"); w._zoom_wheel(type("E",(),{"delta":120})()); print("wheel zoom", w.scale)
w.apply_scale(1.0)
w.show_tab("chart"); drain(w); w.canvas.winfo_width=lambda:300; w.canvas.winfo_height=lambda:200; w.draw_chart()
E=lambda x,d=120: type("E",(),{"x":x,"delta":d})()
w._chart_wheel(E(150)); w._chart_wheel(E(150)); print("view after zoom", [round(v,2) for v in w.view]); n_vis=len(w._hover_items)
w._pan_start(E(100)); w._pan_move(E(160)); print("view after pan", [round(v,2) for v in w.view])
w._chart_wheel(E(150,-120)); w._view_reset(E(0)); print("reset", w.view)
w.set_chart_type("line"); drain(w); w._chart_wheel(E(100)); w.draw_chart(); print("line zoom points", len(w._hover_items))
w.set_chart_type("candles"); drain(w); print("view reset on type change", w.view)
w.cfg["compact"]=True; w.build_ui(); w.cfg["compact"]=False; w.build_ui()
w.open_settings(); w.open_look(); w.open_coins(); w.search_var.set("xrp/btc"); w._on_search_text(); w.render_coin_list()
w.search_results=[("ripple","xrp","XRP")]; w.render_coin_list()
w._toggle_key("ripple:btc","ripple",m.tk.BooleanVar(value=True),"xrp","XRP"); w._toggle_key("ethereum:btc","ethereum",m.tk.BooleanVar(value=True),"eth","Ethereum")
print("pairs in coins", [c for c in w.cfg["coins"] if ":" in c], "sym", w.sym("ripple:btc"), w.cur_of("ripple:btc"), w.cur_of("ripple"))
w.on_search("xrp", [("ripple","xrp","XRP")], None, 0.1)
w.open_chart("ripple:btc"); drain(w); print("pair chart key", w.chart_key()); w.draw_chart()
for tf in [x[1] for x in m.ALL_TIMEFRAMES]: w.set_tf(tf); drain(w,0.2)
E2=type("E",(),{"x_root":5,"y_root":5,"x":5})()
w._chart_menu(E2); w._chart_menu(E2, at_widget=w.tf_more); w._row_menu(E2,"ripple:btc"); w.open_chart("bitcoin","3m"); print("row menu tf", w.cfg["tf"], w.cfg["chart_coin"])
n0=len(w.cfg["coins"]); w.remove_coin("ripple:btc"); print("removed", n0, len(w.cfg["coins"]), "ripple:btc" in w.cfg["coins"])
w.cfg["coins"]=["bitcoin"]; w.remove_coin("bitcoin"); print("last coin kept", w.cfg["coins"])
w.cfg["coins"]=["bitcoin","ethereum","ripple","solana"]; w.rows_sig=None; w.render_rates()
print("tf", w.cfg["tf"], "delay", w.chart_delay())
for sc in (0.4, 0.55, 0.75, 1.0):
    w.apply_scale(sc); drain(w,0.3)
    w.show_tab("rates"); w.update_rows(); w.show_tab("chart"); drain(w,0.3); w.draw_chart(); w.set_chart_type("line"); w.set_chart_type("candles")
    print("scale", sc, "small", w.small, "rows", len(w.rows), "name?", [r["name"] is not None for r in w.rows.values()][:1], "spark?", [r["spark"] is not None for r in w.rows.values()][:1], "price font", w.rows[w.cfg["coins"][0]]["price"].cfgd.get("font"))
w.apply_scale(1.0)
w.show_tab("news"); w.open_chart("ethereum"); w.set_tf("4h"); w.set_chart_coin("ripple"); drain(w)
for th in m.PRESETS: w._set_theme(th)
w._restyle(); w.toggle_compact(); w.toggle_compact()
w.open_settings(); w.open_look(); w.open_coins(); drain(w)
w._pick_source("Bybit"); w._set_interval("5"); w._pick_bg(); w._pick_accent(); w._reset_colors()
w._toggle_key("dogecoin","dogecoin",m.tk.BooleanVar(value=True),"doge","Dogecoin"); print("coins", w.cfg["coins"][-1], w.cfg["names"].get("dogecoin"))
w.cfg["coins"]=[f"c{i}" for i in range(15)]; v=m.tk.BooleanVar(value=True); w._toggle_key("zzz","zzz",v,"z","Z"); print("limit enforced", v.get() is False)
w.market_error="нет связи"; w.update_status(); w.render_rates(); w._menu(type("E",(),{"x_root":1,"y_root":1})()); w._source_menu(type("E",(),{"x_root":1,"y_root":1})())
# ---- strip mode
w.cfg["coins"]=["bitcoin","ethereum","ripple","solana"]; w.rows_sig=None; w.render_rates()
w.set_strip("top"); drain(w,0.5); w.update_strip()
print("strip on", w.strip_on, "cells", len(w.strip_rows), "cfg", w.cfg["strip"])
assert w.strip_on and list(w.strip_rows)==w.cfg["coins"]
w._toggle_key("dogecoin","dogecoin",m.tk.BooleanVar(value=True),"doge","Dogecoin"); drain(w,0.3)
assert "dogecoin" in w.strip_rows, "strip rebuilt after adding coin"
w.remove_coin("dogecoin"); assert "dogecoin" not in w.strip_rows
w.apply_scale(0.5); assert w.strip_on and w.strip_rows; w.apply_scale(1.0)
w._menu(type("E",(),{"x_root":1,"y_root":1})()); w.toggle_strip_full(); assert w.cfg["strip_full"]; w.toggle_strip_full()
w.market_error="нет связи"; w.update_strip(); w.market_error=""
w._strip_drag_start(type("E",(),{"x_root":5,"y_root":5})()); w._strip_drag_move(type("E",(),{"x_root":6,"y_root":900})()); w.root.winfo_y=lambda:900; w._strip_drag_end(None)
print("after drag strip =", w.cfg["strip"]); assert w.cfg["strip"]=="bottom" and w.cfg["strip_y"]==900
w.toggle_strip_snap(); w._strip_drag_start(type("E",(),{"x_root":5,"y_root":5})()); w._strip_drag_move(type("E",(),{"x_root":6,"y_root":6})()); w._strip_drag_end(None); assert w.cfg["strip_y"] is None; w.toggle_strip_snap()
w.root.winfo_y=lambda:100
w._set_strip_option("Полоса сверху"); assert w.cfg["strip"]=="top"; w._set_strip_option("Полоса снизу"); assert w.cfg["strip"]=="bottom"
w._set_theme("cyber"); assert w.strip_on and w.strip_rows
w._restyle(); w.open_settings(); w.open_look(); w.open_coins(); w._restyle()
w.set_strip("top"); w.cfg["coins"]=["bitcoin","ethereum","ripple","solana"]; w.rows_sig=None; w.render_rates()
drain(w,0.5); assert w.fng==27, w.fng
w.set_strip_width(1000); assert w._strip_shown==5, w._strip_shown
assert w.strip_cells[0][2] is w.fng_row
w.set_strip_width(100); assert w._strip_shown==4, w._strip_shown
w.set_strip_width(60); assert w._strip_shown==2, w._strip_shown
w._strip_resize_move(type("E",(),{"x_root":1000+10})()); assert w.cfg["strip_w"] is not None
w.set_strip_width(10); assert w._strip_shown==0
w.set_strip_width(None); assert w._strip_shown==5 and w.cfg["strip_w"] is None
w.cfg["strip_w"]=100; w.update_strip(); w._toggle_key("dogecoin","dogecoin",m.tk.BooleanVar(value=True),"doge","Dogecoin"); assert len(w.strip_cells)==6
w.remove_coin("dogecoin"); w.toggle_fng(); assert w.fng_row is None and len(w.strip_cells)==4; w.toggle_fng(); assert w.fng_row is not None; w.set_strip("off"); w.on_fng("k",33,None,0); w.on_fng("k",None,OSError(),0); assert w.fng==33; w.set_strip("top"); w.set_strip_width(None); w._menu(type("E",(),{"x_root":1,"y_root":1})())
print("strip width OK")
w.set_strip("top"); w.set_strip_fs(30); assert w.strip_fs()==30; w._strip_wheel(type("E",(),{"delta":-120})()); assert w.strip_fs()==28; w.set_strip_fs(1); assert w.strip_fs()==8
w.toggle_strip_over(); w.toggle_strip_over(); w.open_look(); w._strip_fs_slider("20")
w.set_strip("off"); assert not w.strip_on and not w.strip_rows
print("strip OK")

# ---- обновления и связь
import hashlib as _h
w.on_update("auto",{"version":"0.0.1"},None,0); assert w.update_info is None
good=("VERSION = \"9.9.9\"\nclass CryptoWidget: pass\n").encode()
info={"version":"9.9.9","url":"https://x/y.py","sha256":_h.sha256(good).hexdigest(),"notes":"новое","contact":"https://t.me/me","donate":[{"name":"XRP","address":"rXYZ"}]}
w.on_update("auto",info,None,0)
assert w.update_info and w.has_links() and w.links["donate"]==[("XRP","rXYZ")], w.links
assert w.cfg["update_seen"]=="9.9.9"
w.open_update(); w.open_about(); w._copy("rXYZ"); w._menu(type("E",(),{"x_root":1,"y_root":1})()); w.build_ui(); w.set_strip("top"); w.set_strip("off")
w.open_settings(); w._restyle()
saved=[]; m.install_update=lambda raw,path: saved.append((raw,path)); rs=[]; m.restart_self=lambda: rs.append(1)
m.http_get=lambda url,timeout=8: good
w.do_update(); drain(w,0.5); assert saved and saved[0][0]==good and rs, (saved, rs)
w._updating=False; m.http_get=lambda url,timeout=8: good+b"x"; saved.clear(); rs.clear(); w.do_update(); drain(w,0.5); assert not saved and not rs
w.on_update("manual",None,OSError("x"),0); w.check_updates(manual=True)
w.on_update("auto",{"version":"0.0.1"},None,0); assert w.update_info is None
print("update OK")

# ---- английский интерфейс: все окна открываются без ошибок
m.set_lang("en"); assert m.LANG=="en"
w.build_ui(); w.open_settings(); w.open_look(); w.open_coins(); w.open_about(); w.open_update(); w.show_tab("news"); w.show_tab("chart"); w.show_tab("rates")
w._set_lang_option("English"); w._set_lang_option("Русский"); assert w.cfg["lang"]=="ru" and m.LANG=="ru"
w.build_ui(); w.open_settings()
print("lang OK")

w.close(); print("OK")
