package io.github.msari142.umutdefteri;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.content.res.Configuration;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Message;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import androidx.swiperefreshlayout.widget.SwipeRefreshLayout;

/** Umut Defteri sitesini tam ekran gösterir. Yazılar siteden geldiği için uygulama hep günceldir. */
public class MainActivity extends Activity {
    private static final String HOST = "msari142.github.io";
    private static final String YOL = "/umut-defteri/";
    private static final String ANA = "https://" + HOST + YOL + "index.html";

    private FrameLayout kok;
    private SwipeRefreshLayout yenile;
    private WebView web;
    private String sonAdres = ANA;

    @Override
    protected void onCreate(Bundle durum) {
        super.onCreate(durum);
        web = new WebView(this);
        yenile = new SwipeRefreshLayout(this);
        yenile.setColorSchemeColors(Color.parseColor("#d9733b"));
        yenile.addView(web, new ViewGroup.LayoutParams(-1, -1));
        yenile.setOnRefreshListener(this::tekrarYukle);
        kok = new FrameLayout(this);
        kok.addView(yenile, new FrameLayout.LayoutParams(-1, -1));
        setContentView(kok);

        // İçerik durum çubuğunun ve alt çubuğun altında kalmasın.
        kok.setOnApplyWindowInsetsListener((v, i) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets b = i.getInsets(
                        WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                v.setPadding(b.left, b.top, b.right, b.bottom);
                return WindowInsets.CONSUMED;
            }
            v.setPadding(i.getSystemWindowInsetLeft(), i.getSystemWindowInsetTop(),
                    i.getSystemWindowInsetRight(), i.getSystemWindowInsetBottom());
            return i.consumeSystemWindowInsets();
        });
        if (Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(false);

        boolean gece = (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK)
                == Configuration.UI_MODE_NIGHT_YES;
        renkUygula(gece);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportMultipleWindows(true);
        s.setJavaScriptCanOpenWindowsAutomatically(false);
        web.addJavascriptInterface(new Kopru(), "UmutApp");
        web.setWebViewClient(new Istemci());
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onCreateWindow(WebView v, boolean diyalog, boolean hareket, Message sonuc) {
                // Yeni sekme isteyen bağlantılar (kaynaklar, WhatsApp, X) kendi uygulamasında açılır.
                if (!hareket) return false;
                WebView gecici = new WebView(MainActivity.this);
                gecici.setWebViewClient(new WebViewClient() {
                    @Override
                    public boolean shouldOverrideUrlLoading(WebView w, WebResourceRequest r) {
                        Uri u = r.getUrl();
                        if (bizim(u)) web.loadUrl(u.toString()); else disariAc(u);
                        w.post(w::destroy);
                        return true;
                    }
                });
                ((WebView.WebViewTransport) sonuc.obj).setWebView(gecici);
                sonuc.sendToTarget();
                return true;
            }
        });

        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(0, this::geri);
        }
        if (durum == null || web.restoreState(durum) == null) yukle(ANA);
    }

    private static boolean bizim(Uri u) {
        return "https".equals(u.getScheme()) && HOST.equals(u.getHost())
                && u.getPath() != null && u.getPath().startsWith(YOL);
    }

    private void disariAc(Uri u) {
        String sema = u.getScheme();
        if (!"https".equals(sema) && !"http".equals(sema)) return;
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u).addCategory(Intent.CATEGORY_BROWSABLE));
        } catch (ActivityNotFoundException ignored) { }
    }

    private boolean internetVar() {
        ConnectivityManager cm = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
        Network n = cm.getActiveNetwork();
        NetworkCapabilities c = n == null ? null : cm.getNetworkCapabilities(n);
        return c != null && c.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET);
    }

    /** İnternet yoksa daha önce okunan sayfalar önbellekten açılır. */
    private void onbellekAyarla() {
        web.getSettings().setCacheMode(internetVar() ? WebSettings.LOAD_DEFAULT : WebSettings.LOAD_CACHE_ELSE_NETWORK);
    }

    private void yukle(String adres) {
        onbellekAyarla();
        web.loadUrl(adres);
    }

    private void tekrarYukle() {
        yukle(sonAdres);
    }

    private void renkUygula(boolean gece) {
        int zemin = Color.parseColor(gece ? "#1c1713" : "#fbf4ea");
        kok.setBackgroundColor(zemin);
        web.setBackgroundColor(zemin);
        yenile.setProgressBackgroundColorSchemeColor(Color.parseColor(gece ? "#2a221b" : "#fffaf3"));
        View d = getWindow().getDecorView();
        int acik = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
        if (Build.VERSION.SDK_INT >= 26) acik |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        int f = d.getSystemUiVisibility();
        d.setSystemUiVisibility(gece ? f & ~acik : f | acik);
    }

    private void geri() {
        if (web.canGoBack()) { onbellekAyarla(); web.goBack(); } else finish();
    }

    @Override
    public void onBackPressed() { geri(); }

    @Override
    protected void onSaveInstanceState(Bundle b) { super.onSaveInstanceState(b); web.saveState(b); }

    @Override
    protected void onPause() { super.onPause(); web.onPause(); }

    @Override
    protected void onResume() { super.onResume(); web.onResume(); }

    @Override
    protected void onDestroy() { kok.removeAllViews(); web.destroy(); super.onDestroy(); }

    private class Istemci extends WebViewClient {
        @Override
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            if (bizim(r.getUrl())) { onbellekAyarla(); return false; }
            disariAc(r.getUrl());
            return true;
        }

        @Override
        public void onPageStarted(WebView v, String adres, Bitmap b) {
            if (bizim(Uri.parse(adres))) sonAdres = adres;
        }

        @Override
        public void onPageFinished(WebView v, String adres) {
            yenile.setRefreshing(false);
            // Sitedeki gece/gündüz düğmesi durum çubuğunun rengini de değiştirsin.
            v.evaluateJavascript("(function(){if(!window.UmutApp)return;var h=document.documentElement,"
                    + "m=matchMedia('(prefers-color-scheme: dark)');"
                    + "function f(){var t=h.dataset.theme;UmutApp.tema(t?t==='dark':m.matches)}"
                    + "f();if(!window._ud){window._ud=1;new MutationObserver(f).observe(h,{attributes:true,attributeFilter:['data-theme']})}})()", null);
        }

        @Override
        public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
            if (!r.isForMainFrame()) return;
            String html = "<!DOCTYPE html><html lang='tr'><meta name='viewport' content='width=device-width'>"
                    + "<style>:root{color-scheme:light dark}body{margin:0;min-height:100vh;display:grid;place-content:center;"
                    + "text-align:center;font:17px/1.6 sans-serif;background:#fbf4ea;color:#2e2219;padding:24px;box-sizing:border-box}"
                    + "@media(prefers-color-scheme:dark){body{background:#1c1713;color:#f6ebdd}}b{font-size:22px}"
                    + "a{display:inline-block;margin-top:18px;padding:12px 26px;border-radius:99px;background:#d9733b;color:#fff;text-decoration:none}</style>"
                    + "<div><div style='font-size:52px'>🌥️</div><b>Bağlantı kurulamadı</b><br>"
                    + "İnternetinizi kontrol edip yeniden deneyin.<br><a href='" + sonAdres.replace("'", "%27") + "'>Yeniden dene</a></div>";
            v.loadDataWithBaseURL(null, html, "text/html", "utf-8", sonAdres);
        }
    }

    /** Sitenin paylaşma ve kopyalama düğmelerini telefonun kendi özelliklerine bağlar. */
    private class Kopru {
        @JavascriptInterface
        public void paylas(String baslik, String adres) {
            runOnUiThread(() -> startActivity(Intent.createChooser(new Intent(Intent.ACTION_SEND)
                    .setType("text/plain").putExtra(Intent.EXTRA_SUBJECT, baslik)
                    .putExtra(Intent.EXTRA_TEXT, baslik + "\n" + adres), "Paylaş")));
        }

        @JavascriptInterface
        public void kopyala(String metin) {
            runOnUiThread(() -> ((ClipboardManager) getSystemService(CLIPBOARD_SERVICE))
                    .setPrimaryClip(ClipData.newPlainText("Umut Defteri", metin)));
        }

        @JavascriptInterface
        public void tema(boolean gece) { runOnUiThread(() -> renkUygula(gece)); }
    }
}
