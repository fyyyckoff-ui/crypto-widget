const a = require("./web/app.js");
let ok = 0, n = 0;
const check = (name, c) => { n++; if (c) ok++; console.log((c ? "PASS " : "FAIL ") + name); };
check("normKey basic", a.normKey("xrp") === "XRP" && a.normKey(" sol ") === "SOL");
check("normKey pairs", a.normKey("xrp/btc") === "XRP/BTC" && a.normKey("eth-btc") === "ETH/BTC" && a.normKey("xrp/usdt") === "XRP");
check("normKey rejects", a.normKey("") === null && a.normKey("a") === null && a.normKey("btc/xyz") === null && a.normKey("a b/c") === null && a.normKey("<script>") === null);
check("pairSymbol", a.pairSymbol("BTC") === "BTCUSDT" && a.pairSymbol("XRP/BTC") === "XRPBTC");
check("fmtPrice usd", a.fmtPrice(97123.4, "USDT") === "$97 123" && a.fmtPrice(2.345, "USDT") === "$2.35" && a.fmtPrice(0.0123, "USDT") === "$0.0123" && a.fmtPrice(0.000012, "USDT") === "$0.000012");
check("fmtPrice btc", a.fmtPrice(0.00001669, "BTC") === "0.00001669" && a.fmtPrice(2.5, "BTC") === "2.5000" && a.fmtPrice(null, "BTC") === "—");
check("fmtPct", a.fmtPct(7.78) === "+7.78%" && a.fmtPct(-1.3) === "-1.30%" && a.fmtPct(null) === "—");
check("fng color ends", a.fngColor(0) === "#ff1f1f" && a.fngColor(100) === "#00ff55" && a.fngColor(50) === "#ffd23f" && a.fngColor(-9) === "#ff1f1f");
check("fng text", [0, 24, 25, 44, 45, 55, 56, 75, 76, 100].map(a.fngText).join() === "Кр. страх,Кр. страх,Страх,Страх,Нейтрально,Нейтрально,Жадность,Жадность,Кр. жадность,Кр. жадность");
check("isNewer", a.isNewer("2.10.0", "2.9.9") && !a.isNewer("2.6.0", "2.6.0") && !a.isNewer("2.5", "2.6.0") && a.isNewer("3", "2.6.0") && a.isNewer("2.6.1", "2.6"));
check("cleanLinks", JSON.stringify(a.cleanLinks({ contact: "https://t.me/x", donate_url: "javascript:alert(1)", donate: [{ name: "XRP", address: "rA" }, { name: "x" }, null] })) === JSON.stringify({ contact: "https://t.me/x", donate: [{ name: "XRP", address: "rA" }] }));
check("cleanLinks junk", JSON.stringify(a.cleanLinks(null)) === "{}" && JSON.stringify(a.cleanLinks("x")) === "{}");
const c = a.sanitizeCfg({ coins: ["btc", "BTC", "bad coin!", "xrp/btc"], interval: 7, view: "strip", fng: false });
check("sanitizeCfg", JSON.stringify(c) === JSON.stringify({ coins: ["BTC", "XRP/BTC"], interval: 2, view: "strip", fng: false, source: "binance", theme: "neon" }));
check("sanitizeCfg source", a.sanitizeCfg({ source: "kucoin" }).source === "kucoin" && a.sanitizeCfg({ source: "evil" }).source === "binance" && a.sanitizeCfg({ source: "constructor" }).source === "binance");
check("sanitizeCfg defaults", a.sanitizeCfg(null).coins.length === 4 && a.sanitizeCfg({ coins: [] }).coins.length === 4 && a.sanitizeCfg(5).view === "cards");
check("sanitizeCfg limit", a.sanitizeCfg({ coins: Array.from({ length: 30 }, (_, i) => "C" + (i + 10)) }).coins.length === 15);

