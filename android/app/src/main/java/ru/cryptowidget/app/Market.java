package ru.cryptowidget.app;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Курсы с Binance и индекс страха и жадности (та же логика, что в веб-версии). */
final class Market {
    static final int UP = 0xFF00FF55;
    static final int DOWN = 0xFFFF1F1F;
    static final int DIM = 0xFFAAB6D3;
    static final int MID = 0xFFFFD23F;
    private static final String[] HOSTS = {"https://api.binance.com", "https://data-api.binance.vision"};

    private Market() {
    }

    /** Цвета тем как в версии для ПК: {фон, акцент}. */
    static int[] theme(String name) {
        if (name == null) {
            name = "neon";
        }
        switch (name) {
            case "cyber": return new int[]{0x120A1F, 0xFF2BD6};
            case "matrix": return new int[]{0x06100A, 0x39FF88};
            case "ice": return new int[]{0x0A1424, 0x7DD3FF};
            case "gray": return new int[]{0x2B2D31, 0x7DB2FF};
            default: return new int[]{0x0B0E1A, 0x00F0FF};
        }
    }

    /** Текст на языке интерфейса: язык приходит из веб-части (prefs "lang"), иначе язык телефона. */
    static String tr(android.content.Context ctx, String ru, String en) {
        String l = ctx.getSharedPreferences("cw", android.content.Context.MODE_PRIVATE).getString("lang", null);
        if (l == null) {
            String sys = Locale.getDefault().getLanguage();
            l = ("ru".equals(sys) || "uk".equals(sys) || "be".equals(sys) || "kk".equals(sys)) ? "ru" : "en";
        }
        return "ru".equals(l) ? ru : en;
    }

