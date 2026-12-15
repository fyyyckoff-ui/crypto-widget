"use strict";
const VERSION = "__VERSION__";
const HOSTS = ["https://api.binance.com", "https://data-api.binance.vision"];
const DEFAULT_COINS = ["BTC", "ETH", "XRP", "SOL"];
const MAX_COINS = 15;
const BRIDGE = (typeof window !== "undefined" && window.AndroidBridge && typeof window.AndroidBridge.siteUrl === "function") ? window.AndroidBridge : null;
function bridgeCall(name, ...args) { try { return BRIDGE && BRIDGE[name] ? BRIDGE[name](...args) : undefined; } catch (e) { return undefined; } }
const SITE = (() => { const u = String(bridgeCall("siteUrl") || ""); return u && !u.endsWith("/") ? u + "/" : u; })();
const COLORS = { up: "#00ff55", down: "#ff1f1f", dim: "#aab6d3", fg: "#ffffff", mid: "#ffd23f" };

const tr = (typeof window !== "undefined" && window.cwTr) || ((s, ...a) => { let r = s; a.forEach((v, i) => { r = r.split("{" + i + "}").join(String(v)); }); return r; });

// ---------- чистая логика (проверяется тестами в node) ----------
function normKey(input) {
  const m = String(input).trim().toUpperCase().replace(/\s+/g, "").match(/^([A-Z0-9]{2,10})(?:[\/-](USDT|BTC|ETH))?$/);
  if (!m) return null;
  return m[2] && m[2] !== "USDT" ? `${m[1]}/${m[2]}` : m[1];
}
function parseKey(key) {
  const [base, quote] = String(key).toUpperCase().split("/");
  return { base, quote: quote || "USDT" };
}
function pairSymbol(key) { const p = parseKey(key); return p.base + p.quote; }

function fmtPrice(v, quote) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  const grp = (n, d) => {                      // пробелы только в целой части
    const [i, f] = n.toFixed(d).split(".");
    return i.replace(/\B(?=(\d{3})+(?!\d))/g, " ") + (f ? "." + f : "");
  };
  if (quote === "BTC" || quote === "ETH") return v >= 1 ? grp(v, 4) : (v.toFixed(8).replace(/0+$/, "").replace(/\.$/, "") || "0");
  if (v >= 1000) return "$" + grp(v, 0);
  if (v >= 1) return "$" + grp(v, 2);
  if (v >= 0.01) return "$" + v.toFixed(4);
  return "$" + v.toFixed(8).replace(/0+$/, "");
}
function fmtPct(p) { return p === null || p === undefined || Number.isNaN(p) ? "—" : (p >= 0 ? "+" : "") + p.toFixed(2) + "%"; }

function hexToRgb(h) { return [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)); }
function mixColor(a, b, f) {
  const x = hexToRgb(a), y = hexToRgb(b);
  return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * f).toString(16).padStart(2, "0")).join("");
}
function fngColor(v) {
  v = Math.max(0, Math.min(100, v));
  return v < 50 ? mixColor(COLORS.down, COLORS.mid, v / 50) : mixColor(COLORS.mid, COLORS.up, (v - 50) / 50);
}
function fngText(v) {
  return v < 25 ? "Кр. страх" : v < 45 ? "Страх" : v < 56 ? "Нейтрально" : v < 76 ? "Жадность" : "Кр. жадность";
}