check("sanitizeCfg theme", a.sanitizeCfg({ theme: "matrix" }).theme === "matrix" && a.sanitizeCfg({ theme: "x" }).theme === "neon" && a.sanitizeCfg({ theme: "toString" }).theme === "neon");
const tv = a.themeVars("matrix"), tg = a.themeVars("gray");
check("themeVars matrix", tv.bg === "#06100a" && tv.acc === "#39ff88" && tv.acc2 === "#00e5ff" && /^#[0-9a-f]{6}$/.test(tv.line) && /^#[0-9a-f]{6}$/.test(tv.dim));
check("themeVars gray (card computed)", tg.card === a.mixColor("#2b2d31", "#ffffff", 0.07) && a.themeVars("nope").bg === "#0b0e1a");
check("all themes valid", Object.keys(a.THEMES).join() === "neon,cyber,matrix,ice,gray");

// сетевая часть на подставном fetch
global.fetch = async (url) => {
  const u = decodeURIComponent(url);
  if (u.includes("symbols=")) {
    const syms = JSON.parse(u.split("symbols=")[1]);
    if (syms.includes("BADUSDT")) return { ok: false, status: 400, json: async () => ({}) };
    const P = { BTCUSDT: "100000", XRPUSDT: "2", XRPBTC: "0.00002", XLMUSDT: "0.1244", XLMBTC: "0.0000019" };   // XLMBTC — «мёртвая» пара
    return { ok: true, json: async () => syms.map((s, i) => ({ symbol: s, lastPrice: P[s] || String(100 + i), priceChangePercent: "1.5" })) };
  }
  if (u.includes("symbol=BADUSDT")) return { ok: false, status: 400, json: async () => ({}) };
  if (u.includes("symbol=")) { const s = u.split("symbol=")[1]; return { ok: true, json: async () => ({ symbol: s, lastPrice: "7", priceChangePercent: "-2" }) }; }
  if (u.includes("bybit.com")) return { ok: true, json: async () => ({ result: { list: [{ symbol: "BTCUSDT", lastPrice: "100000", price24hPcnt: "0.02" }, { symbol: "XRPUSDT", lastPrice: "2", price24hPcnt: "-0.01" }] } }) };
  if (u.includes("okx.com")) return { ok: true, json: async () => ({ data: [{ instId: "BTC-USDT", last: "100000", open24h: "98000" }, { instId: "XRP-USDT", last: "2", open24h: "2" }] }) };
  if (u.includes("kucoin.com")) return { ok: true, json: async () => ({ data: { ticker: [{ symbol: "BTC-USDT", last: "100000", changeRate: "0.03" }, { symbol: "XLM-USDT", last: "0.1244", changeRate: "0.03" }, { symbol: "XLM-BTC", last: "0.0000019", changeRate: "-0.08" }, { symbol: "OLD-USDT", last: "0", changeRate: "0" }] } }) };
  if (u.includes("gateio.ws")) return { ok: true, json: async () => ([{ currency_pair: "BTC_USDT", last: "100000", change_percentage: "1.25" }]) };
  if (u.includes("bitget.com")) return { ok: true, json: async () => ({ data: [{ symbol: "BTCUSDT", lastPr: "100000", change24h: "0.05" }] }) };
  if (u.includes("alternative.me")) return { ok: true, json: async () => ({ data: [{ value: "27" }] }) };
  return { ok: false, status: 404, json: async () => ({}) };
};
(async () => {
  let r;
  r = await a.fetchTickers(["BTC", "XRP"], "bybit");
  check("bybit", r.BTCUSDT.price === 100000 && Math.abs(r.BTCUSDT.pct - 2) < 1e-9 && r.XRPUSDT.price === 2 && Math.abs(r.XRPUSDT.pct + 1) < 1e-9);
  r = await a.fetchTickers(["BTC", "XRP"], "okx");
  check("okx", Math.abs(r.BTCUSDT.pct - (100000 / 98000 - 1) * 100) < 1e-9 && r.XRPUSDT.pct === 0);
  r = await a.fetchTickers(["BTC", "XLM/BTC", "XLM"], "kucoin");
  check("kucoin (чужие пары отфильтрованы)", Math.abs(r.BTCUSDT.pct - 3) < 1e-9 && !r.OLDUSDT && Math.abs(r.XLMBTC.price - 0.1244 / 100000) < 1e-15);
  r = await a.fetchTickers(["BTC"], "gate");
  check("gate", r.BTCUSDT.price === 100000 && r.BTCUSDT.pct === 1.25);
  r = await a.fetchTickers(["BTC"], "bitget");
  check("bitget", Math.abs(r.BTCUSDT.pct - 5) < 1e-9);
  let thr = false; try { await a.fetchTickers(["ZZZ"], "gate"); } catch (e) { thr = true; }
  check("биржа без нужной пары -> ошибка", thr);
  check("parseBulk мусор", Object.keys(a.parseBulk("bybit", null)).length === 0 && Object.keys(a.parseBulk("gate", {})).length === 0);
  r = await a.fetchTickers(["BTC", "XRP/BTC"]);
  check("fetchTickers batch", r.BTCUSDT.price === 100000 && r.XRPBTC.price === 0.00002 && r.BTCUSDT.pct === 1.5);
  r = await a.fetchTickers(["XLM/BTC"]);
  check("мёртвая пара XLM/BTC заменена расчётом через USDT", Math.abs(r.XLMBTC.price - 0.1244 / 100000) < 1e-15, r.XLMBTC.price);
  check("процент расчётной пары", Math.abs(r.XLMBTC.pct) < 1e-9, r.XLMBTC.pct);
  r = await a.fetchTickers(["BTC", "BAD"]);
  check("fetchTickers falls back to single symbols", r.BTCUSDT.price === 7 && !r.BADUSDT);
  let threw = false;
  try { await a.fetchTickers(["BAD"]); } catch (e) { threw = true; }
  check("fetchTickers throws when nothing works", threw);
  check("fetchFng", (await a.fetchFng()) === 27);
  console.log(`${ok}/${n}`);
  process.exit(ok === n ? 0 : 1);
})();
