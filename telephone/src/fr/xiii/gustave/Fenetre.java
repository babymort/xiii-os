// GUSTAVE au téléphone : la page de la fenêtre du PC, rangée dans l'application, et ce qu'un navigateur ne sait pas faire (viser un code, prévenir, recevoir un partage, se verrouiller).
// Tout le reste, tunnel et chiffrement compris, est dans loin.js. Aucune bibliothèque : seulement Android. Application développée par Matthieu Lamotte.
package fr.xiii.gustave;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.database.Cursor;
import android.graphics.Insets;
import android.hardware.biometrics.BiometricManager;
import android.hardware.biometrics.BiometricPrompt;
import android.net.Uri;
import android.os.*;
import android.provider.*;
import android.util.Base64;
import android.view.*;
import android.webkit.*;
import android.widget.FrameLayout;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.json.*;

public class Fenetre extends Activity {
    static final String HOTE = "gustave.invalid", PAGE = "https://" + HOTE + "/", DEPOT = "https://raw.githubusercontent.com/babymort/suite-xiii/beta/gustave/telephone/";      // « .invalid » n'existe pas sur Internet : rien ne peut répondre à notre place
    static final long REPOS = 5 * 60_000L, LOURD = 25L << 20;
    WebView vue; FrameLayout cadre; SharedPreferences memoire; ValueCallback<Uri[]> fichiers; PermissionRequest demande; boolean ferme, prete, visible; long parti; String attente; int suite = 10;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b); memoire = getSharedPreferences("gustave", MODE_PRIVATE); Veille.canaux(this); cadre = new FrameLayout(this); vue = new WebView(this);
        cadre.setBackgroundColor(getColor(R.color.fond)); vue.setBackgroundColor(getColor(R.color.fond)); cadre.addView(vue, -1, -1); setContentView(cadre);
        cadre.setOnApplyWindowInsetsListener((v, i) -> {
            if (Build.VERSION.SDK_INT >= 30) { Insets s = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime()); v.setPadding(s.left, s.top, s.right, s.bottom); return WindowInsets.CONSUMED; }
            v.setPadding(i.getSystemWindowInsetLeft(), i.getSystemWindowInsetTop(), i.getSystemWindowInsetRight(), i.getSystemWindowInsetBottom()); return i.consumeSystemWindowInsets();
        });
        WebSettings r = vue.getSettings(); r.setJavaScriptEnabled(true); r.setDomStorageEnabled(true); r.setMediaPlaybackRequiresUserGesture(false); r.setAllowFileAccess(false); r.setAllowContentAccess(false); r.setSupportMultipleWindows(false); r.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW); r.setTextZoom((int) (getResources().getConfiguration().fontScale * 100));
        vue.addJavascriptInterface(new Pont(), "GUSTAVE_APPLI"); vue.setWebViewClient(new Client()); vue.setWebChromeClient(new Chrome());
        if (getApplicationInfo() != null && (getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0) WebView.setWebContentsDebuggingEnabled(true);
        String code = code(getIntent()); if (code == null) lire(getIntent());
        ferme = memoire.getBoolean("verrou", true) && memoire.getBoolean("relie", false) && protege(); vue.loadUrl(PAGE + (code == null ? fil(getIntent()) : code)); if (ferme) verrouiller(); nouvelle();
    }

    static String fil(Intent i) { String f = i.getStringExtra("fil"); return f != null && f.matches("[\\w-]{1,60}") ? "#" + f : ""; }
    static String code(Intent i) { Uri u = i.getData(); return Intent.ACTION_VIEW.equals(i.getAction()) && u != null && "gustave".equals(u.getScheme()) && u.getFragment() != null && u.getFragment().matches("g=[\\w-]{20,400}") ? "#" + u.getFragment() : null; }

    @Override protected void onNewIntent(Intent i) {
        super.onNewIntent(i); setIntent(i); String c = code(i), f = fil(i);
        if (c != null) js("LOIN.relier(" + JSONObject.quote(c) + ")"); else if (!f.isEmpty()) js("LOIN.ouvrir(" + JSONObject.quote(f.substring(1)) + ")"); else lire(i);
    }

    void js(String s) { runOnUiThread(() -> vue.evaluateJavascript("try{" + s + "}catch(e){}", null)); }

    // --- « Partager » depuis une autre application, ou un texte sélectionné
    void lire(Intent i) {
        String a = i.getAction(); if (!Intent.ACTION_SEND.equals(a) && !Intent.ACTION_SEND_MULTIPLE.equals(a) && !Intent.ACTION_PROCESS_TEXT.equals(a)) return;
        final List<Uri> L = new ArrayList<>(); if (Intent.ACTION_SEND_MULTIPLE.equals(a)) { List<Uri> x = i.getParcelableArrayListExtra(Intent.EXTRA_STREAM); if (x != null) L.addAll(x); } else { Uri x = i.getParcelableExtra(Intent.EXTRA_STREAM); if (x != null) L.add(x); }
        CharSequence t = i.getCharSequenceExtra(Intent.ACTION_PROCESS_TEXT.equals(a) ? Intent.EXTRA_PROCESS_TEXT : Intent.EXTRA_TEXT); final String texte = t == null ? "" : t.toString(); i.setAction(Intent.ACTION_MAIN);
        new Thread(() -> {
            try {
                JSONArray F = new JSONArray(); long total = 0;
                for (Uri u : L) {
                    if (!"content".equals(u.getScheme()) || F.length() >= 10) continue; ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] z = new byte[65536]; int n;
                    try (InputStream e = getContentResolver().openInputStream(u)) { while (e != null && (n = e.read(z)) > 0) { total += n; if (total > LOURD) throw new IOException("lourd"); o.write(z, 0, n); } }
                    F.put(new JSONObject().put("nom", nom(u)).put("type", String.valueOf(getContentResolver().getType(u))).put("d", Base64.encodeToString(o.toByteArray(), Base64.URL_SAFE | Base64.NO_WRAP | Base64.NO_PADDING)));
                }
                attente = new JSONObject().put("texte", texte).put("fichiers", F).toString(); if (prete) donner();
            } catch (IOException | JSONException | SecurityException x) { dire("Ce partage est trop lourd, ou ne peut pas être lu."); }
        }).start();
    }
    void donner() { String p = attente; attente = null; if (p != null) js("LOIN.recevoir(" + p.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029") + ")"); }
    String nom(Uri u) { try (Cursor c = getContentResolver().query(u, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) { if (c != null && c.moveToFirst() && c.getString(0) != null) return c.getString(0); } catch (RuntimeException x) { } return "fichier"; }
    void dire(String t) { runOnUiThread(() -> android.widget.Toast.makeText(this, t, android.widget.Toast.LENGTH_LONG).show()); }

    // --- la page vient de l'application, jamais d'Internet
    class Client extends WebViewClient {
        @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest q) {
            Uri u = q.getUrl(); if (!HOTE.equals(u.getHost())) return null; String p = u.getPath(); p = p == null || p.equals("/") ? "index.html" : p.substring(1); Map<String, String> h = new HashMap<>(); boolean cadre_ = p.equals("cadre.html");
            h.put("Content-Security-Policy", getString(cadre_ ? R.string.regles_cadre : R.string.regles)); h.put("X-Content-Type-Options", "nosniff"); h.put("Cache-Control", "no-cache");
            try { if (p.contains("..")) throw new IOException(); return new WebResourceResponse(genre(p), p.matches(".*\\.(png|mp3|ico)") ? null : "utf-8", 200, "OK", h, getAssets().open("page/" + p)); }
            catch (IOException x) { return new WebResourceResponse("text/plain", "utf-8", 404, "Absent", h, new ByteArrayInputStream(new byte[0])); }
        }
        String genre(String p) { String e = p.substring(p.lastIndexOf('.') + 1); switch (e) { case "html": return "text/html"; case "js": return "text/javascript"; case "css": return "text/css"; case "svg": return "image/svg+xml"; case "png": return "image/png"; case "mp3": return "audio/mpeg"; default: return "application/octet-stream"; } }
        @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest q) {
            Uri u = q.getUrl(); if (HOTE.equals(u.getHost())) return false; String s = u.getScheme();
            if (q.isForMainFrame() && ("https".equals(s) || "http".equals(s) || "mailto".equals(s) || "tel".equals(s))) try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (ActivityNotFoundException x) { dire("Aucune application n'ouvre ce lien."); } return true;
        }
        @Override public void onPageFinished(WebView v, String u) { if (u.startsWith(PAGE) && !prete) { prete = true; v.postDelayed(Fenetre.this::donner, 800); } }
        @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) { recreate(); return true; }
    }

    class Chrome extends WebChromeClient {
        View plein; CustomViewCallback fin;
        @Override public void onPermissionRequest(PermissionRequest q) { runOnUiThread(() -> {
            if (!HOTE.equals(q.getOrigin().getHost())) { q.deny(); return; } List<String> P = new ArrayList<>(); for (String r : q.getResources()) { if (r.equals(PermissionRequest.RESOURCE_VIDEO_CAPTURE)) P.add(Manifest.permission.CAMERA); if (r.equals(PermissionRequest.RESOURCE_AUDIO_CAPTURE)) P.add(Manifest.permission.RECORD_AUDIO); }
            if (P.isEmpty()) { q.deny(); return; } P.removeIf(x -> checkSelfPermission(x) == PackageManager.PERMISSION_GRANTED); if (P.isEmpty()) q.grant(q.getResources()); else { demande = q; requestPermissions(P.toArray(new String[0]), 2); }
        }); }
        @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> f, FileChooserParams p) {
            if (fichiers != null) fichiers.onReceiveValue(null); fichiers = f; Intent i = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE, p.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
            try { startActivityForResult(Intent.createChooser(i, "Joindre"), 3); } catch (ActivityNotFoundException x) { fichiers = null; return false; } return true;
        }
        @Override public void onShowCustomView(View v, CustomViewCallback f) { plein = v; fin = f; v.setBackgroundColor(0xff000000); cadre.addView(v, -1, -1); vue.setVisibility(View.GONE); }
        @Override public void onHideCustomView() { if (plein == null) return; cadre.removeView(plein); plein = null; vue.setVisibility(ferme ? View.INVISIBLE : View.VISIBLE); fin.onCustomViewHidden(); }
    }

    @Override public void onRequestPermissionsResult(int n, String[] p, int[] r) { if (n == 2 && demande != null) { boolean ok = r.length > 0; for (int x : r) ok &= x == PackageManager.PERMISSION_GRANTED; if (ok) demande.grant(demande.getResources()); else demande.deny(); demande = null; } }
    @Override protected void onActivityResult(int n, int r, Intent d) {
        if (n == 3 && fichiers != null) { Uri[] U = null; if (r == RESULT_OK && d != null) { ClipData c = d.getClipData(); if (c != null) { U = new Uri[c.getItemCount()]; for (int i = 0; i < U.length; i++) U[i] = c.getItemAt(i).getUri(); } else if (d.getData() != null) U = new Uri[]{d.getData()}; } fichiers.onReceiveValue(U); fichiers = null; }
        if (n == 4) { if (r == RESULT_OK) ouvrir(); else moveTaskToBack(true); }
    }

    // --- l'empreinte, le visage ou le code du téléphone
    boolean protege() { return getSystemService(KeyguardManager.class).isDeviceSecure(); }
    void ouvrir() { ferme = false; parti = 0; vue.setVisibility(View.VISIBLE); }
    void verrouiller() {
        ferme = true; vue.setVisibility(View.INVISIBLE);
        if (Build.VERSION.SDK_INT >= 30) new BiometricPrompt.Builder(this).setTitle("GUSTAVE").setSubtitle("Pour parler à ton PC").setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_WEAK | BiometricManager.Authenticators.DEVICE_CREDENTIAL).build().authenticate(new CancellationSignal(), getMainExecutor(), new BiometricPrompt.AuthenticationCallback() {
            @Override public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult r) { ouvrir(); }
            @Override public void onAuthenticationError(int c, CharSequence t) { if (c == BiometricPrompt.BIOMETRIC_ERROR_NO_DEVICE_CREDENTIAL) ouvrir(); else if (c != BiometricPrompt.BIOMETRIC_ERROR_CANCELED) moveTaskToBack(true); }
        });
        else { Intent i = getSystemService(KeyguardManager.class).createConfirmDeviceCredentialIntent("GUSTAVE", "Pour parler à ton PC"); if (i == null) ouvrir(); else startActivityForResult(i, 4); }
    }
    @Override protected void onStart() { super.onStart(); visible = true; if (parti != 0 && (ferme || SystemClock.elapsedRealtime() - parti > REPOS) && memoire.getBoolean("verrou", true) && memoire.getBoolean("relie", false) && protege()) verrouiller(); else if (!ferme) parti = 0; getSystemService(NotificationManager.class).cancel(9); }
    @Override protected void onStop() { super.onStop(); visible = false; if (parti == 0) parti = SystemClock.elapsedRealtime(); }
    @Override public void onConfigurationChanged(Configuration c) { super.onConfigurationChanged(c); int f = getColor(R.color.fond); cadre.setBackgroundColor(f); vue.setBackgroundColor(f); boolean clair = (c.uiMode & Configuration.UI_MODE_NIGHT_MASK) != Configuration.UI_MODE_NIGHT_YES; if (Build.VERSION.SDK_INT >= 30) { int m = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS; getWindow().getInsetsController().setSystemBarsAppearance(clair ? m : 0, m); } }
    @Override public void onBackPressed() { vue.evaluateJavascript("!!(window.LOIN&&LOIN.retour())", r -> { if (!"true".equals(r)) moveTaskToBack(true); }); }
    @Override protected void onDestroy() { stopService(new Intent(this, Veille.class)); cadre.removeAllViews(); vue.destroy(); super.onDestroy(); }

    // --- une version plus récente de l'application, regardée une fois par jour
    int version() { try { return (int) getPackageManager().getPackageInfo(getPackageName(), 0).getLongVersionCode(); } catch (PackageManager.NameNotFoundException x) { return 0; } }
    void nouvelle() {
        long t = System.currentTimeMillis(); if (t - memoire.getLong("vu", 0) < 20 * 3600_000L) return;
        new Thread(() -> { try { HttpURLConnection c = (HttpURLConnection) new URL(DEPOT + "version.json").openConnection(); c.setConnectTimeout(8000); c.setReadTimeout(8000); byte[] z = new byte[4096]; int n; try (InputStream e = c.getInputStream()) { n = e.read(z); } JSONObject j = new JSONObject(new String(z, 0, Math.max(0, n), StandardCharsets.UTF_8)); memoire.edit().putLong("vu", t).apply(); if (j.getInt("code") > version()) vue.postDelayed(() -> js("LOIN.maj(" + JSONObject.quote(j.optString("version")) + "," + JSONObject.quote(DEPOT + "GUSTAVE.apk") + ")"), 6000); } catch (IOException | JSONException x) { } }).start();
    }

    // --- ce que la page demande au téléphone
    class Pont {
        @JavascriptInterface public int version() { return Fenetre.this.version(); }
        @JavascriptInterface public String modele() { memoire.edit().putBoolean("relie", true).apply(); String m = Build.MODEL, f = Build.MANUFACTURER; return m.toLowerCase(Locale.ROOT).startsWith(f.toLowerCase(Locale.ROOT)) ? m : f.substring(0, 1).toUpperCase(Locale.ROOT) + f.substring(1) + " " + m; }
        @JavascriptInterface public void vibrer() { getSystemService(Vibrator.class).vibrate(VibrationEffect.createOneShot(40, VibrationEffect.DEFAULT_AMPLITUDE)); }
        @JavascriptInterface public boolean verrou() { return protege() && memoire.getBoolean("verrou", true); }
        @JavascriptInterface public void poserVerrou(boolean on) { memoire.edit().putBoolean("verrou", on).apply(); if (on && !protege()) dire("Choisis d'abord un code de verrouillage dans les réglages du téléphone."); }
        @JavascriptInterface public void travail(boolean on) { runOnUiThread(() -> { Intent i = new Intent(Fenetre.this, Veille.class); try { if (on && visible) { if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED && !memoire.getBoolean("demande", false)) { memoire.edit().putBoolean("demande", true).apply(); requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 5); } startForegroundService(i); } else if (!on) vue.postDelayed(() -> stopService(i), 1500); } catch (RuntimeException x) { } }); }
        @JavascriptInterface public void notifier(String titre, String texte, String fil) { if (visible) return; Notification n = new Notification.Builder(Fenetre.this, Veille.VIF).setSmallIcon(R.drawable.signe).setColor(getColor(R.color.encre)).setContentTitle(titre).setContentText(texte).setStyle(new Notification.BigTextStyle().bigText(texte)).setAutoCancel(true).setVisibility(Notification.VISIBILITY_PRIVATE).setContentIntent(Veille.ouvrir(Fenetre.this, fil, suite++)).build(); getSystemService(NotificationManager.class).notify(9, n); }
        @JavascriptInterface public void enregistrer(String nom, String genre, String d) {
            ContentValues v = new ContentValues(); v.put(MediaStore.Downloads.DISPLAY_NAME, nom.replaceAll("[/\\\\\\x00-\\x1f]", " ")); v.put(MediaStore.Downloads.MIME_TYPE, genre); Uri u = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
            try (OutputStream o = u == null ? null : getContentResolver().openOutputStream(u)) { if (o == null) throw new IOException(); o.write(Base64.decode(d, Base64.DEFAULT)); dire("Enregistré dans les téléchargements"); } catch (IOException | IllegalArgumentException x) { if (u != null) getContentResolver().delete(u, null, null); dire("Le fichier n'a pas pu être enregistré."); }
        }
    }
}
