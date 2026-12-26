/* GUSTAVE Web, le terminal (terminal.py), affiché par xterm.js dans sa propre page. Application développée par Matthieu Lamotte. */
"use strict";
(async () => {
  const fil = new URLSearchParams(location.search).get("fil") || "", api = async d => { const r = await fetch("/api/plus/terminal", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) }), j = await r.json().catch(() => ({})); if (!r.ok) throw Error(j.erreur || "Le terminal ne répond pas"); return j; };
  const t = new Terminal({ fontFamily: 'ui-monospace, "Cascadia Mono", Consolas, "DejaVu Sans Mono", monospace', fontSize: 14, cursorBlink: !matchMedia("(prefers-reduced-motion:reduce)").matches, scrollback: 5000, screenReaderMode: false, theme: { background: "#0b0b0d", foreground: "#f2f2f4", cursor: "#f0b378", cursorAccent: "#0b0b0d", selectionBackground: "#5b452e", black: "#1a1a1d", brightBlack: "#74747c", red: "#ff8a80", green: "#86d79b", yellow: "#f0b378", blue: "#8ab4f8", magenta: "#d7a6f0", cyan: "#7fd6d6", white: "#d9d9de", brightWhite: "#ffffff" } }), fit = new FitAddon.FitAddon();
  t.loadAddon(fit); t.open(document.getElementById("t")); fit.fit(); let id = "", n = 0, file = "", part = false;
  const vider = async () => { if (part) return; part = true; while (file && id) { const x = file; file = ""; try { await api({ faire: "ecrire", id, t: x }); } catch { break; } } part = false; };
  const ouvrir = async () => { const r = await api({ faire: "ouvrir", fil, c: t.cols, l: t.rows }); id = r.id; n = 0; parent.postMessage({ gustave: "terminal", id, ou: r.ou }, location.origin); api({ faire: "taille", id, c: t.cols, l: t.rows }).catch(() => {}); };
  t.onData(d => { if (!id) { if (d === "\r") lancer(); return; } file += d; vider(); }); t.attachCustomKeyEventHandler(e => { if (e.type === "keydown" && (e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === "c" && t.hasSelection()) { navigator.clipboard?.writeText(t.getSelection()); e.preventDefault(); return false; } return !((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === "v"); });
  let taille = 0; new ResizeObserver(() => { clearTimeout(taille); taille = setTimeout(() => { fit.fit(); if (id) api({ faire: "taille", id, c: t.cols, l: t.rows }).catch(() => {}); }, 120); }).observe(document.body);
  async function lancer() {
    try { await ouvrir(); t.reset(); t.focus(); while (id) { const r = await api({ faire: "lire", id, depuis: n }); n = r.n; if (r.d) t.write(Uint8Array.from(atob(r.d), c => c.charCodeAt(0))); if (r.fini) break; } } catch (e) { t.write("\r\n\x1b[33m" + e.message + "\x1b[0m"); }
    id = ""; t.write("\r\n\x1b[90mTerminal fermé. Entrée pour en ouvrir un autre.\x1b[0m\r\n");
  }
  lancer();
})();
