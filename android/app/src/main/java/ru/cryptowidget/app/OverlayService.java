package ru.cryptowidget.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ServiceInfo;
import android.graphics.PixelFormat;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.provider.Settings;
import android.text.Spannable;
import android.text.SpannableStringBuilder;
import android.text.TextPaint;
import android.text.style.ForegroundColorSpan;
import android.text.style.RelativeSizeSpan;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.GestureDetector;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Плавающее окно поверх других приложений: можно двигать пальцем, менять размер за уголок,
 * делать прозрачным и превращать в тонкую полосу (двойное касание). Долгое нажатие открывает приложение.
 */
public class OverlayService extends Service {
    static final String ACTION_APPLY = "ru.cryptowidget.app.OV_APPLY";
    static final String ACTION_STOP = "ru.cryptowidget.app.OV_STOP";
    private static final String CHANNEL = "overlay";
    private static final int MAX_ROWS = 15;
    static volatile boolean running;

    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService net = Executors.newSingleThreadExecutor();
    private WindowManager wm;
    private SharedPreferences prefs;
    private FrameLayout root;
    private WindowManager.LayoutParams lp;
    private TextView head;
    private TextView strip;
    private final List<TextView> rows = new ArrayList<>();
    private boolean stripMode;
    private int accent = 0xFF00F0FF;
    private float fsWin = 14f;
    private float fsStrip = 12f;
    private boolean started;
    private boolean busy;
    private boolean destroyed;
    private boolean online = true;
    private int fng = -1;
    private long fngAt;
    private Map<String, double[]> data = new LinkedHashMap<>();

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    @Override
    public void onCreate() {
        super.onCreate();
        wm = (WindowManager) getSystemService(WINDOW_SERVICE);
        prefs = getSharedPreferences(PriceWidget.PREFS, MODE_PRIVATE);
        running = true;
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        String action = intent == null ? null : intent.getAction();
        goForeground();   // система требует вызвать это сразу после запуска службы
        if (ACTION_STOP.equals(action) || !canDraw()) {
            prefs.edit().putBoolean("ov_on", false).apply();
            stopForeground(true);
            stopSelf();
            return START_NOT_STICKY;
        }
        buildView();
        if (!started) {
            started = true;
            ui.post(tick);
        } else {
            render();
        }
        return START_STICKY;
    }

    private boolean canDraw() {
        return Build.VERSION.SDK_INT < 23 || Settings.canDrawOverlays(this);
    }

