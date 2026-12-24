// OS XIII — Boîte XIII : lit les conversations dans la page officielle déjà connectée (Gmail, Outlook, WhatsApp Web, Teams) et y écrit une réponse.
// Chargé dans un monde à part : la page ne le voit pas, rien ne part ailleurs que dans la Boîte. Repères : attributs prévus pour les lecteurs
// d'écran et identifiants d'essai des services, pas leurs classes brouillées (elles changent à chaque version).
//   xiii.lister()            → {etat, fils: [{cle, contact, adresse, sujet, texte, quand, non_lu}]}   ne touche à rien
//   xiii.ouvrir(cle, nom)    → {etat, messages: [{de, nom, texte, quand}]}                            ouvre la conversation dans la page
//   xiii.repondre(cle, nom, texte, essai) → {etat}      vérifie le destinataire, écrit, relit, puis seulement envoie
// etat : ok, connexion (pas connecté), charge (page pas encore prête), illisible (page changée), ou une phrase d'erreur dans « erreur ».
// Application développée par Matthieu Lamotte.
(() => {
  const h = location.hostname, faux = document.documentElement.dataset.xiiiFaux;      // faux : pages d'essai de tests/boite.py
  const S = faux || (h === 'mail.google.com' ? 'gmail' : h === 'web.whatsapp.com' ? 'whatsapp' : /^outlook\./.test(h) ? 'outlook' : /^teams\./.test(h) ? 'teams' : '');
  if (window.xiii || window.top !== window) return;
  const $ = (s, r) => (r || document).querySelector(s), $$ = (s, r) => [...(r || document).querySelectorAll(s)];
  const net = t => (t || '').replace(/[\u200b-\u200f\u202a-\u202e\u2060\ufeff]/g, '').replace(/\u00a0/g, ' ');
  const ligne = t => net(t).replace(/\s+/g, ' ').trim();
  const visible = e => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
  const nomme = (e, re) => re.test(ligne(e.getAttribute('aria-label'))) || re.test(ligne(e.getAttribute('title'))) || re.test(ligne(e.getAttribute('data-tooltip')));
  const attendre = (f, ms) => new Promise(ok => { const fin = Date.now() + ms, t = () => { let r; try { r = f(); } catch { r = null; } r || Date.now() > fin ? ok(r || null) : setTimeout(t, 120); }; t(); });

  // texte tel qu'il s'affiche : émojis dessinés en image, retours à la ligne, sans icônes ni parties cachées
  function lire(racine) {
    let o = ''; if (!racine) return o;
    (function va(n) {
      if (n.nodeType === 3) { o += n.nodeValue.replace(/\s+/g, ' '); return; }
      if (n.nodeType !== 1 || /^(svg|SCRIPT|STYLE|BUTTON|TITLE)$/.test(n.tagName)) return;
      if (n.tagName === 'IMG') { if (/emoji|^\p{Extended_Pictographic}/u.test(n.className + ' ' + n.alt) || n.dataset.plainText) o += n.alt; return; }
      if (n.tagName === 'BR') { o += '\n'; return; }
      const s = getComputedStyle(n); if (s.display === 'none' || s.visibility === 'hidden') return;
      const b = !/^(inline|contents)/.test(s.display); if (b && o && !o.endsWith('\n')) o += '\n';
      n.childNodes.forEach(va); if (b && !o.endsWith('\n')) o += '\n';
    })(racine);
    return net(o).replace(/ *\n */g, '\n').replace(/\n{3,}/g, '\n\n').trim();
  }

  // « 14:32 », « hier », « mar. », « 24 déc. 2026 à 14:04 », « Thu, Dec 24, 2026, 2:04 PM » → 2026-12-24T14:32:00 (heure du PC)
  const MOIS = [/^janv?|^jan/, /^f[eé]v|^feb/, /^mars?$|^mar$/, /^avr|^apr/, /^mai|^may/, /^juin|^jun/, /^juil|^jul/, /^ao[uû]|^aug/, /^sep/, /^oct/, /^nov/, /^d[eé]c/];
  const JOURS = [/^dim|^sun/, /^lun|^mon/, /^mar(?!s)|^tue/, /^mer|^wed/, /^jeu|^thu/, /^ven|^fri/, /^sam|^sat/];
  const anglais = () => /^en-us|^en$/i.test(document.documentElement.lang || '');
  function quand(t) {
    t = ligne(t).toLowerCase(); if (!t) return '';
    const d = new Date(); let x, vu = false; d.setSeconds(0, 0);
    if ((x = /(\d{4})-(\d\d)-(\d\d)/.exec(t))) { d.setFullYear(+x[1], x[2] - 1, +x[3]); vu = true; }
    else if ((x = /(\d{1,2})[/.](\d{1,2})[/.](\d{2,4})/.exec(t)) || (x = /(\d{1,2})[/.](\d{1,2})(?![\d:])/.exec(t))) {
      const [j, m] = anglais() ? [x[2], x[1]] : [x[1], x[2]], a = x[3] ? +x[3] + (x[3].length < 3 ? 2000 : 0) : d.getFullYear();
      d.setFullYear(a, m - 1, +j); if (!x[3] && d > new Date(Date.now() + 864e5)) d.setFullYear(a - 1); vu = true;
    } else {
      for (const y of [...t.matchAll(/(\d{1,2})(?:er)?\s+(\p{L}{3,})/gu), ...[...t.matchAll(/(\p{L}{3,})\.?\s+(\d{1,2})(?![\d:h])/gu)].map(y => [0, y[2], y[1]])]) {
        const m = MOIS.findIndex(r => r.test(y[2])); if (m < 0) continue;
        const a = /\b(20\d\d)\b/.exec(t); d.setFullYear(a ? +a[1] : d.getFullYear(), m, +y[1]); if (!a && d > new Date(Date.now() + 864e5)) d.setFullYear(d.getFullYear() - 1); vu = true; break;
      }
      if (!vu && /^(hier|yesterday)/.test(t)) { d.setDate(d.getDate() - 1); vu = true; }
      if (!vu) { const j = JOURS.findIndex(r => r.test(t)); if (j >= 0) { d.setDate(d.getDate() - ((d.getDay() - j + 7) % 7 || 7)); vu = true; } }
    }
    if ((x = /(\d{1,2})\s?[:h]\s?(\d\d)\s*([ap])?\.?m?/.exec(t))) { d.setHours(+x[1] % (x[3] ? 12 : 24) + (x[3] === 'p' ? 12 : 0), +x[2]); vu = true; }
    else if (vu) d.setHours(12, 0);
    return vu && !isNaN(d) ? iso(d) : '';
  }
  const iso = d => new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 19);

  function presser(e) {
    const r = e.getBoundingClientRect(), o = { bubbles: true, cancelable: true, view: window, button: 0, clientX: r.left + Math.min(20, r.width / 2), clientY: r.top + r.height / 2 };
    e.dispatchEvent(new PointerEvent('pointerdown', { ...o, pointerId: 1, isPrimary: true })); e.dispatchEvent(new MouseEvent('mousedown', o));
    e.dispatchEvent(new PointerEvent('pointerup', { ...o, pointerId: 1, isPrimary: true })); e.dispatchEvent(new MouseEvent('mouseup', o)); e.click();
  }
  // écrit dans la zone de saisie du service, puis relit ce qui s'y trouve : l'envoi n'a lieu que si le texte y est, au caractère près
  const plat = t => net(t).replace(/\s+/g, '');
  async function ecrire(z, texte, garde) {
    z.focus(); const s = getSelection(), r = document.createRange(); r.selectNodeContents(z); r.collapse(true); s.removeAllRanges(); s.addRange(r);
    const la = () => garde ? plat(lire(z)).startsWith(plat(texte)) : plat(lire(z)) === plat(texte);
    if (texte.includes('\n')) {                                      // plusieurs lignes : collées d'un bloc, sinon l'éditeur prend un retour pour un envoi
      const p = new DataTransfer(); p.setData('text/plain', texte); z.dispatchEvent(new ClipboardEvent('paste', { clipboardData: p, bubbles: true, cancelable: true }));
      if (await attendre(la, 1200)) return true;
      if (plat(lire(z)).length > (garde ? garde.length : 0)) return false;
      texte.split('\n').forEach((l, i) => { if (i) document.execCommand('insertLineBreak'); if (l) document.execCommand('insertText', false, l); });
    } else document.execCommand('insertText', false, texte);
    return !!(await attendre(la, 2500));
  }
  const vider = z => { z.focus(); document.execCommand('selectAll'); document.execCommand('delete'); };
  const ENVOYER = /^(envoyer|send)\b(?!.*(plus tard|later|options|programm|schedul))/i, REPONDRE = /^(répondre|reply)$/i;
  const NON_LU = /\b(non[ -]?lue?s?|unread)\b/i, MOI = /^(moi|me|vous|you)$/i;

  const SERVICES = {
    gmail: {
      pret: () => $('div[role="main"]'), connexion: () => /ServiceLogin|signin|\/about/.test(location.href),
      moi: () => (/[\w.+-]+@[\w.-]+/.exec(($('a[aria-label*="@"], [aria-label*="@"][role="button"]') || { getAttribute: () => '' }).getAttribute('aria-label') || document.title) || [''])[0].toLowerCase(),
      // la liste n'est relue que dans la boîte de réception ; la page n'y revient que si rien n'est en cours d'écriture
      placer: () => { if (!/^(#inbox\/?)?$/.test(location.hash) && !$$('div[role="textbox"][contenteditable="true"]').some(visible)) location.hash = '#inbox'; return /^(#inbox\/?)?$/.test(location.hash); },
      fils() {
        const moi = this.moi();
        return $$('tr[role="row"], tr.zA').map(l => {
          const s = $('span[data-legacy-thread-id]', l); if (!s) return null;
          const P = $$('span[email]', l).map(e => ({ nom: ligne(e.getAttribute('name') || e.textContent), adresse: (e.getAttribute('email') || '').toLowerCase() })), A = P.filter(p => p.adresse !== moi && !MOI.test(p.nom));
          const t = $$('td span[title]', l).map(e => quand(e.title)).filter(Boolean)[0], x = $('.y2', l);
          return { cle: s.dataset.legacyThreadId, contact: [...new Set((A.length ? A : P).map(p => p.nom))].join(', '), adresse: ((A.length ? A : P).slice(-1)[0] || {}).adresse || '', sujet: ligne(s.textContent),
                   texte: ligne(x && x.textContent).replace(/^[-–—\s]+/, ''), quand: t || '', non_lu: l.classList.contains('zE') || +getComputedStyle(s).fontWeight >= 600 };
        }).filter(Boolean);
      },
      async secours() {                                              // flux officiel des non lus, si la liste ne se lit plus
        const r = await fetch('/mail/u/0/feed/atom', { credentials: 'include' }); if (!r.ok) return [];
        const x = new DOMParser().parseFromString(await r.text(), 'text/xml'), v = (e, n) => ((e.getElementsByTagName(n)[0] || {}).textContent || '').trim();
        return [...x.getElementsByTagName('entry')].map(e => ({ cle: (/message_id=([0-9a-f]+)/.exec((e.getElementsByTagName('link')[0] || { getAttribute: () => '' }).getAttribute('href') || '') || [])[1] || '',
          contact: v(e, 'name'), adresse: v(e, 'email').toLowerCase(), sujet: v(e, 'title'), texte: v(e, 'summary'), quand: v(e, 'issued') ? iso(new Date(v(e, 'issued'))) : '', non_lu: true })).filter(f => f.cle);
      },
      async aller(cle) { location.hash = '#inbox/' + cle; return !!(await attendre(() => $$('h2[data-legacy-thread-id]').some(e => e.dataset.legacyThreadId === cle && visible(e)) && this.messages().length, 9000)); },
      messages() {
        const moi = this.moi();
        return $$('div[role="main"] [data-legacy-message-id]').filter(visible).map(m => {
          const e = $('span[email]', m), c = $('.a3s', m), q = $$('.gmail_quote, .gmail_extra, blockquote', c || m); q.forEach(x => { x.dataset.xiiiCite = x.style.display || ' '; x.style.display = 'none'; });
          const texte = lire(c || $('.iA, .y2', m)); q.forEach(x => { x.style.display = x.dataset.xiiiCite.trim(); delete x.dataset.xiiiCite; });
          return { de: e && (e.getAttribute('email') || '').toLowerCase() === moi ? 'moi' : 'eux', nom: ligne(e && (e.getAttribute('name') || e.textContent)), texte, quand: $$('span[title]', m).map(x => quand(x.title)).filter(Boolean)[0] || '' };
        }).filter(m => m.texte);
      },
      async zone() {
        const b = $$('div[role="main"] [role="button"], div[role="main"] [role="link"]').filter(e => visible(e) && (REPONDRE.test(ligne(e.textContent)) || nomme(e, REPONDRE))).pop(); if (!b) return null;
        presser(b); return attendre(() => $$('div[role="main"] div[role="textbox"][contenteditable="true"]').filter(visible).pop(), 6000);
      },
      bouton: z => { for (let r = z; r; r = r.parentElement) { const b = $$('[role="button"]', r).filter(e => visible(e) && (ENVOYER.test(ligne(e.textContent)) || nomme(e, ENVOYER)))[0]; if (b) return b; } return null; },
    },
    outlook: {
      pret: () => $('[role="listbox"]') || $('[role="option"][data-convid]'), connexion: () => /login\.|\/owa\/auth/.test(location.href), placer: () => true,
      parties(l) {
        const T = $$('span[title]', l).filter(e => !e.hasAttribute('aria-describedby')), s = T.find(e => /@/.test(e.title)) || T[0], t = T.find(e => e !== s && /\d/.test(e.title) && quand(e.title));
        const F = $$('span, div', l).filter(e => !e.children.length && ligne(e.textContent) && !e.closest('button') && e !== s && e !== t && visible(e)), k = t ? F.filter(e => t.compareDocumentPosition(e) & 4) : [], a = s ? F.filter(e => s.compareDocumentPosition(e) & 4 && !k.includes(e)) : [];
        return { s, t, sujet: ligne((a[0] || {}).textContent), texte: ligne((k[k.length - 1] || {}).textContent) };
      },
      fils() {
        return $$('[role="option"][data-convid]').map(l => {
          const p = this.parties(l), b = $$('button', l), lu = b.some(e => nomme(e, /marquer comme non lu|mark as unread/i)), pas = b.some(e => nomme(e, /marquer comme lu|mark as read/i));
          return { cle: l.dataset.convid, contact: ligne(p.s && p.s.textContent), adresse: ((/[\w.+-]+@[\w.-]+/.exec((p.s || {}).title || '') || [''])[0]).toLowerCase(), sujet: p.sujet, texte: p.texte, quand: quand((p.t || {}).title || ''),
                   non_lu: pas || (!lu && NON_LU.test(l.getAttribute('aria-label') || '')) };
        }).filter(f => f.contact);
      },
      volet: () => $$('[role="main"]').find(v => $('[role="document"]', v)),
      signe() { const v = this.volet(); return v ? lire($('[role="document"]', v)).slice(0, 200) + v.textContent.length : ''; },
      async aller(cle) {
        const l = () => $$('[role="option"][data-convid]').find(e => e.dataset.convid === cle); if (!l()) return false;
        if (l().getAttribute('aria-selected') === 'true' && this.volet()) return true;
        const avant = this.signe(), p = this.parties(l()); presser(p.s || l());
        return !!(await attendre(() => l() && l().getAttribute('aria-selected') === 'true' && this.volet() && this.signe() !== avant, 9000));
      },
      messages() {
        const v = this.volet(); if (!v) return [];
        const H = $$('[data-testid="SentReceivedSavedTime"]', v);
        return $$('[role="document"]', v).filter(visible).map((c, i) => {
          let b = c; while (b.parentElement && b.parentElement !== v && $$('[role="document"]', b.parentElement).length === 1) b = b.parentElement;
          const q = $$('#divRplyFwdMsg, #appendonsend, blockquote', c); q.forEach(x => { x.style.display = 'none'; }); const texte = lire(c); q.forEach(x => { x.style.display = ''; });
          const n = $$('[data-lpc-hover-target-id], span[title*="@"], [aria-label^="De "], [aria-label^="From "]', b).find(e => !c.contains(e));
          return { de: 'eux', nom: ligne(n && n.textContent), texte, quand: quand(ligne((H[i] || {}).textContent)) };
        }).filter(m => m.texte);
      },
      async zone() {
        const v = this.volet(), Z = () => $$('[role="textbox"][contenteditable="true"]').filter(visible), avant = Z(), b = v && $$('[aria-label]', v).filter(e => visible(e) && REPONDRE.test(ligne(e.getAttribute('aria-label')))).pop(); if (!b) return null;
        presser(b); return attendre(() => Z().find(z => !avant.includes(z) && this.bouton(z)), 8000);
      },
      bouton: z => { for (let r = z; r; r = r.parentElement) { const b = $('[data-testid="ComposeSendButton"]', r) || $$('button', r).find(e => visible(e) && nomme(e, ENVOYER)); if (b) return b.tagName === 'BUTTON' ? b : $('button', b) || b; } return null; },
    },
    whatsapp: {
      pret: () => $('#pane-side') && $$('#pane-side span[title]').length, connexion: () => !$('#pane-side') && !!$('canvas, [data-ref]'), placer: () => true,
      // les lignes : les enfants du bloc qui contient le plus de noms de conversation
      lignes() { let L = [], P = $('#pane-side'); if (!P) return L; for (const e of [P, ...$$('div', P)]) { const c = [...e.children].filter(x => $('span[title]', x)); if (c.length > L.length) L = c; } return L; },
      nom: l => ligne($('span[title]', l).title),
      fils() {
        const L = this.lignes(), N = L.map(this.nom);
        return L.map((l, i) => {
          const F = lire(l).split('\n').map(ligne).filter(x => x && x !== N[i]), t = F.find(x => quand(x) && x.length < 12), nl = $$('[aria-label]', l).find(e => NON_LU.test(e.getAttribute('aria-label')));
          const reste = F.filter(x => x !== t && !/^\d{1,3}$/.test(x) && !/^\p{Lu}{1,3}$/u.test(x));
          // deux conversations du même nom : impossible de savoir à laquelle on répond, donc la Boîte n'y répondra pas
          return { cle: N[i], contact: N[i], adresse: '', sujet: '', texte: reste.join(' '), quand: quand(t || ''), non_lu: !!nl, double: N.filter(n => n === N[i]).length > 1 };
        });
      },
      titre: () => { const e = $('#main header'); return e ? $$('span[title], span[dir="auto"]', e).map(x => ligne(x.title || x.textContent)).filter(Boolean) : []; },
      async aller(cle) {
        const l = this.lignes().find(x => this.nom(x) === cle); if (this.titre()[0] === cle) return true; if (!l) return false;
        presser($('span[title]', l)); return !!(await attendre(() => this.titre()[0] === cle && this.messages().length, 9000));
      },
      messages() {
        return $$('#main [data-pre-plain-text]').map(e => {
          const x = /^\[([^\]]*)\]\s*(.*?):\s*$/.exec(net(e.dataset.prePlainText)) || [], id = (e.closest('[data-id]') || { dataset: {} }).dataset.id || '';
          return { de: e.closest('.message-out') || /^true_/.test(id) ? 'moi' : 'eux', nom: x[2] || '', texte: lire($('.selectable-text', e) || e), quand: quand((x[1] || '').split(',').reverse().join(' ')) };
        }).filter(m => m.texte);
      },
      zone: async () => $('#main footer [contenteditable="true"]'),
      bouton: () => { const b = $('#main footer [data-icon="send"], #main footer [data-icon*="send"]'); return b ? b.closest('button, [role="button"]') || b : $$('#main footer button').find(e => nomme(e, ENVOYER)); },
    },
    teams: {
      pret: () => $('[data-tid="simple-collab-dnd-rail"]') || $('[role="treeitem"][data-item-type="chat"]'), connexion: () => /login\.|\/_#\/login/.test(location.href), placer: () => true,
      lignes: () => $$('[role="treeitem"][data-item-type="chat"]').filter(l => $('[id^="title-chat-list-item_"]', l)),
      fils() {
        return this.lignes().map(l => {
          const n = $('[id^="title-chat-list-item_"]', l), nom = ligne(n.textContent), t = $('time', l), F = lire(l).split('\n').map(ligne).filter(x => x && x !== nom), h = t ? ligne(t.textContent) : F.find(x => x.length < 12 && quand(x));
          return { cle: n.id.slice(21), contact: nom, adresse: '', sujet: '', texte: F.filter(x => x !== h && !NON_LU.test(x) && !/^\d{1,3}$/.test(x)).join(' '), quand: (t && t.dateTime && iso(new Date(t.dateTime))) || quand(h || ''),
                   non_lu: NON_LU.test(l.getAttribute('aria-label') || '') || $$('[aria-label], [class]', l).some(e => NON_LU.test(e.getAttribute('aria-label') || '')) || +getComputedStyle(n).fontWeight >= 600 };
        });
      },
      titre: () => ligne(($('[data-tid="chat-title"]') || {}).textContent),
      async aller(cle, nom) {
        const l = this.lignes().find(x => $('[id^="title-chat-list-item_"]', x).id.slice(21) === cle); if (!l) return false;
        if (this.titre() !== nom || l.getAttribute('aria-selected') !== 'true') presser($('[id^="title-chat-list-item_"]', l));
        return !!(await attendre(() => this.titre() === nom && this.messages().length, 9000));
      },
      messages() {
        return $$('[data-tid="chat-pane-message"]').map(m => {
          const b = m.closest('[data-tid="chat-pane-item"]') || m, c = $('[id^="content-"], [data-message-content]', m) || m, k = +m.dataset.mid;
          return { de: m.closest('.fui-ChatMyMessage') || $('.fui-ChatMyMessage', b) ? 'moi' : 'eux', nom: ligne(($('[data-tid="message-author-name"]', b) || {}).textContent), texte: lire(c), quand: k > 1e12 ? iso(new Date(k)) : '' };
        }).filter(m => m.texte);
      },
      zone: async () => $('[data-tid="ckeditor"][contenteditable="true"], [data-tid="ckeditor"] [contenteditable="true"]'),
      bouton: () => $('[data-tid="newMessageCommands-send"], button[name="send"]') || $$('button').find(e => visible(e) && nomme(e, ENVOYER)),
    },
  };
  const s = SERVICES[S], proteger = f => async (...a) => { try { return await f(...a); } catch (e) { return { etat: 'illisible', erreur: String(e && e.message || e).slice(0, 200) }; } };
  const etat = () => !s ? 'connexion' : s.connexion() ? 'connexion' : s.pret() ? 'ok' : 'charge';
  window.xiii = {
    lister: proteger(async () => {
      let e = etat(); if (e !== 'ok') return { etat: e };
      if (!s.placer()) await attendre(s.placer, 1500);
      let F = (await attendre(() => { const x = s.fils(); return x.length && x; }, 5000)) || [], vide = !F.length;
      if (vide && s.secours) { F = await s.secours(); }
      return { etat: vide && !F.length && !/aucun|vide|no (new |unread )?mail|empty|rien à lire|tout est lu/i.test(document.body.innerText.slice(0, 20000)) ? 'illisible' : 'ok', fils: F.slice(0, 40) };
    }),
    ouvrir: proteger(async (cle, nom) => etat() !== 'ok' ? { etat: etat() } : !(await s.aller(cle, nom)) ? { etat: 'introuvable' } : { etat: 'ok', messages: s.messages().slice(-40) }),
    repondre: proteger(async (cle, nom, texte, essai) => {
      if (etat() !== 'ok') return { etat: etat() };
      if (S === 'whatsapp' && s.fils().filter(f => f.cle === cle).length > 1) return { etat: 'erreur', erreur: 'Deux conversations portent ce nom : répondez dans la page, pour ne pas vous tromper de personne' };
      if (!(await s.aller(cle, nom))) return { etat: 'introuvable' };
      const z = await s.zone(); if (!z) return { etat: 'erreur', erreur: 'La zone de réponse est introuvable' };
      const garde = plat(lire(z)), mail = S === 'gmail' || S === 'outlook';
      if (garde && !mail) return { etat: 'erreur', erreur: 'Un brouillon est déjà commencé dans cette conversation : envoyez-le ou effacez-le d\'abord' };
      if (!(await ecrire(z, texte, garde))) { if (!mail) vider(z); return { etat: 'erreur', erreur: 'Le texte ne s\'est pas écrit correctement, rien n\'est parti' }; }
      if (S === 'whatsapp' ? s.titre()[0] !== cle : S === 'teams' ? s.titre() !== nom : false) { vider(z); return { etat: 'erreur', erreur: 'La conversation a changé pendant l\'écriture, rien n\'est parti' }; }
      const b = await attendre(() => { const x = s.bouton(z); return x && x.getAttribute('aria-disabled') !== 'true' && !x.disabled && x; }, 3000);
      if (!b) return { etat: 'erreur', erreur: 'Le bouton Envoyer est introuvable, votre réponse est restée en brouillon dans la page' };
      if (essai) { return { etat: 'ok', essai: true }; }
      presser(b);
      return (await attendre(() => !z.isConnected || !visible(z) || !plat(lire(z)).startsWith(plat(texte)), 9000)) ? { etat: 'ok' } : { etat: 'erreur', erreur: 'Le départ de la réponse n\'est pas confirmé : vérifiez dans la page' };
    }),
    // ce qu'il faut pour réparer une lecture cassée, sans aucun texte de message
    diagnostic: () => JSON.stringify({ service: S, etat: etat(), chemin: location.pathname.replace(/[^/a-z]/gi, '').slice(0, 40), langue: document.documentElement.lang, lignes: s ? s.fils().length : 0,
      roles: ['row', 'option', 'treeitem', 'listitem', 'gridcell', 'main', 'document', 'textbox'].map(r => r + ':' + $$('[role="' + r + '"]').length).join(' '),
      reperes: ['span[data-legacy-thread-id]', 'span[email]', '[data-convid]', '#pane-side', '#pane-side span[title]', '[data-pre-plain-text]', '[data-item-type="chat"]', '[id^="title-chat-list-item_"]', '[data-tid="chat-pane-message"]', '[data-tid="ckeditor"]'].map(q => q + ':' + $$(q).length).join(' ') }),
    essai_dates: async T => ({ dates: T.map(quand) }),
  };
})();
