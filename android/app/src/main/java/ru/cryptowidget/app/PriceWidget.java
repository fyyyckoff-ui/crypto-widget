package ru.cryptowidget.app;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.text.Spannable;
import android.text.SpannableStringBuilder;
import android.text.style.ForegroundColorSpan;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONArray;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Виджет на рабочем столе: курсы монет и индекс страха и жадности. Нажатие на заголовок обновляет, на остальное открывает приложение. */
public class PriceWidget extends AppWidgetProvider {
    static final String ACTION_REFRESH = "ru.cryptowidget.app.REFRESH";
    static final String PREFS = "cw";
    private static final int[] ROWS = {R.id.r0, R.id.r1, R.id.r2, R.id.r3, R.id.r4, R.id.r5};

    @Override
    public void onUpdate(Context context, AppWidgetManager manager, int[] ids) {
        refreshAsync(context, goAsync());
    }

    @Override
    public void onReceive(Context context, Intent intent) {
        if (ACTION_REFRESH.equals(intent.getAction())) {
            refreshAsync(context, goAsync());
        } else {
            super.onReceive(context, intent);
        }
    }

    private static void refreshAsync(final Context ctx, final PendingResult pending) {
        final Context app = ctx.getApplicationContext();
        new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    refreshNow(app);
                } finally {
                    if (pending != null) {
                        pending.finish();
                    }
                }
            }
        }).start();
    }

    /** Вызывается из приложения, когда пользователь поменял список монет. */
    static void refreshInBackground(Context ctx) {
        refreshAsync(ctx, null);
    }

    static List<String> coins(Context ctx) {
        return coins(ctx, ROWS.length);
    }

    static List<String> coins(Context ctx, int max) {
        String csv = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString("coins", "BTC,ETH,XRP,SOL");
        List<String> out = new ArrayList<>();
        for (String s : csv.split(",")) {
            s = s.trim();
            if (!s.isEmpty() && out.size() < max) {
                out.add(s);
            }
        }
        return out.isEmpty() ? new ArrayList<>(Arrays.asList("BTC", "ETH", "XRP", "SOL")) : out;
    }

    static void refreshNow(Context ctx) {
        SharedPreferences prefs = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        List<String> keys = coins(ctx);
        Map<String, double[]> data = null;
        int fng = prefs.getInt("fng", -1);
        boolean ok = false;
        try {
            data = Market.tickers(keys, prefs.getString("src", "binance"));
            ok = true;
            JSONObject cache = new JSONObject();
            for (Map.Entry<String, double[]> e : data.entrySet()) {
                cache.put(e.getKey(), new JSONArray().put(e.getValue()[0]).put(e.getValue()[1]));
            }
            prefs.edit().putString("last", cache.toString()).apply();
        } catch (Exception e) {
            data = loadCache(prefs);
        }
        try {
            fng = Market.fng();
            prefs.edit().putInt("fng", fng).apply();
        } catch (Exception ignored) {
            // оставляем прежнее значение
        }
        render(ctx, keys, data, fng, ok);
    }

    private static Map<String, double[]> loadCache(SharedPreferences prefs) {
        Map<String, double[]> out = new java.util.LinkedHashMap<>();
        try {
            JSONObject o = new JSONObject(prefs.getString("last", "{}"));
            java.util.Iterator<String> it = o.keys();
            while (it.hasNext()) {
                String k = it.next();
                JSONArray a = o.getJSONArray(k);
                out.put(k, new double[]{a.getDouble(0), a.getDouble(1)});
            }
        } catch (Exception ignored) {
            // пустой кэш
        }
        return out;
    }

    private static CharSequence line(String key, double[] t) {
        String quote = Market.quoteOf(key);
        String name = key.toUpperCase(Locale.US).replace("/USDT", "");
        SpannableStringBuilder sb = new SpannableStringBuilder();
        sb.append(String.format(Locale.US, "%-8s", name));
        if (t == null) {
            sb.append("—");
            return sb;
        }
        sb.append(String.format(Locale.US, "%11s ", Market.fmtPrice(t[0], quote)));
        int start = sb.length();
        sb.append(Market.fmtPct(t[1]));
        sb.setSpan(new ForegroundColorSpan(t[1] >= 0 ? Market.UP : Market.DOWN), start, sb.length(), Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
        return sb;
    }

    private static void render(Context ctx, List<String> keys, Map<String, double[]> data, int fng, boolean fresh) {
        RemoteViews v = new RemoteViews(ctx.getPackageName(), R.layout.widget);

        SpannableStringBuilder head = new SpannableStringBuilder("₿ CRYPTO");
        if (fng >= 0) {
            head.append("   ");
            int start = head.length();
            head.append(String.valueOf(fng));
            head.setSpan(new ForegroundColorSpan(Market.fngColor(fng)), start, head.length(), Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
        }
        v.setTextViewText(R.id.head, head);

        for (int i = 0; i < ROWS.length; i++) {
            if (i < keys.size()) {
                String key = keys.get(i);
                v.setViewVisibility(ROWS[i], View.VISIBLE);
                v.setTextViewText(ROWS[i], line(key, data == null ? null : data.get(Market.pairSymbol(key))));
            } else {
                v.setViewVisibility(ROWS[i], View.GONE);
            }
        }
        String time = new SimpleDateFormat("HH:mm", Locale.getDefault()).format(new Date());
        v.setTextViewText(R.id.foot, (fresh ? Market.tr(ctx, "обновлено ", "updated ") : Market.tr(ctx, "нет связи, данные на ", "offline, data from ")) + time + Market.tr(ctx, " · нажмите на заголовок", " · tap the title"));
        v.setTextColor(R.id.foot, fresh ? Market.DIM : Color.parseColor("#FFAA33"));

        Intent open = new Intent(ctx, MainActivity.class);
        v.setOnClickPendingIntent(R.id.root, PendingIntent.getActivity(ctx, 0, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));
        Intent refresh = new Intent(ctx, PriceWidget.class).setAction(ACTION_REFRESH);
        v.setOnClickPendingIntent(R.id.head, PendingIntent.getBroadcast(ctx, 1, refresh, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));

        AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
        int[] ids = mgr.getAppWidgetIds(new ComponentName(ctx, PriceWidget.class));
        for (int id : ids) {
            mgr.updateAppWidget(id, v);
        }
    }
}
