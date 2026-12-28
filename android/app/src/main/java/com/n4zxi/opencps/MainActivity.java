package com.n4zxi.opencps;

import android.app.Activity;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Log;
import android.view.ViewGroup;
import android.webkit.DownloadListener;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;

public class MainActivity extends Activity {
    private static final String TAG = "OpenCPS";
    private static final int FILE_PICK = 4101;

    private WebView web;
    private ValueCallback<Uri[]> pendingFiles;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        UsbBridge.setActivity(this);

        // Build the WebView in code so the app needs no AndroidX libraries.
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.rgb(20, 27, 26));
        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(20, 27, 26));
        root.addView(web, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setContentView(root);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowContentAccess(true);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        WebView.setWebContentsDebuggingEnabled(true);

        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                if ("127.0.0.1".equals(u.getHost()) || "localhost".equals(u.getHost())) {
                    return false;
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, u));
                } catch (Exception ignored) {
                }
                return true;
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback,
                                             FileChooserParams params) {
                if (pendingFiles != null) {
                    pendingFiles.onReceiveValue(null);
                }
                pendingFiles = callback;
                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("*/*");
                try {
                    startActivityForResult(intent, FILE_PICK);
                    return true;
                } catch (Exception e) {
                    pendingFiles = null;
                    return false;
                }
            }
        });

        web.setDownloadListener(new DownloadListener() {
            @Override
            public void onDownloadStart(String url, String userAgent, String contentDisposition,
                                        String mimetype, long contentLength) {
                saveDownload(url, contentDisposition);
            }
        });

        // Start the embedded Python OpenCPS server on a background thread.
        new Thread(() -> {
            try {
                if (!Python.isStarted()) {
                    Python.start(new AndroidPlatform(getApplicationContext()));
                }
                Python py = Python.getInstance();
                PyObject mod = py.getModule("android_main");
                int port = mod.callAttr("start_server").toInt();
                final String url = "http://127.0.0.1:" + port + "/";
                runOnUiThread(() -> web.loadUrl(url));
            } catch (final Throwable t) {
                Log.e(TAG, "Cannot start OpenCPS", t);
                runOnUiThread(() -> {
                    String msg = android.text.TextUtils.htmlEncode(String.valueOf(t));
                    web.loadDataWithBaseURL(null,
                            "<html><body style='background:#141b1a;color:#f4efe3;font-family:sans-serif;padding:24px'>"
                                    + "<h2>OpenCPS could not start</h2><pre style='white-space:pre-wrap'>" + msg + "</pre></body></html>",
                            "text/html", "utf-8", null);
                });
            }
        }, "opencps-python").start();
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == FILE_PICK) {
            if (pendingFiles != null) {
                Uri[] result = null;
                if (resultCode == RESULT_OK && data != null && data.getData() != null) {
                    result = new Uri[] { data.getData() };
                }
                pendingFiles.onReceiveValue(result);
                pendingFiles = null;
            }
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    private static String filenameFrom(String url, String disposition) {
        String name = "";
        if (disposition != null) {
            int i = disposition.indexOf("filename=");
            if (i >= 0) {
                name = disposition.substring(i + 9).trim();
                if (name.startsWith("\"")) {
                    name = name.substring(1);
                    int j = name.indexOf('"');
                    if (j >= 0) name = name.substring(0, j);
                } else {
                    int j = name.indexOf(';');
                    if (j >= 0) name = name.substring(0, j);
                }
            }
        }
        if (name.isEmpty()) {
            String p = Uri.parse(url).getLastPathSegment();
            if (p != null) name = p;
        }
        name = name.replaceAll("[^A-Za-z0-9._()+-]", "_");
        return name.isEmpty() ? "opencps-download" : name;
    }

    private static void copyStream(InputStream in, OutputStream out) throws IOException {
        byte[] buf = new byte[32768];
        int n;
        while ((n = in.read(buf)) > 0) {
            out.write(buf, 0, n);
        }
    }

    private void saveDownload(final String url, final String disposition) {
        new Thread(() -> {
            HttpURLConnection conn = null;
            try {
                URL u = new URL(url);
                if (!"127.0.0.1".equals(u.getHost()) && !"localhost".equals(u.getHost())) {
                    throw new Exception("Untrusted download address");
                }
                conn = (HttpURLConnection) u.openConnection();
                conn.setConnectTimeout(15000);
                conn.setReadTimeout(60000);
                String header = conn.getHeaderField("Content-Disposition");
                final String name = filenameFrom(url, header != null ? header : disposition);
                if (conn.getResponseCode() != 200) {
                    throw new Exception("HTTP " + conn.getResponseCode());
                }
                try (InputStream in = conn.getInputStream()) {
                    if (Build.VERSION.SDK_INT >= 29) {
                        ContentValues values = new ContentValues();
                        values.put(MediaStore.Downloads.DISPLAY_NAME, name);
                        values.put(MediaStore.Downloads.MIME_TYPE, "application/octet-stream");
                        values.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                        ContentResolver cr = getContentResolver();
                        Uri target = cr.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                        if (target == null) {
                            throw new Exception("Cannot create the download file");
                        }
                        try (OutputStream out = cr.openOutputStream(target)) {
                            if (out == null) throw new Exception("Cannot open the download file");
                            copyStream(in, out);
                        }
                    } else {
                        File dir = new File(getExternalFilesDir(null), "Downloads");
                        if (!dir.exists() && !dir.mkdirs()) {
                            throw new Exception("Cannot create the download folder");
                        }
                        try (OutputStream out = new FileOutputStream(new File(dir, name))) {
                            copyStream(in, out);
                        }
                    }
                }
                runOnUiThread(() -> Toast.makeText(MainActivity.this,
                        "Saved " + name + " to Downloads", Toast.LENGTH_LONG).show());
            } catch (final Exception e) {
                Log.e(TAG, "download failed", e);
                runOnUiThread(() -> Toast.makeText(MainActivity.this,
                        "Download failed: " + e.getMessage(), Toast.LENGTH_LONG).show());
            } finally {
                if (conn != null) conn.disconnect();
            }
        }, "opencps-download").start();
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        UsbBridge.closeQuietly();
        super.onDestroy();
    }
}