function parseVersion(v) { return (String(v).match(/\d+/g) || ["0"]).slice(0, 4).map(Number); }
function isNewer(a, b) {
  const x = parseVersion(a), y = parseVersion(b);
  for (let i = 0; i < Math.max(x.length, y.length); i++) {
    const p = x[i] || 0, q = y[i] || 0;
    if (p !== q) return p > q;
  }
  return false;
}
function cleanLinks(d) {
  const out = {};
  if (!d || typeof d !== "object") return out;
  for (const k of ["contact", "donate_url"]) {
    if (typeof d[k] === "string" && /^(https?:\/\/|tg:\/\/)/.test(d[k]) && d[k].length < 300) out[k] = d[k];
  }
  if (Array.isArray(d.donate)) {
    out.donate = d.donate
      .filter((x) => x && typeof x.name === "string" && typeof x.address === "string" &&
        x.name.length > 0 && x.name.length < 40 && x.address.length > 0 && x.address.length < 200)
      .slice(0, 6);
  }
  return out;
}
const THEMES = {
  neon: { bg: "#0b0e1a", card: "#121830", accent: "#00f0ff", accent2: "#ff2bd6" },
  cyber: { bg: "#120a1f", card: "#1c1030", accent: "#ff2bd6", accent2: "#ffe600" },
  matrix: { bg: "#06100a", card: "#0c1c12", accent: "#39ff88", accent2: "#00e5ff" },
  ice: { bg: "#0a1424", card: "#11213a", accent: "#7dd3ff", accent2: "#b38cff" },
  gray: { bg: "#2b2d31", card: null, accent: "#7db2ff", accent2: "#9b6bff" },
};
function themeVars(name) {          // те же цвета, что и в программе для ПК
  const p = THEMES[name] || THEMES.neon;
  const card = p.card || mixColor(p.bg, "#ffffff", 0.07);
  return { bg: p.bg, card, line: mixColor(card, p.accent, 0.4), dim: mixColor(p.bg, "#ffffff", 0.78), acc: p.accent, acc2: p.accent2 };
}
function sanitizeCfg(c) {
  const out = { coins: DEFAULT_COINS.slice(), interval: 2, view: "cards", fng: true, source: "binance", theme: "neon" };
  if (c && typeof c === "object") {
    if (Array.isArray(c.coins)) {
      const ks = [...new Set(c.coins.map(normKey).filter(Boolean))].slice(0, MAX_COINS);
      if (ks.length) out.coins = ks;
    }
    if ([1, 2, 5, 15, 60].includes(Number(c.interval))) out.interval = Number(c.interval);
    if (c.view === "strip") out.view = "strip";
    if (c.fng === false) out.fng = false;
    if (typeof c.theme === "string" && Object.prototype.hasOwnProperty.call(THEMES, c.theme)) out.theme = c.theme;
    if (typeof c.source === "string" && Object.prototype.hasOwnProperty.call(SOURCES, c.source)) out.source = c.source;
  }
  return out;
}