    static String get(String url, int timeoutMs) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(timeoutMs);
        c.setReadTimeout(timeoutMs);
        c.setRequestProperty("User-Agent", "CryptoWidget/1.0");
        try {
            int code = c.getResponseCode();
            if (code != 200) {
                throw new IOException("HTTP " + code);
            }
            InputStream in = c.getInputStream();
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int n;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
            }
            return out.toString("UTF-8");
        } finally {
            c.disconnect();
        }
    }

    /** "XRP/BTC" -> "XRPBTC", "BTC" -> "BTCUSDT". */
    static String pairSymbol(String key) {
        String[] p = key.toUpperCase(Locale.US).split("/");
        return p[0] + (p.length > 1 ? p[1] : "USDT");
    }

    static String quoteOf(String key) {
        String[] p = key.toUpperCase(Locale.US).split("/");
        return p.length > 1 ? p[1] : "USDT";
    }

    /** symbol -> {цена, изменение за 24 ч в %}. Пары к BTC/ETH сверяются с курсом через USDT: на бирже они бывают «мёртвыми». */
    static Map<String, double[]> tickers(List<String> keys, String src) throws Exception {
        java.util.LinkedHashSet<String> all = new java.util.LinkedHashSet<>();
        for (String k : keys) {
            all.add(pairSymbol(k));
            String quote = quoteOf(k);
            if (!"USDT".equals(quote)) {
                all.add(baseOf(k) + "USDT");
                all.add(quote + "USDT");
            }
        }
        Map<String, double[]> out = "binance".equals(src) || bulkUrl(src) == null ? rawTickers(new ArrayList<>(all)) : bulkTickers(src, all);
        for (String k : keys) {
            String quote = quoteOf(k);
            if ("USDT".equals(quote)) {
                continue;
            }
            double[] b = out.get(baseOf(k) + "USDT");
            double[] q = out.get(quote + "USDT");
            if (b == null || q == null || !(b[0] > 0) || !(q[0] > 0)) {
                continue;
            }
            double cross = b[0] / q[0];
            double[] cur = out.get(pairSymbol(k));
            if (cur == null || !(cur[0] > 0) || Math.abs(cur[0] / cross - 1) > 0.03) {
                out.put(pairSymbol(k), new double[]{cross, ((1 + b[1] / 100) / (1 + q[1] / 100) - 1) * 100});
            }
        }
        return out;
    }

    static String baseOf(String key) {
        String[] p = key.toUpperCase(java.util.Locale.US).split("/");
        return p[0];
    }

    static String bulkUrl(String src) {
        if (src == null) {
            return null;
        }
        switch (src) {
            case "bybit": return "https://api.bybit.com/v5/market/tickers?category=spot";
            case "okx": return "https://www.okx.com/api/v5/market/tickers?instType=SPOT";
            case "kucoin": return "https://api.kucoin.com/api/v1/market/allTickers";
            case "gate": return "https://api.gateio.ws/api/v4/spot/tickers";
            case "bitget": return "https://api.bitget.com/api/v2/spot/market/tickers";
            default: return null;
        }
    }

    private static String sym0(String s) {
        return s.replace("-", "").replace("_", "").replace("/", "").toUpperCase(Locale.US);
    }

    /** Разбор пакетного ответа биржи: символ (BTCUSDT) -> {цена, изменение %}; только нужные символы. */
    static Map<String, double[]> parseBulk(String src, String body, java.util.Set<String> wanted) throws Exception {
        Map<String, double[]> out = new LinkedHashMap<>();
        JSONArray a;
        switch (src) {
            case "bybit": a = new JSONObject(body).getJSONObject("result").getJSONArray("list"); break;
            case "okx": a = new JSONObject(body).getJSONArray("data"); break;
            case "kucoin": a = new JSONObject(body).getJSONObject("data").getJSONArray("ticker"); break;
            case "bitget": a = new JSONObject(body).getJSONArray("data"); break;
            default: a = new JSONArray(body); break;   // gate
        }
        for (int i = 0; i < a.length(); i++) {
            JSONObject o = a.getJSONObject(i);
            String sym;
            double price;
            double pct;
            switch (src) {
                case "bybit":
                    sym = o.getString("symbol");
                    price = o.getDouble("lastPrice");
                    pct = o.optDouble("price24hPcnt", 0) * 100;
                    break;
                case "okx":
                    sym = o.getString("instId");
                    price = o.optDouble("last", 0);
                    double open = o.optDouble("open24h", 0);
                    pct = open > 0 ? (price / open - 1) * 100 : 0;
                    break;
                case "kucoin":
                    sym = o.getString("symbol");
                    price = o.optDouble("last", 0);
                    pct = o.optDouble("changeRate", 0) * 100;
                    break;
                case "bitget":
                    sym = o.has("symbol") ? o.getString("symbol") : o.getString("instId");
                    price = o.optDouble("lastPr", 0);
                    pct = o.optDouble("change24h", 0) * 100;
                    break;
                default:
                    sym = o.getString("currency_pair");
                    price = o.optDouble("last", 0);
                    pct = o.optDouble("change_percentage", 0);
                    break;
            }
            sym = sym0(sym);
            if (price > 0 && !Double.isNaN(price) && wanted.contains(sym)) {
                out.put(sym, new double[]{price, Double.isNaN(pct) ? 0 : pct});
            }
        }
        return out;
    }

    private static Map<String, double[]> bulkTickers(String src, java.util.Set<String> wanted) throws Exception {
        Map<String, double[]> out = parseBulk(src, get(bulkUrl(src), 15000), wanted);
        if (out.isEmpty()) {
            throw new IOException("empty");
        }
        return out;
    }

    private static Map<String, double[]> rawTickers(List<String> syms) throws Exception {
        JSONArray arr = new JSONArray();
        for (String s : syms) {
            arr.put(s);
        }
        String q = URLEncoder.encode(arr.toString(), "UTF-8");
        Exception last = null;
        for (String h : HOSTS) {
            try {
                JSONArray a = new JSONArray(get(h + "/api/v3/ticker/24hr?symbols=" + q, 8000));
                Map<String, double[]> out = new LinkedHashMap<>();
                for (int i = 0; i < a.length(); i++) {
                    JSONObject o = a.getJSONObject(i);
                    out.put(o.getString("symbol"), new double[]{o.getDouble("lastPrice"), o.getDouble("priceChangePercent")});
                }
                return out;
            } catch (Exception e) {
                last = e;
            }
        }
        // один неверный символ ломает весь пакет: спрашиваем по одному
        Map<String, double[]> out = new LinkedHashMap<>();
        for (String s : syms) {
            for (String h : HOSTS) {
                try {
                    JSONObject o = new JSONObject(get(h + "/api/v3/ticker/24hr?symbol=" + s, 8000));
                    out.put(s, new double[]{o.getDouble("lastPrice"), o.getDouble("priceChangePercent")});
                    break;
                } catch (Exception e) {
                    last = e;
                }
            }
        }
        if (out.isEmpty() && last != null) {
            throw last;
        }
        return out;
    }

    static int fng() throws Exception {
        JSONObject d = new JSONObject(get("https://api.alternative.me/fng/?limit=1", 10000));
        int v = Integer.parseInt(d.getJSONArray("data").getJSONObject(0).getString("value"));
        if (v < 0 || v > 100) {
            throw new IOException("bad fng");
        }
        return v;
    }

    private static String group(double v, int decimals) {
        return String.format(Locale.US, "%,." + decimals + "f", v).replace(',', ' ');
    }

    static String fmtPrice(double v, String quote) {
        if (quote.equals("BTC") || quote.equals("ETH")) {
            if (v >= 1) {
                return group(v, 4);
            }
            String s = String.format(Locale.US, "%.8f", v).replaceAll("0+$", "").replaceAll("\\.$", "");
            return s.isEmpty() ? "0" : s;
        }
        if (v >= 1000) {
            return "$" + group(v, 0);
        }
        if (v >= 1) {
            return "$" + group(v, 2);
        }
        if (v >= 0.01) {
            return "$" + String.format(Locale.US, "%.4f", v);
        }
        return "$" + String.format(Locale.US, "%.8f", v).replaceAll("0+$", "");
    }

    static String fmtPct(double p) {
        return (p >= 0 ? "+" : "") + String.format(Locale.US, "%.2f", p) + "%";
    }

    private static int mix(int a, int b, double f) {
        int r = (int) Math.round(((a >> 16) & 255) + (((b >> 16) & 255) - ((a >> 16) & 255)) * f);
        int g = (int) Math.round(((a >> 8) & 255) + (((b >> 8) & 255) - ((a >> 8) & 255)) * f);
        int bl = (int) Math.round((a & 255) + ((b & 255) - (a & 255)) * f);
        return 0xFF000000 | (r << 16) | (g << 8) | bl;
    }

    /** Красный (страх) -> жёлтый -> зелёный (эйфория). */
    static int fngColor(int v) {
        v = Math.max(0, Math.min(100, v));
        return v < 50 ? mix(DOWN, MID, v / 50.0) : mix(MID, UP, (v - 50) / 50.0);
    }
}
