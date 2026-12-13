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
    static Map<String, double[]> tickers(List<String> keys) throws Exception {
        java.util.LinkedHashSet<String> all = new java.util.LinkedHashSet<>();
        for (String k : keys) {
            all.add(pairSymbol(k));
            String quote = quoteOf(k);
            if (!"USDT".equals(quote)) {
                all.add(baseOf(k) + "USDT");
                all.add(quote + "USDT");
            }
        }
        Map<String, double[]> out = rawTickers(new ArrayList<>(all));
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