// ---------- сеть ----------
async function getJson(url, timeout = 8000) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), timeout);
  try {
    const r = await fetch(url, { signal: ctl.signal, cache: "no-store" });
    if (!r.ok) throw new Error("HTTP " + r.status);
    return await r.json();
  } finally { clearTimeout(t); }
}
async function binance(path) {
  let last;
  for (const h of HOSTS) {
    try { return await getJson(h + path); } catch (e) { last = e; }
  }
  throw last;
}
// Биржи: bulk-эндпоинты без ключа. Символы приводятся к виду BTCUSDT.
const SOURCES = {
  binance: "Binance",
  bybit: "Bybit",
  okx: "OKX",
  kucoin: "KuCoin",
  gate: "Gate.io",
  bitget: "Bitget",
};
const BULK_URL = {
  bybit: "https://api.bybit.com/v5/market/tickers?category=spot",
  okx: "https://www.okx.com/api/v5/market/tickers?instType=SPOT",
  kucoin: "https://api.kucoin.com/api/v1/market/allTickers",
  gate: "https://api.gateio.ws/api/v4/spot/tickers",
  bitget: "https://api.bitget.com/api/v2/spot/market/tickers",
};
const sym0 = (x) => String(x).replace(/[-_\/]/g, "").toUpperCase();
// Разбор ответа биржи -> { BTCUSDT: {price, pct} }
function parseBulk(source, j) {
  const out = {};
  const put = (sym, price, pct) => {
    const p = +price;
    if (sym && p > 0 && isFinite(p)) out[sym0(sym)] = { price: p, pct: isFinite(+pct) ? +pct : 0 };
  };
  if (source === "bybit") {
    for (const t of (j && j.result && j.result.list) || []) put(t.symbol, t.lastPrice, t.price24hPcnt * 100);
  } else if (source === "okx") {
    for (const t of (j && j.data) || []) {
      const last = +t.last, open = +t.open24h;
      put(t.instId, last, open > 0 ? (last / open - 1) * 100 : 0);
    }
  } else if (source === "kucoin") {
    for (const t of (j && j.data && j.data.ticker) || []) put(t.symbol, t.last, t.changeRate * 100);
  } else if (source === "gate") {
    for (const t of Array.isArray(j) ? j : []) put(t.currency_pair, t.last, t.change_percentage);
  } else if (source === "bitget") {
    for (const t of (j && j.data) || []) put(t.symbol || t.instId, t.lastPr, t.change24h * 100);
  }
  return out;
}
// Пары к BTC/ETH на бирже бывают «мёртвыми»: сверяем с курсом через USDT
function crossFix(keys, out) {
  for (const k of keys) {
    const p = parseKey(k);
    if (p.quote === "USDT") continue;
    const b = out[p.base + "USDT"], q = out[p.quote + "USDT"], s = pairSymbol(k), cur = out[s];
    if (!b || !q || !(b.price > 0) || !(q.price > 0)) continue;
    const cross = b.price / q.price;
    if (!cur || !(cur.price > 0) || Math.abs(cur.price / cross - 1) > 0.03) {
      out[s] = { price: cross, pct: ((1 + b.pct / 100) / (1 + q.pct / 100) - 1) * 100 };
    }
  }
  return out;
}
function wantedSymbols(keys) {
  const syms = new Set(keys.map(pairSymbol));
  for (const k of keys) {
    const p = parseKey(k);
    if (p.quote !== "USDT") { syms.add(p.base + "USDT"); syms.add(p.quote + "USDT"); }
  }
  return [...syms];
}
async function fetchTickers(keys, source = "binance") {
  const all = wantedSymbols(keys);
  if (source !== "binance" && BULK_URL[source]) {
    const j = await getJson(BULK_URL[source], 15000);
    const whole = parseBulk(source, j);
    const out = {};
    for (const s of all) if (whole[s]) out[s] = whole[s];
    if (!Object.keys(out).length) throw new Error("пустой ответ");
    return crossFix(keys, out);
  }
  let list;
  try {
    list = await binance("/api/v3/ticker/24hr?symbols=" + encodeURIComponent(JSON.stringify(all)));
  } catch (e) {            // один неверный символ ломает весь пакет — спрашиваем по одному
    const res = await Promise.allSettled(all.map((s) => binance("/api/v3/ticker/24hr?symbol=" + s)));
    list = res.filter((r) => r.status === "fulfilled").map((r) => r.value);
    if (!list.length) throw e;
  }
  const out = {};
  for (const t of list) out[t.symbol] = { price: +t.lastPrice, pct: +t.priceChangePercent };
  return crossFix(keys, out);
}
async function fetchFng() {
  const d = await getJson("https://api.alternative.me/fng/?limit=1", 10000);
  const v = parseInt(d.data[0].value, 10);
  if (!(v >= 0 && v <= 100)) throw new Error("bad fng");
  return v;
}

if (typeof module !== "undefined") {
  module.exports = { normKey, parseKey, pairSymbol, fmtPrice, fmtPct, fngColor, fngText, parseVersion, isNewer, cleanLinks, sanitizeCfg, mixColor, THEMES, themeVars, fetchTickers, fetchFng, parseBulk, SOURCES };
}

