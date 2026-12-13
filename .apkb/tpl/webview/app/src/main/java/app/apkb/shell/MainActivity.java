package app.apkb.shell;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.PermissionInfo;
import android.graphics.Color;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.view.WindowManager;
import android.webkit.GeolocationPermissions;
import android.webkit.JsResult;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.widget.FrameLayout;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import androidx.webkit.WebViewAssetLoader;
import androidx.webkit.WebViewClientCompat;

public class MainActivity extends Activity {
    private static final int REQ_FILE = 7001;
    private static final int REQ_PERMS = 7002;
    private static final int REQ_BG_LOCATION = 7003;
    private static final int REQ_WEB = 7004;
    private static final int REQ_GEO = 7005;
    private static final String FINE = "android.permission.ACCESS_FINE_LOCATION";
    private static final String COARSE = "android.permission.ACCESS_COARSE_LOCATION";
    private static final String BG_LOCATION = "android.permission.ACCESS_BACKGROUND_LOCATION";
    private WebView web;
    private ValueCallback<Uri[]> chooser;
    private PermissionRequest pendingWeb;
    private String[] pendingWebResources;
    private GeolocationPermissions.Callback pendingGeo;
    private String pendingGeoOrigin;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (getResources().getBoolean(R.bool.apkb_fullscreen)) {
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
        }

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.WHITE);
        web = new WebView(this);
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);

        final WebViewAssetLoader loader = new WebViewAssetLoader.Builder()
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();

        web.setWebViewClient(new WebViewClientCompat() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                return loader.shouldInterceptRequest(request.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                String scheme = u.getScheme();
                if ("http".equals(scheme) || "https".equals(scheme)) {
                    return false;
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, u));
                } catch (ActivityNotFoundException ignored) {
                }
                return true;
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(final PermissionRequest request) {
                handleWebPermission(request);
            }

            @Override
            public void onPermissionRequestCanceled(PermissionRequest request) {
                if (pendingWeb == request) {
                    pendingWeb = null;
                    pendingWebResources = null;
                }
            }

            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
                handleGeolocation(origin, callback);
            }

            @Override
            public boolean onJsAlert(WebView view, String url, String message, final JsResult result) {
                new AlertDialog.Builder(MainActivity.this)
                        .setMessage(message)
                        .setCancelable(false)
                        .setPositiveButton(android.R.string.ok, (d, w) -> result.confirm())
                        .show();
                return true;
            }

            @Override
            public boolean onJsConfirm(WebView view, String url, String message, final JsResult result) {
                new AlertDialog.Builder(MainActivity.this)
                        .setMessage(message)
                        .setCancelable(false)
                        .setPositiveButton(android.R.string.ok, (d, w) -> result.confirm())
                        .setNegativeButton(android.R.string.cancel, (d, w) -> result.cancel())
                        .show();
                return true;
            }

            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (chooser != null) {
                    chooser.onReceiveValue(null);
                }
                chooser = callback;
                try {
                    startActivityForResult(params.createIntent(), REQ_FILE);
                } catch (ActivityNotFoundException e) {
                    chooser = null;
                    return false;
                }
                return true;
            }
        });

        web.setDownloadListener((url, userAgent, contentDisposition, mimeType, contentLength) -> {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
            } catch (Exception ignored) {
            }
        });

        if (getResources().getBoolean(R.bool.apkb_wm)) {
            float d = getResources().getDisplayMetrics().density;
            TextView wm = new TextView(this);
            wm.setText(getString(R.string.apkb_wm_text));
            wm.setTextColor(Color.WHITE);
            wm.setTextSize(11);
            wm.setTypeface(Typeface.create(Typeface.SERIF, Typeface.BOLD));
            wm.setBackgroundColor(0xB3000000);
            wm.setPadding((int) (12 * d), (int) (6 * d), (int) (12 * d), (int) (6 * d));
            wm.setClickable(false);
            wm.setFocusable(false);
            FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.END);
            int m = (int) (8 * d);
            lp.setMargins(m, m, m, m);
            root.addView(wm, lp);
        }

        if (savedInstanceState != null) {
            web.restoreState(savedInstanceState);
        } else {
            web.loadUrl(getString(R.string.apkb_start_url));
        }

        if (savedInstanceState == null) {
            askRuntimePermissions();
        }
    }

    // ---------------------------------------------------------- izin aplikasi

    private List<String> declared() {
        return new ArrayList<>(Arrays.asList(getResources().getStringArray(R.array.apkb_permissions)));
    }

    private boolean granted(String perm) {
        return checkSelfPermission(perm) == PackageManager.PERMISSION_GRANTED;
    }

    /** True kalau izin ini termasuk jenis dangerous di versi Android perangkat sekarang. */
    @SuppressWarnings("deprecation")
    private boolean needsRuntimePrompt(String perm) {
        try {
            PermissionInfo info = getPackageManager().getPermissionInfo(perm, 0);
            return (info.protectionLevel & PermissionInfo.PROTECTION_MASK_BASE) == PermissionInfo.PROTECTION_DANGEROUS;
        } catch (PackageManager.NameNotFoundException e) {
            return false; // izin belum ada di versi Android ini
        }
    }

    private void askRuntimePermissions() {
        ArrayList<String> need = new ArrayList<>();
        for (String p : declared()) {
            if (BG_LOCATION.equals(p)) {
                continue; // diminta terpisah setelah lokasi biasa diberikan
            }
            if (needsRuntimePrompt(p) && !granted(p)) {
                need.add(p);
            }
        }
        if (!need.isEmpty()) {
            requestPermissions(need.toArray(new String[0]), REQ_PERMS);
        } else {
            askBackgroundLocation();
        }
    }

    private void askBackgroundLocation() {
        if (declared().contains(BG_LOCATION) && needsRuntimePrompt(BG_LOCATION)
                && (granted(FINE) || granted(COARSE)) && !granted(BG_LOCATION)) {
            requestPermissions(new String[]{BG_LOCATION}, REQ_BG_LOCATION);
        }
    }

    private String androidPermFor(String webResource) {
        if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(webResource)) {
            return "android.permission.CAMERA";
        }
        if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(webResource)) {
            return "android.permission.RECORD_AUDIO";
        }
        return null;
    }

    /** Izin kamera dan mikrofon dari halaman web (getUserMedia). */
    private void handleWebPermission(PermissionRequest request) {
        List<String> declared = declared();
        ArrayList<String> allowed = new ArrayList<>();
        ArrayList<String> missing = new ArrayList<>();
        for (String res : request.getResources()) {
            String perm = androidPermFor(res);
            if (perm == null) {
                continue;
            }
            if (!declared.contains(perm)) {
                continue; // tidak dipilih saat build
            }
            allowed.add(res);
            if (!granted(perm) && !missing.contains(perm)) {
                missing.add(perm);
            }
        }
        if (allowed.isEmpty()) {
            request.deny();
            return;
        }
        if (missing.isEmpty()) {
            request.grant(allowed.toArray(new String[0]));
            return;
        }
        if (pendingWeb != null) {
            pendingWeb.deny();
        }
        pendingWeb = request;
        pendingWebResources = allowed.toArray(new String[0]);
        requestPermissions(missing.toArray(new String[0]), REQ_WEB);
    }

    private void handleGeolocation(String origin, GeolocationPermissions.Callback callback) {
        List<String> declared = declared();
        ArrayList<String> ask = new ArrayList<>();
        if (declared.contains(FINE)) {
            ask.add(FINE);
        }
        if (declared.contains(COARSE)) {
            ask.add(COARSE);
        }
        if (ask.isEmpty()) {
            callback.invoke(origin, false, false);
            return;
        }
        if (granted(FINE) || granted(COARSE)) {
            callback.invoke(origin, true, false);
            return;
        }
        pendingGeo = callback;
        pendingGeoOrigin = origin;
        requestPermissions(ask.toArray(new String[0]), REQ_GEO);
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_PERMS) {
            askBackgroundLocation();
        } else if (requestCode == REQ_WEB && pendingWeb != null) {
            ArrayList<String> ok = new ArrayList<>();
            for (String res : pendingWebResources) {
                String perm = androidPermFor(res);
                if (perm != null && granted(perm)) {
                    ok.add(res);
                }
            }
            if (ok.isEmpty()) {
                pendingWeb.deny();
            } else {
                pendingWeb.grant(ok.toArray(new String[0]));
            }
            pendingWeb = null;
            pendingWebResources = null;
        } else if (requestCode == REQ_GEO && pendingGeo != null) {
            pendingGeo.invoke(pendingGeoOrigin, granted(FINE) || granted(COARSE), false);
            pendingGeo = null;
            pendingGeoOrigin = null;
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        web.saveState(outState);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == REQ_FILE && chooser != null) {
            chooser.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultCode, data));
            chooser = null;
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