    private void goForeground() {
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        Notification.Builder b;
        if (Build.VERSION.SDK_INT >= 26) {
            nm.createNotificationChannel(new NotificationChannel(CHANNEL, Market.tr(this, "Плавающее окно", "Floating window"), NotificationManager.IMPORTANCE_LOW));
            b = new Notification.Builder(this, CHANNEL);
        } else {
            b = new Notification.Builder(this);
        }
        PendingIntent open = PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        Intent stop = new Intent(this, OverlayService.class).setAction(ACTION_STOP);
        PendingIntent stopPi = PendingIntent.getService(this, 2, stop, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        b.setSmallIcon(android.R.drawable.ic_dialog_info)
                .setContentTitle("Crypto Widget")
                .setContentText(Market.tr(this, "Плавающее окно включено. Нажмите, чтобы открыть настройки.", "The floating window is on. Tap to open settings."))
                .setContentIntent(open)
                .setOngoing(true);
        if (Build.VERSION.SDK_INT >= 23) {
            b.addAction(new Notification.Action.Builder(null, Market.tr(this, "Выключить", "Turn off"), stopPi).build());
        }
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(1, b.build(), ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
        } else {
            startForeground(1, b.build());
        }
    }

    // ---------- обновление данных ----------
    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            if (destroyed) {
                return;
            }
            fetch();
            int minSec = "binance".equals(prefs.getString("src", "binance")) ? 2 : 5;   // пакетные ответы других бирж тяжёлые
            ui.postDelayed(this, Math.max(minSec, prefs.getInt("ov_every", 3)) * 1000L);
        }
    };

    private void fetch() {
        if (busy) {
            return;
        }
        busy = true;
        final List<String> keys = PriceWidget.coins(this, MAX_ROWS);
        final boolean needFng = fng < 0 || System.currentTimeMillis() - fngAt > 10 * 60 * 1000L;
        net.execute(new Runnable() {
            @Override
            public void run() {
                Map<String, double[]> d = null;
                int f = -1;
                try {
                    d = Market.tickers(keys, prefs.getString("src", "binance"));
                } catch (Exception ignored) {
                    // нет связи: оставим прежние цифры
                }
                if (needFng) {
                    try {
                        f = Market.fng();
                    } catch (Exception ignored) {
                        // оставим прежний индекс
                    }
                }
                final Map<String, double[]> fd = d;
                final int ff = f;
                ui.post(new Runnable() {
                    @Override
                    public void run() {
                        busy = false;
                        if (destroyed) {
                            return;
                        }
                        online = fd != null;
                        if (fd != null) {
                            data = fd;
                        }
                        if (ff >= 0) {
                            fng = ff;
                            fngAt = System.currentTimeMillis();
                        }
                        render();
                    }
                });
            }
        });
    }

    // ---------- окно ----------
    private int dp(float v) {
        return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()));
    }

    private int screenW() {
        return getResources().getDisplayMetrics().widthPixels;
    }

    private int screenH() {
        return getResources().getDisplayMetrics().heightPixels;
    }

    private void removeView() {
        if (root != null) {
            try {
                wm.removeView(root);
            } catch (Exception ignored) {
                // уже убрано
            }
            root = null;
        }
    }

    private void buildView() {
        removeView();
        rows.clear();
        stripMode = "strip".equals(prefs.getString("ov_mode", "window"));
        int alpha = Math.max(0, Math.min(100, prefs.getInt("ov_alpha", 70)));
        int old = prefs.getInt("ov_fs", 14);
        fsWin = clampFs(prefs.getInt("ov_fs_win", old));
        fsStrip = clampFs(prefs.getInt("ov_fs_strip", 10));
        float fs = stripMode ? fsStrip : fsWin;

        root = new FrameLayout(this);
        GradientDrawable bg = new GradientDrawable();
        int[] th = Market.theme(prefs.getString("theme", "neon"));
        accent = 0xFF000000 | th[1];
        bg.setColor((alpha * 255 / 100) << 24 | th[0]);
        bg.setCornerRadius(dp(10));
        bg.setStroke(dp(1), 0x66000000 | th[1]);
        root.setBackground(bg);

        int type = Build.VERSION.SDK_INT >= 26 ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY : WindowManager.LayoutParams.TYPE_PHONE;
        int w;
        int h;
        int x;
        int y;
        if (stripMode) {
            w = prefs.getInt("ov_sw", screenW() * 8 / 10);
            h = ViewGroup.LayoutParams.WRAP_CONTENT;
            x = prefs.getInt("ov_sx", screenW() / 10);
            y = prefs.getInt("ov_sy", dp(60));
            if (w > screenW() * 9 / 10) {   // на всю ширину полоску не двигать и не тянуть: сужаем и ставим по центру
                w = screenW() * 8 / 10;
                x = (screenW() - w) / 2;
            }
        } else {
            w = prefs.getInt("ov_w", dp(250));
            h = prefs.getInt("ov_h", dp(190));
            x = prefs.getInt("ov_x", dp(16));
            y = prefs.getInt("ov_y", dp(120));
        }
        lp = new WindowManager.LayoutParams(w, h, type,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
                PixelFormat.TRANSLUCENT);
        lp.gravity = Gravity.TOP | Gravity.START;
        lp.x = x;
        lp.y = y;

        if (stripMode) {
            strip = new TextView(this);
            strip.setTypeface(Typeface.MONOSPACE);
            strip.setTextSize(TypedValue.COMPLEX_UNIT_SP, fs);
            strip.setTextColor(0xFFFFFFFF);
            strip.setSingleLine(false);
            strip.setHorizontallyScrolling(true);   // строки переносим сами, чтобы курсы не рвались посередине
            strip.setEllipsize(null);
            strip.setPadding(dp(8), dp(4), dp(40), dp(16));
            root.addView(strip, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            head = null;
        } else {
            LinearLayout col = new LinearLayout(this);
            col.setOrientation(LinearLayout.VERTICAL);
            col.setPadding(dp(8), dp(4), dp(8), dp(4));

            LinearLayout top = new LinearLayout(this);
            top.setOrientation(LinearLayout.HORIZONTAL);
            top.setGravity(Gravity.CENTER_VERTICAL);
            head = new TextView(this);
            head.setTextSize(TypedValue.COMPLEX_UNIT_SP, fs + 2);
            head.setTextColor(0xFFFFFFFF);
            head.setTypeface(Typeface.DEFAULT_BOLD);
            top.addView(head, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
            top.addView(button("▭", new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    setMode("strip");
                }
            }));
            top.addView(button("✕", new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    prefs.edit().putBoolean("ov_on", false).apply();
                    stopForeground(true);
                    stopSelf();
                }
            }));
            col.addView(top);
            for (int i = 0; i < MAX_ROWS; i++) {
                TextView t = new TextView(this);
                t.setTypeface(Typeface.MONOSPACE);
                t.setTextSize(TypedValue.COMPLEX_UNIT_SP, fs);
                t.setTextColor(0xFFFFFFFF);
                t.setSingleLine(true);
                t.setEllipsize(null);
                t.setVisibility(View.GONE);
                rows.add(t);
                col.addView(t);
            }
            root.addView(col, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
            strip = null;
        }

        if (stripMode) {
            root.addView(bottomBar(), new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(18), Gravity.BOTTOM));
        } else {
            growToFit();
        }
        root.addView(handle(), new FrameLayout.LayoutParams(dp(40), stripMode ? ViewGroup.LayoutParams.MATCH_PARENT : dp(40), stripMode ? (Gravity.END | Gravity.CENTER_VERTICAL) : (Gravity.END | Gravity.BOTTOM)));
        installGestures();
        try {
            wm.addView(root, lp);
        } catch (Exception e) {
            // нет разрешения «поверх других приложений»
            prefs.edit().putBoolean("ov_on", false).apply();
            stopSelf();
            return;
        }
        render();
    }

    private TextView button(String label, View.OnClickListener l) {
        TextView b = new TextView(this);
        b.setText(label);
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
        b.setTextColor(0xFFAAB6D3);
        b.setGravity(Gravity.CENTER);
        b.setPadding(dp(10), dp(2), dp(10), dp(2));
        b.setOnClickListener(l);
        return b;
    }

    private void setMode(String mode) {
        prefs.edit().putString("ov_mode", mode).apply();
        buildView();
    }

    private void savePos() {
        SharedPreferences.Editor e = prefs.edit();
        if (stripMode) {
            e.putInt("ov_sx", lp.x).putInt("ov_sy", lp.y).putInt("ov_sw", lp.width);
        } else {
            e.putInt("ov_x", lp.x).putInt("ov_y", lp.y).putInt("ov_w", lp.width).putInt("ov_h", lp.height);
        }
        e.apply();
    }

    private void update() {
        try {
            wm.updateViewLayout(root, lp);
        } catch (Exception ignored) {
            // окно уже убрано
        }
    }

    private static float clampFs(float v) {
        return Math.max(8f, Math.min(40f, v));
    }

    /** Если текст при выбранном размере шире окна, расширяем окно, чтобы курсы не обрезались. */
    private void growToFit() {
        if (rows.isEmpty()) {
            return;
        }
        TextView t = rows.get(0);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, fsWin);
        String sample = String.format(Locale.US, "%-8s%11s %s", "XRP/BTC", "0.00001646", "+10.00%");
        int need = Math.round(t.getPaint().measureText(sample)) + dp(20);
        if (lp.width < need) {
            lp.width = Math.min(screenW(), need);
        }
    }

    /** Нижняя планка полоски: тяните вниз, чтобы увеличить курсы и высоту полоски, вверх, чтобы уменьшить. */
    private View bottomBar() {
        TextView bar = new TextView(this);
        bar.setText("▬▬▬");
        bar.setTextColor(accent);
        bar.setTextSize(TypedValue.COMPLEX_UNIT_SP, 9);
        bar.setGravity(Gravity.CENTER);
        bar.setOnTouchListener(new View.OnTouchListener() {
            private float y0;
            private float fs0;
            private float h0;

            @Override
            public boolean onTouch(View v, MotionEvent e) {
                switch (e.getActionMasked()) {
                    case MotionEvent.ACTION_DOWN:
                        y0 = e.getRawY();
                        fs0 = fsStrip;
                        h0 = Math.max(dp(20), root.getHeight());
                        return true;
                    case MotionEvent.ACTION_MOVE:
                        fsStrip = clampFs(fs0 * (h0 + (e.getRawY() - y0)) / h0);
                        render();
                        update();
                        return true;
                    case MotionEvent.ACTION_UP:
                    case MotionEvent.ACTION_CANCEL:
                        prefs.edit().putInt("ov_fs_strip", Math.round(fsStrip)).apply();
                        return true;
                    default:
                        return true;
                }
            }
        });
        return bar;
    }

    private View handle() {
        TextView hd = new TextView(this);
        hd.setText(stripMode ? "⋮" : "◢");
        hd.setTextColor(accent);
        hd.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        hd.setGravity(Gravity.CENTER);
        hd.setOnTouchListener(new View.OnTouchListener() {
            private float x0;
            private float y0;
            private int w0;
            private int h0;
            private float fs0;

            @Override
            public boolean onTouch(View v, MotionEvent e) {
                switch (e.getActionMasked()) {
                    case MotionEvent.ACTION_DOWN:
                        x0 = e.getRawX();
                        y0 = e.getRawY();
                        w0 = lp.width;
                        h0 = lp.height;
                        fs0 = fsWin;
                        return true;
                    case MotionEvent.ACTION_MOVE:
                        lp.width = Math.max(dp(90), Math.min(screenW() - lp.x, w0 + Math.round(e.getRawX() - x0)));
                        if (!stripMode) {
                            lp.height = Math.max(dp(80), Math.min(screenH(), h0 + Math.round(e.getRawY() - y0)));
                            fsWin = clampFs(fs0 * lp.width / (float) Math.max(1, w0));   // текст растёт и уменьшается вместе с шириной окна
                        }
                        update();
                        render();
                        return true;
                    case MotionEvent.ACTION_UP:
                    case MotionEvent.ACTION_CANCEL:
                        savePos();
                        if (!stripMode) {
                            prefs.edit().putInt("ov_fs_win", Math.round(fsWin)).apply();
                        }
                        return true;
                    default:
                        return true;
                }
            }
        });
        return hd;
    }

    private void installGestures() {
        final GestureDetector gd = new GestureDetector(this, new GestureDetector.SimpleOnGestureListener() {
            @Override
            public boolean onDown(MotionEvent e) {
                return true;
            }

            @Override
            public boolean onDoubleTap(MotionEvent e) {
                setMode(stripMode ? "window" : "strip");
                return true;
            }

            @Override
            public void onLongPress(MotionEvent e) {
                Intent i = new Intent(OverlayService.this, MainActivity.class);
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
            }
        });
        root.setOnTouchListener(new View.OnTouchListener() {
            private float downX;
            private float downY;
            private int x0;
            private int y0;
            private boolean moving;

            @Override
            public boolean onTouch(View v, MotionEvent e) {
                boolean r = gd.onTouchEvent(e);
                // Двигаем по экранным (raw) координатам: они не зависят от положения самого окна, поэтому нет дёрганья
                switch (e.getActionMasked()) {
                    case MotionEvent.ACTION_DOWN:
                        downX = e.getRawX();
                        downY = e.getRawY();
                        x0 = lp.x;
                        y0 = lp.y;
                        moving = false;
                        break;
                    case MotionEvent.ACTION_MOVE:
                        float dx = e.getRawX() - downX;
                        float dy = e.getRawY() - downY;
                        if (!moving && Math.hypot(dx, dy) > dp(8)) {
                            moving = true;
                        }
                        if (moving) {
                            lp.x = Math.max(-lp.width + dp(40), Math.min(screenW() - dp(40), x0 + Math.round(dx)));
                            lp.y = Math.max(0, Math.min(screenH() - dp(30), y0 + Math.round(dy)));
                            update();
                        }
                        break;
                    case MotionEvent.ACTION_UP:
                    case MotionEvent.ACTION_CANCEL:
                        savePos();
                        break;
                    default:
                        break;
                }
                return true;
            }
        });
    }

    // ---------- рисование ----------
    private CharSequence fngSpan(float scale) {
        SpannableStringBuilder sb = new SpannableStringBuilder(String.valueOf(fng));
        sb.setSpan(new ForegroundColorSpan(Market.fngColor(fng)), 0, sb.length(), Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
        sb.setSpan(new RelativeSizeSpan(scale), 0, sb.length(), Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
        return sb;
    }

    private CharSequence item(String key, double[] t, boolean padded) {
        String quote = Market.quoteOf(key);
        String name = key.toUpperCase(Locale.US).replace("/USDT", "");
        SpannableStringBuilder sb = new SpannableStringBuilder();
        sb.append(padded ? String.format(Locale.US, "%-8s", name) : name + " ");
        if (t == null) {
            sb.append("—");
            return sb;
        }
        String price = Market.fmtPrice(t[0], quote);
        sb.append(padded ? String.format(Locale.US, "%11s ", price) : price + " ");
        int start = sb.length();
        sb.append(Market.fmtPct(t[1]));
        sb.setSpan(new ForegroundColorSpan(t[1] >= 0 ? Market.UP : Market.DOWN), start, sb.length(), Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
        return sb;
    }

    /** Короткая запись для полоски: тикер, цена, процент с одним знаком. */
    private CharSequence itemCompact(String key, double[] t) {
        String name = key.toUpperCase(Locale.US).replace("/USDT", "");
        SpannableStringBuilder sb = new SpannableStringBuilder(name + " ");
        if (t == null) {
            sb.append("—");
            return sb;
        }
        sb.append(Market.fmtPrice(t[0], Market.quoteOf(key))).append(" ");
        int start = sb.length();
        sb.append((t[1] >= 0 ? "+" : "") + String.format(Locale.US, "%.1f", t[1]) + "%");
        sb.setSpan(new ForegroundColorSpan(t[1] >= 0 ? Market.UP : Market.DOWN), start, sb.length(), Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
        return sb;
    }

    private float measure(TextPaint p, CharSequence c, float scale) {
        return p.measureText(c.toString()) * scale;
    }

    private void render() {
        if (root == null || lp == null) {
            return;
        }
        List<String> keys = PriceWidget.coins(this, MAX_ROWS);
        if (stripMode && strip != null) {
            strip.setTextSize(TypedValue.COMPLEX_UNIT_SP, fsStrip);
            TextPaint p = strip.getPaint();
            float avail = lp.width - dp(8) - dp(40);
            List<CharSequence> parts = new ArrayList<>();
            List<Float> scales = new ArrayList<>();
            if (fng >= 0) {
                parts.add(fngSpan(1.3f));
                scales.add(1.3f);
            }
            for (String k : keys) {
                parts.add(itemCompact(k, data.get(Market.pairSymbol(k))));
                scales.add(1f);
            }
            int maxLines = Math.max(1, Math.min(4, prefs.getInt("ov_lines", 2)));
            float gap = measure(p, "  ", 1f);
            SpannableStringBuilder sb = new SpannableStringBuilder();
            float used = 0;
            int line = 1;
            for (int i = 0; i < parts.size(); i++) {
                float w = measure(p, parts.get(i), scales.get(i));
                float need = used == 0 ? w : used + gap + w;
                if (used > 0 && need > avail) {
                    if (line >= maxLines) {
                        break;   // не влезло в заданное число строк: увеличьте число строк, ширину или уменьшите шрифт
                    }
                    sb.append("\n");
                    line++;
                    used = 0;
                    need = w;
                }
                if (used > 0) {
                    sb.append("  ");
                }
                sb.append(parts.get(i));
                used = need;
            }
            strip.setText(sb);
        } else if (head != null) {
            SpannableStringBuilder h = new SpannableStringBuilder("₿ ");
            if (fng >= 0) {
                h.append(fngSpan(1.2f));
            }
            if (!online) {
                int s = h.length();
                h.append("  " + Market.tr(this, "нет связи", "offline"));
                h.setSpan(new ForegroundColorSpan(0xFFFFAA33), s, h.length(), Spannable.SPAN_EXCLUSIVE_EXCLUSIVE);
            }
            head.setText(h);
            head.setTextSize(TypedValue.COMPLEX_UNIT_SP, fsWin + 2);
            for (TextView t : rows) {
                t.setTextSize(TypedValue.COMPLEX_UNIT_SP, fsWin);
            }
            TextPaint p = rows.get(0).getPaint();
            int rowH = Math.round(p.getFontSpacing()) + dp(1);
            int headH = Math.round(head.getPaint().getFontSpacing()) + dp(12);
            int fit = Math.max(1, (lp.height - headH - dp(8)) / Math.max(1, rowH));
            for (int i = 0; i < rows.size(); i++) {
                TextView t = rows.get(i);
                if (i < keys.size() && i < fit) {
                    t.setVisibility(View.VISIBLE);
                    t.setText(item(keys.get(i), data.get(Market.pairSymbol(keys.get(i))), true));
                } else {
                    t.setVisibility(View.GONE);
                }
            }
        }
    }

    @Override
    public void onDestroy() {
        destroyed = true;
        running = false;
        ui.removeCallbacksAndMessages(null);
        net.shutdownNow();
        removeView();
        super.onDestroy();
    }
}
