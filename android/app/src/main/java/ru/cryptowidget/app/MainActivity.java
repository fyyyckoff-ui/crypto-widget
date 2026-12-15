package ru.cryptowidget.app;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/** Приложение: показывает веб-интерфейс из assets (работает и без сайта). Связь с виджетом — через мост AndroidBridge. */
public class MainActivity extends Activity {
    private WebView web;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().setStatusBarColor(0xFF0B0F1A);
        getWindow().setNavigationBarColor(0xFF0B0F1A);
        web = new WebView(this);
        web.setBackgroundColor(0xFF0B0F1A);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowUniversalAccessFromFileURLs(true);   // грузим только собственные файлы из assets
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);

        web.addJavascriptInterface(new Bridge(), "AndroidBridge");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, android.webkit.WebResourceRequest request) {
                Uri u = request.getUrl();
                if ("file".equals(u.getScheme())) {
                    return false;
                }
                openExternal(u.toString());
                return true;
            }
        });
        if (savedInstanceState != null) {
            web.restoreState(savedInstanceState);
        } else {
            web.loadUrl("file:///android_asset/index.html");
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }

    private boolean canDraw() {
        return Build.VERSION.SDK_INT < 23 || Settings.canDrawOverlays(this);
    }

    private void openExternal(String url) {
        if (!(url.startsWith("https://") || url.startsWith("http://") || url.startsWith("tg://"))) {
            return;
        }
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
        } catch (Exception ignored) {
            // нет приложения для этой ссылки
        }
    }

    /** Методы, доступные из JavaScript. */
    private class Bridge {
        @JavascriptInterface
        public String siteUrl() {
            return BuildConfig.SITE_URL;
        }

        @JavascriptInterface
        public void saveTheme(String name) {
            getSharedPreferences(PriceWidget.PREFS, Context.MODE_PRIVATE).edit().putString("theme", name == null ? "neon" : name).apply();
            if (OverlayService.running) {
                startService(new Intent(MainActivity.this, OverlayService.class).setAction(OverlayService.ACTION_APPLY));
            }
        }

        @JavascriptInterface
        public void saveLang(String lang) {
            getSharedPreferences(PriceWidget.PREFS, Context.MODE_PRIVATE).edit().putString("lang", "ru".equals(lang) ? "ru" : "en").apply();
        }

        @JavascriptInterface
        public void saveSource(String src) {
            getSharedPreferences(PriceWidget.PREFS, Context.MODE_PRIVATE).edit().putString("src", src == null ? "binance" : src).apply();
        }

        @JavascriptInterface
        public void saveCoins(String csv) {
            getSharedPreferences(PriceWidget.PREFS, Context.MODE_PRIVATE).edit().putString("coins", csv).apply();
            PriceWidget.refreshInBackground(getApplicationContext());
        }

        /** Состояние плавающего окна в виде JSON для настроек в веб-части. */
        @JavascriptInterface
        public String overlayState() {
            SharedPreferences p = getSharedPreferences(PriceWidget.PREFS, Context.MODE_PRIVATE);
            return "{\"can\":" + canDraw() + ",\"on\":" + (p.getBoolean("ov_on", false) && OverlayService.running)
                    + ",\"alpha\":" + p.getInt("ov_alpha", 70) + ",\"fsWin\":" + p.getInt("ov_fs_win", p.getInt("ov_fs", 14))
                    + ",\"fsStrip\":" + p.getInt("ov_fs_strip", 10)
                    + ",\"every\":" + p.getInt("ov_every", 3) + ",\"lines\":" + p.getInt("ov_lines", 2) + ",\"mode\":\"" + p.getString("ov_mode", "window") + "\"}";
        }

        /** Открывает системный экран «Поверх других приложений». */
        @JavascriptInterface
        public void overlayPermission() {
            try {
                Intent i = new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:" + getPackageName()));
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
            } catch (Exception ignored) {
                // экран настроек недоступен
            }
        }

        /** Включает или выключает плавающее окно. Возвращает "ok" или "perm", если не дано разрешение. */
        @JavascriptInterface
        public String overlayToggle(boolean on) {
            SharedPreferences p = getSharedPreferences(PriceWidget.PREFS, Context.MODE_PRIVATE);
            if (on && !canDraw()) {
                return "perm";
            }
            p.edit().putBoolean("ov_on", on).apply();
            Intent i = new Intent(MainActivity.this, OverlayService.class);
            if (on) {
                if (Build.VERSION.SDK_INT >= 33) {
                    runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 7);
                        }
                    });
                }
                if (Build.VERSION.SDK_INT >= 26) {
                    startForegroundService(i);
                } else {
                    startService(i);
                }
            } else {
                stopService(i);
            }
            return "ok";
        }

        /** Сохраняет вид плавающего окна: alpha 0-100, fsWin и fsStrip 8-40, every секунд, mode window|strip. */
        @JavascriptInterface
        public void overlaySet(int alpha, int fsWin, int fsStrip, int every, String mode) {
            SharedPreferences p = getSharedPreferences(PriceWidget.PREFS, Context.MODE_PRIVATE);
            p.edit().putInt("ov_alpha", Math.max(0, Math.min(100, alpha)))
                    .putInt("ov_fs_win", Math.max(8, Math.min(40, fsWin)))
                    .putInt("ov_fs_strip", Math.max(8, Math.min(40, fsStrip)))
                    .putInt("ov_every", Math.max(2, Math.min(60, every)))
                    .putString("ov_mode", "strip".equals(mode) ? "strip" : "window").apply();
            if (OverlayService.running) {
                startService(new Intent(MainActivity.this, OverlayService.class).setAction(OverlayService.ACTION_APPLY));
            }
        }

        @JavascriptInterface
        public void overlayLines(int lines) {
            getSharedPreferences(PriceWidget.PREFS, Context.MODE_PRIVATE).edit().putInt("ov_lines", Math.max(1, Math.min(4, lines))).apply();
            if (OverlayService.running) {
                startService(new Intent(MainActivity.this, OverlayService.class).setAction(OverlayService.ACTION_APPLY));
            }
        }

        @JavascriptInterface
        public void openUrl(String url) {
            openExternal(url);
        }

        @JavascriptInterface
        public void copy(String text) {
            ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
            if (cm != null) {
                cm.setPrimaryClip(ClipData.newPlainText("address", text));
            }
        }
    }
}