// ---------- интерфейс ----------
if (typeof window !== "undefined") {
  const $ = (id) => document.getElementById(id);
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* приватный режим */ } },
  };
  let cfg = sanitizeCfg(store.get("cw.cfg", null));
  let links = cleanLinks(store.get("cw.links", {}));
  let data = {}, prev = {}, fng = store.get("cw.fng", null), busy = false, timer = null, rows = {};

  const save = () => { store.set("cw.cfg", cfg); bridgeCall("saveCoins", cfg.coins.join(",")); bridgeCall("saveSource", cfg.source); bridgeCall("saveTheme", cfg.theme); };
  function openLink(url) { if (BRIDGE) bridgeCall("openUrl", String(url)); else window.open(url, "_blank", "noopener"); }

  function build() {
    const list = $("list");
    list.className = cfg.view === "strip" ? "strip" : "";
    list.innerHTML = "";
    rows = {};
    if (cfg.view === "strip" && cfg.fng) {
      const c = document.createElement("div");
      c.className = "cell";
      c.innerHTML = '<span class="price fng-num" id="strip-fng">—</span>';
      list.appendChild(c);
    }
    for (const key of cfg.coins) {
      const p = parseKey(key), el = document.createElement("div");
      el.className = cfg.view === "strip" ? "cell" : "card";
      el.innerHTML = cfg.view === "strip"
        ? '<span class="sym"></span><span class="price">…</span><span class="pct"></span>'
        : '<div><div class="sym"></div><div class="quote"></div></div><div><div class="price">…</div><div class="pct"></div></div>';
      el.querySelector(".sym").textContent = p.base + (cfg.view === "strip" && p.quote !== "USDT" ? "/" + p.quote : "");
      const q = el.querySelector(".quote"); if (q) q.textContent = p.quote === "USDT" ? "USDT" : tr("в {0}", p.quote);
      list.appendChild(el);
      rows[key] = { el, price: el.querySelector(".price"), pct: el.querySelector(".pct") };
    }
    paint(); paintFng();
  }

  function paint() {
    for (const key of cfg.coins) {
      const r = rows[key], t = data[pairSymbol(key)];
      if (!r) continue;
      if (!t) { r.price.textContent = "—"; r.pct.textContent = Object.keys(data).length ? tr("нет пары") : ""; continue; }
      const col = t.pct >= 0 ? COLORS.up : COLORS.down, quote = parseKey(key).quote;
      r.price.textContent = fmtPrice(t.price, quote);
      r.pct.textContent = fmtPct(t.pct);
      r.pct.style.color = col;
      r.el.style.borderLeftColor = col;
      const old = prev[key];
      if (old !== undefined && old !== t.price) {
        r.price.classList.add(t.price > old ? "flash-up" : "flash-down");
        setTimeout(() => r.price.classList.remove("flash-up", "flash-down"), 450);
      }
      prev[key] = t.price;
    }
  }

  function paintFng() {
    const el = $("fng");
    el.hidden = !cfg.fng || cfg.view === "strip";      // в полосе число стоит первой ячейкой
    const text = fng === null ? "—" : String(fng);
    const col = fng === null ? COLORS.dim : fngColor(fng);
    el.textContent = fng === null ? "F&G —" : `F&G ${fng} ${tr(fngText(fng))}`;
    el.style.color = col;
    const s = document.getElementById("strip-fng");
    if (s) { s.textContent = text; s.style.color = col; }
  }

  async function refresh() {
    if (busy || document.hidden) return;
    busy = true;
    try {
      data = await fetchTickers(cfg.coins, cfg.source);
      $("dot").className = "dot ok"; $("note").textContent = "";
      paint();
    } catch (e) {
      $("dot").className = "dot bad";
      $("note").textContent = tr("Нет связи с биржей — показаны последние данные");
    } finally { busy = false; }
  }
  function schedule() {
    clearInterval(timer);
    // тяжёлые «пакетные» ответы других бирж не чаще, чем раз в 5 секунд
    timer = setInterval(refresh, (cfg.source === "binance" ? cfg.interval : Math.max(5, cfg.interval)) * 1000);
  }
  async function refreshFng() {
    if (!cfg.fng) return;
    try { fng = await fetchFng(); store.set("cw.fng", fng); paintFng(); } catch (e) { /* оставляем прежнее */ }
  }

  // ----- настройки
  function renderChips() {
    const box = $("chips");
    box.innerHTML = "";
    for (const key of cfg.coins) {
      const c = document.createElement("span");
      c.className = "chip";
      c.textContent = key;
      const x = document.createElement("button");
      x.textContent = "✕"; x.setAttribute("aria-label", tr("Убрать {0}", key));
      x.onclick = () => {
        if (cfg.coins.length <= 1) return;
        cfg.coins = cfg.coins.filter((k) => k !== key); save(); renderChips(); build(); refresh();
      };
      c.appendChild(x); box.appendChild(c);
    }
  }
  $("add-form").onsubmit = async (e) => {
    e.preventDefault();
    const key = normKey($("add-input").value), msg = $("add-msg");
    if (!key) { msg.textContent = tr("Введите тикер, например sol или xrp/btc"); return; }
    if (cfg.coins.includes(key)) { msg.textContent = tr("Уже в списке"); return; }
    if (cfg.coins.length >= MAX_COINS) { msg.textContent = tr("Не больше {0} монет", MAX_COINS); return; }
    msg.textContent = tr("Проверяю…");
    try {
      const r = await fetchTickers([key], cfg.source);
      if (!r[pairSymbol(key)]) throw new Error("нет пары");
    } catch (err) { msg.textContent = tr("Такой пары нет на бирже {0}", SOURCES[cfg.source]); return; }
    cfg.coins.push(key); save(); $("add-input").value = ""; msg.textContent = tr("Добавлено: {0}", key);
    renderChips(); build(); refresh();
  };
  $("view").onchange = (e) => { cfg.view = e.target.value; save(); build(); };
  function applyTheme() {
    const v = themeVars(cfg.theme), r = document.documentElement.style;
    r.setProperty("--bg", v.bg); r.setProperty("--card", v.card); r.setProperty("--line", v.line);
    r.setProperty("--dim", v.dim); r.setProperty("--acc", v.acc); r.setProperty("--acc2", v.acc2);
    const m = document.querySelector('meta[name="theme-color"]'); if (m) m.setAttribute("content", v.bg);
  }
  applyTheme();
  $("theme").value = cfg.theme;
  $("theme").onchange = (e) => { cfg.theme = e.target.value; save(); applyTheme(); };
  $("lang").value = window.cwStored || "auto";
  $("lang").onchange = (e) => { if (window.cwSetLang) window.cwSetLang(e.target.value); location.reload(); };
  $("source").value = cfg.source;
  $("source").onchange = (e) => {
    cfg.source = e.target.value; save(); data = {}; schedule(); build(); refresh();
  };
  $("interval").onchange = (e) => { cfg.interval = Number(e.target.value); save(); schedule(); };
  $("fng-on").onchange = (e) => { cfg.fng = e.target.checked; save(); build(); refreshFng(); };
  $("btn-set").onclick = () => { $("sheet").hidden = false; };
  $("sheet-x").onclick = () => { $("sheet").hidden = true; };
  $("sheet").onclick = (e) => { if (e.target.id === "sheet") $("sheet").hidden = true; };
  $("btn-heart").onclick = () => { $("sheet").hidden = false; $("links").scrollIntoView({ behavior: "smooth" }); };

  // ----- плавающее окно (только в приложении Android)
  const hasOverlay = !!(BRIDGE && BRIDGE.overlayState);
  function ovState() { try { return JSON.parse(bridgeCall("overlayState")); } catch (e) { return null; } }
  function ovSync() {
    const st = ovState(); if (!st) return;
    $("ov-on").checked = !!st.on; $("ov-alpha").value = st.alpha; $("ov-fs-win").value = st.fsWin; $("ov-fs-strip").value = st.fsStrip;
    $("ov-mode").value = st.mode; $("ov-every").value = String(st.every); $("ov-lines").value = String(st.lines || 2);
    $("ov-msg").textContent = st.can ? "" : tr("Нужно разрешение «Поверх других приложений».");
  }
  function ovApply() { bridgeCall("overlaySet", Number($("ov-alpha").value), Number($("ov-fs-win").value), Number($("ov-fs-strip").value), Number($("ov-every").value), $("ov-mode").value); }
  if (hasOverlay) {
    $("ov").hidden = false;
    ovSync();
    $("ov-on").onchange = (e) => {
      ovApply();
      const r = bridgeCall("overlayToggle", e.target.checked);
      if (r === "perm") {
        e.target.checked = false;
        $("ov-msg").textContent = tr("Откроется экран настроек: включите «Разрешить отображение поверх других приложений» для Crypto Widget и вернитесь сюда.");
        bridgeCall("overlayPermission");
      }
    };
    ["ov-alpha", "ov-fs-win", "ov-fs-strip"].forEach((id) => { $(id).oninput = ovApply; });
    ["ov-mode", "ov-every"].forEach((id) => { $(id).onchange = ovApply; });
    $("ov-lines").onchange = () => bridgeCall("overlayLines", Number($("ov-lines").value));
    document.addEventListener("visibilitychange", () => { if (!document.hidden) ovSync(); });
    $("btn-set").addEventListener("click", ovSync);
  }

  // ----- связь, пожертвования, версия
  function renderLinks() {
    const has = !!(links.contact || links.donate_url || (links.donate && links.donate.length));
    $("btn-heart").hidden = !has;
    const bc = $("btn-contact");
    bc.hidden = !links.contact;
    bc.onclick = () => openLink(links.contact);
    const box = $("donate");
    box.innerHTML = "";
    const items = links.donate || [];
    box.hidden = !(links.donate_url || items.length);
    if (links.donate_url) {
      const b = document.createElement("button");
      b.textContent = tr("♥ Поддержать автора");
      b.onclick = () => openLink(links.donate_url);
      box.appendChild(b);
    }
    for (const d of items) {
      const w = document.createElement("div"); w.className = "don";
      const n = document.createElement("b"); n.textContent = d.name;
      const code = document.createElement("code"); code.textContent = d.address;
      const cp = document.createElement("button"); cp.textContent = tr("Копировать");
      cp.onclick = async () => {
        try { if (BRIDGE) bridgeCall("copy", d.address); else await navigator.clipboard.writeText(d.address); cp.textContent = tr("Скопировано ✓"); }
        catch (e) { cp.textContent = tr("Выделите и скопируйте вручную"); }
        setTimeout(() => (cp.textContent = tr("Копировать")), 1800);
      };
      w.append(n, code, cp); box.appendChild(w);
    }
  }
  async function loadManifest(manual) {
    try {
      const d = await getJson(SITE + "version.json?t=" + Date.now(), 8000);
      links = { ...links, ...cleanLinks(d) };
      store.set("cw.links", links); renderLinks();
      if (BRIDGE && d.android && isNewer(d.android.version, VERSION) && /^https:\/\//.test(String(d.android.url || ""))) {
        $("check-msg").textContent = tr("Вышла версия {0}", d.android.version);
        $("banner-text").textContent = tr("Доступна новая версия приложения") + (d.notes ? ": " + String(d.notes).slice(0, 120) : "");
        $("banner-btn").onclick = () => openLink(d.android.url);
        $("banner-x").onclick = () => { $("banner").hidden = true; };
        $("banner").hidden = false;
      } else if (!BRIDGE && isNewer(d.version, VERSION)) {
        $("check-msg").textContent = tr("Вышла версия {0}", d.version);
        if (swReg) swReg.update();
      } else if (manual) {
        $("check-msg").textContent = tr("У вас последняя версия ({0})", VERSION);
      }
      return d;
    } catch (e) {
      if (manual) $("check-msg").textContent = tr("Не удалось проверить обновления");
    }
  }
  $("btn-check").onclick = async () => {
    $("check-msg").textContent = tr("Проверяю…");
    if (swReg) { try { await swReg.update(); } catch (e) { /* офлайн */ } }
    loadManifest(true);
  };

  // ----- уведомление об обновлении (сервис-воркер)
  let swReg = null, reloading = false;
  function showBanner(worker, notes) {
    $("banner-text").textContent = tr("Доступна новая версия приложения") + (notes ? ": " + notes : "");
    $("banner").hidden = false;
    $("banner-btn").onclick = () => worker.postMessage({ type: "SKIP_WAITING" });
    $("banner-x").onclick = () => { $("banner").hidden = true; };
  }
  if (!BRIDGE && "serviceWorker" in navigator) {
    navigator.serviceWorker.register("sw.js").then(async (reg) => {
      swReg = reg;
      const announce = async (w) => { const d = await loadManifest(false); showBanner(w, d && d.notes ? String(d.notes).slice(0, 120) : ""); };
      if (reg.waiting && navigator.serviceWorker.controller) announce(reg.waiting);
      reg.addEventListener("updatefound", () => {
        const nw = reg.installing;
        nw.addEventListener("statechange", () => {
          if (nw.state === "installed" && navigator.serviceWorker.controller) announce(nw);
        });
      });
      setInterval(() => reg.update().catch(() => {}), 30 * 60 * 1000);
    }).catch(() => {});
    navigator.serviceWorker.addEventListener("controllerchange", () => {
      if (reloading) return; reloading = true; location.reload();
    });
  }
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) { refresh(); refreshFng(); if (swReg) swReg.update().catch(() => {}); }
  });

  // ----- старт
  $("ver").textContent = VERSION;
  $("view").value = cfg.view; $("interval").value = String(cfg.interval); $("fng-on").checked = cfg.fng;
  if (BRIDGE) { bridgeCall("saveCoins", cfg.coins.join(",")); bridgeCall("saveSource", cfg.source); bridgeCall("saveTheme", cfg.theme); bridgeCall("saveLang", window.cwLang || "ru"); document.querySelectorAll(".pwa-hint").forEach((e) => (e.hidden = true)); }
  renderChips(); renderLinks(); build(); refresh(); refreshFng(); schedule(); loadManifest(false);
  setInterval(refreshFng, 10 * 60 * 1000);
}
