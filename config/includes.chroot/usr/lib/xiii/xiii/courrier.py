# OS XIII — le courrier de la Boîte XIII : lit les mails par IMAP et répond par SMTP, sans fenêtre.
#   comptes()  : comptes Google et Outlook perso reliés par « Comptes en ligne » de Linux (gnome-online-accounts : connexion officielle dans le
#                navigateur, aucun mot de passe ici), plus les autres adresses entrées à la main (Orange, Free, OVH, iCloud…)
#   relever(c, L) : ajoute à la liste des conversations de la Boîte ce qui est arrivé depuis la dernière fois ; repondre(c, conv, texte) ; lu(c, conv)
# Rien n'est modifié sur le serveur, sauf « lu » quand on ouvre une conversation et la copie d'une réponse dans les envoyés.
# Application développée par Matthieu Lamotte.
import os, re, ssl, json, html, email, email.policy, email.utils, imaplib, smtplib, hashlib, datetime, html.parser
from email.message import EmailMessage

MANUELS = os.path.expanduser("~/.config/xiii/boite-imap.json"); SUIVI = os.path.expanduser("~/.local/share/xiii/boite/courrier.json")
JOURS, MAXI, OCTETS = 21, 80, 400000                                  # trois semaines, 80 mails par dossier et par relève, 400 Ko lus par mail (le texte est au début)
CONNUS = {"orange.fr": ("imap.orange.fr", "smtp.orange.fr"), "wanadoo.fr": ("imap.orange.fr", "smtp.orange.fr"), "free.fr": ("imap.free.fr", "smtp.free.fr"), "sfr.fr": ("imap.sfr.fr", "smtp.sfr.fr"),
          "laposte.net": ("imap.laposte.net", "smtp.laposte.net"), "icloud.com": ("imap.mail.me.com", "smtp.mail.me.com"), "me.com": ("imap.mail.me.com", "smtp.mail.me.com"), "yahoo.fr": ("imap.mail.yahoo.com", "smtp.mail.yahoo.com"),
          "yahoo.com": ("imap.mail.yahoo.com", "smtp.mail.yahoo.com"), "gmail.com": ("imap.gmail.com", "smtp.gmail.com"), "bbox.fr": ("imap.bbox.fr", "smtp.bbox.fr"), "gmx.fr": ("imap.gmx.com", "mail.gmx.com"), "ik.me": ("mail.infomaniak.com", "mail.infomaniak.com")}

def _json(f, d):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return d
def _garder(f, v):
    from . import config
    os.makedirs(os.path.dirname(f), exist_ok=True); config.ecrire_json(f, v, 0o600, ensure_ascii=False)

# --- comptes
GOA = "org.gnome.OnlineAccounts"
def _goa():
    """[(chemin, compte, propriétés)] des comptes en ligne qui ont du courrier."""
    from gi.repository import Gio
    try:
        b = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        O = b.call_sync(GOA, "/org/gnome/OnlineAccounts", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", None, None, Gio.DBusCallFlags.NONE, 5000, None).unpack()[0]
    except Exception: return []                                       # service absent ou pas de session
    return [(p, I[GOA + ".Account"], I[GOA + ".Mail"], GOA + ".OAuth2Based" in I) for p, I in O.items() if GOA + ".Mail" in I and I[GOA + ".Mail"].get("ImapSupported") and not I[GOA + ".Account"].get("MailDisabled")]

def goa_possible(): return os.path.exists("/usr/bin/gnome-online-accounts-gtk")

def comptes():
    R = []
    for p, a, m, jeton in _goa():
        t = a.get("ProviderType", ""); canal = "gmail" if t == "google" else "outlook" if t in ("windows_live", "ms_graph") else "mail"
        R.append({"id": "goa:" + a.get("Id", p.rsplit("/", 1)[-1]), "canal": canal, "adresse": m.get("EmailAddress") or a.get("PresentationIdentity", ""), "nom": m.get("Name", ""), "goa": p, "attention": bool(a.get("AttentionNeeded")),
                  "imap": m.get("ImapHost"), "imap_user": m.get("ImapUserName") or m.get("EmailAddress"), "smtp": m.get("SmtpHost"), "smtp_user": m.get("SmtpUserName") or m.get("EmailAddress"), "xoauth2": jeton})
    return R + [dict(c) for c in _json(MANUELS, [])]

def _secret(c, quoi):
    """Mot de passe ou jeton du moment. quoi : « imap » ou « smtp »."""
    if not c.get("goa"): return c["mdp"]
    from gi.repository import Gio, GLib
    b = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    b.call_sync(GOA, c["goa"], GOA + ".Account", "EnsureCredentials", None, None, Gio.DBusCallFlags.NONE, 30000, None)
    if c["xoauth2"]: return b.call_sync(GOA, c["goa"], GOA + ".OAuth2Based", "GetAccessToken", None, None, Gio.DBusCallFlags.NONE, 30000, None).unpack()[0]
    return b.call_sync(GOA, c["goa"], GOA + ".PasswordBased", "GetPassword", GLib.Variant("(s)", (quoi + "-password",)), None, Gio.DBusCallFlags.NONE, 30000, None).unpack()[0]

def serveurs(adresse):
    d = adresse.rsplit("@", 1)[-1].lower(); return CONNUS.get(d, ("imap." + d, "smtp." + d))

def ajouter(adresse, mdp, imap="", smtp="", nom=""):
    """Compte entré à la main : essayé avant d'être gardé. Lève une erreur lisible."""
    i, s = serveurs(adresse); c = {"id": "imap:" + adresse.lower(), "canal": "gmail" if adresse.lower().endswith("@gmail.com") else "mail", "adresse": adresse, "nom": nom, "mdp": mdp, "imap": imap or i, "smtp": smtp or s, "imap_user": adresse, "smtp_user": adresse}
    try: M = _ouvrir(c); M.logout()
    except imaplib.IMAP4.error: raise ValueError("Adresse ou mot de passe refusé. Google, Apple et Yahoo demandent un « mot de passe d'application », à créer dans la sécurité du compte")
    except (OSError, ssl.SSLError) as e: raise ValueError("Le serveur %s ne répond pas (%s)" % (c["imap"], e))
    _garder(MANUELS, [x for x in _json(MANUELS, []) if x["id"] != c["id"]] + [c]); return c
def retirer(i): _garder(MANUELS, [x for x in _json(MANUELS, []) if x["id"] != i]); s = _json(SUIVI, {}); s.pop(i, None); _garder(SUIVI, s)

# --- IMAP
def _hote(h, port):
    n, _s, p = (h or "").partition(":"); return n, int(p or port)
def _ouvrir(c):
    h, p = _hote(c["imap"], 993); M = imaplib.IMAP4_SSL(h, p, ssl_context=CONTEXTE(), timeout=30)
    if c.get("xoauth2"): j = _secret(c, "imap"); M.authenticate("XOAUTH2", lambda _x: ("user=%s\1auth=Bearer %s\1\1" % (c["imap_user"], j)).encode())
    else: M.login(c["imap_user"], _secret(c, "imap"))
    return M
CONTEXTE = ssl.create_default_context

def _envoyes(M):
    """Le dossier des messages envoyés, quel que soit son nom."""
    L = [l.decode(errors="replace") for l in M.list()[1] or [] if l]; m = next((l for l in L if "\\Sent" in l), None) or next((l for l in L if re.search(r"(?i)\b(sent|envoy)", l.rsplit(" ", 1)[-1] + l)), None)
    if not m: return None
    x = re.search(r'(?:NIL|"[^"]*") (?:"((?:[^"\\]|\\.)*)"|(\S+))$', m); return '"%s"' % (x.group(1) or x.group(2)) if x else None

class _Texte(html.parser.HTMLParser):
    """Texte d'un mail en HTML : sans style, sans script, sans la citation du message précédent."""
    BLOCS = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "table", "ul", "ol"}; VIDES = {"br", "img", "hr", "meta", "input", "link", "area", "base", "col", "wbr", "source"}
    def __init__(self): super().__init__(convert_charrefs=True); self.o = []; self.pile = []; self.muet = 0
    def handle_starttag(self, t, a):
        a = dict(a); k = (a.get("class") or "") + " " + (a.get("id") or "")
        cache = t in ("style", "script", "head", "title", "blockquote") or re.search(r"gmail_quote|divRplyFwdMsg|appendonsend|yahoo_quoted|moz-cite", k) or re.search(r"display\s*:\s*none", a.get("style") or "")
        if t in self.BLOCS: self.o.append("\n")
        if t not in self.VIDES: self.pile.append((t, bool(cache))); self.muet += bool(cache)
    def handle_endtag(self, t):
        if any(x == t for x, _c in self.pile):
            while self.pile:
                x, c = self.pile.pop(); self.muet -= c
                if x == t: break
        if t in self.BLOCS: self.o.append("\n")
    def handle_data(self, d):
        if not self.muet: self.o.append(re.sub(r"\s+", " ", d))

CITE = re.compile(r"^\s*(?:>|-{2,} ?(?:message (?:d'origine|original)|original message)|_{10,}\s*$|(?:le|on) .{5,120}(?:a écrit|wrote) ?:|de ?: .+<?\S+@\S+)", re.I)
def texte(m):
    """Ce que la personne a écrit, sans la citation ni l'image de suivi."""
    p = m.get_body(preferencelist=("plain", "html"))
    if p is None: return ""
    try: t = p.get_content()
    except (LookupError, ValueError, KeyError): t = (p.get_payload(decode=True) or b"").decode("latin-1", "replace")
    if p.get_content_type() == "text/html" or re.match(r"\s*<(?:!doctype|html)", t, re.I): x = _Texte(); x.feed(t); x.close(); t = "".join(x.o)
    L = []; l = [re.sub(r"[\u200b-\u200f\u00ad\ufeff\u034f]", "", y).replace("\xa0", " ").rstrip() for y in t.replace("\r", "").split("\n")]
    for i, y in enumerate(l):
        if CITE.match(y) or (re.match(r"(?i)\s*(?:le|on) .{5,}$", y) and i + 1 < len(l) and re.search(r"(?i)(?:a écrit|wrote) ?:\s*$", l[i + 1])):
            if any(z.strip() for z in L): break
            if y.lstrip().startswith(">"): continue
        if y.strip() == "--" or y == "-- ": break                     # la signature commence là
        L.append(y)
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]{2,}", " ", "\n".join(L))).strip()[:20000]

def _date(m):
    try: d = email.utils.parsedate_to_datetime(str(m["Date"]))
    except (TypeError, ValueError): d = None
    d = d or datetime.datetime.now(); return (d.astimezone() if d.tzinfo else d).replace(tzinfo=None, microsecond=0).isoformat()
def _ids(m, *k): return [x for h in k for x in re.findall(r"<[^<>\s]+>", str(m.get(h) or ""))]
def _sujet(m): return re.sub(r"\s+", " ", str(m.get("Subject") or "")).strip()
def _nu(s): return re.sub(r"(?i)^(?:\s*(?:re|fw|fwd|tr|réf?)\s*(?:\[\d+\])?\s*:)+\s*", "", s).strip()

def _message(brut, compte):
    m = email.message_from_bytes(brut, policy=email.policy.default); nom, a = email.utils.parseaddr(str(m.get("From") or "")); r = email.utils.parseaddr(str(m.get("Reply-To") or ""))[1]
    moi = a.lower() == compte["adresse"].lower(); vers = email.utils.getaddresses([str(m.get("To") or "")])
    x = {"de": "moi" if moi else "eux", "nom": nom or a, "texte": texte(m), "quand": _date(m), "mid": (_ids(m, "Message-ID") or ["<%s@xiii>" % hashlib.sha256(brut[:4000]).hexdigest()[:24]])[0]}
    P = [p.get_filename() for p in m.iter_attachments() if p.get_filename()]
    if P: x["pieces"] = P[:12]
    if not x["texte"]: x["texte"] = "(pièce jointe)" if P else "(message sans texte)"
    return x, {"refs": _ids(m, "References", "In-Reply-To"), "sujet": _sujet(m), "nom": nom, "adresse": (r or a).lower(), "vers": vers[0] if vers else ("", ""), "moi": moi}

def _ranger(c, L, x, i, lu):
    """Pose un message dans sa conversation (références d'abord, comme un vrai logiciel de courrier), ou en ouvre une."""
    miens = [y for y in L if y.get("compte") == c["id"]]
    if any(z.get("mid") == x["mid"] for y in miens for z in y["messages"]): return None
    f = next((y for y in miens if any(z.get("mid") in i["refs"] for z in y["messages"])), None)
    if not f and _nu(i["sujet"]) != i["sujet"]: f = next((y for y in miens if _nu(y["sujet"]) == _nu(i["sujet"]) and y["adresse"] == (i["vers"][1].lower() if i["moi"] else i["adresse"])), None)
    if not f:
        n, a = i["vers"] if i["moi"] else (i["nom"], i["adresse"])
        f = {"id": "%s:%s" % (c["id"], hashlib.sha256(x["mid"].encode()).hexdigest()[:16]), "canal": c["canal"], "compte": c["id"], "contact": n or a, "adresse": a.lower(), "sujet": _nu(i["sujet"]) or "(sans objet)", "statut": "ouverte", "non_lu": False, "messages": []}; L.append(f)
    f["messages"].append(x); f["messages"].sort(key=lambda z: z["quand"])
    if x["de"] == "eux":
        f["non_lu"] = f.get("non_lu", False) or not lu
        if f["statut"] == "resolue" and not lu: f["statut"] = "ouverte"      # une réponse rouvre la conversation
    return f

def relever(c, L):
    """Complète L (les conversations de la Boîte) avec le courrier du compte. Rend le nombre de messages ajoutés."""
    S = _json(SUIVI, {}); s = S.setdefault(c["id"], {}); M = _ouvrir(c); n = 0
    try:
        depuis = (datetime.date.today() - datetime.timedelta(JOURS)); depuis = "%d-%s-%d" % (depuis.day, "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[depuis.month - 1], depuis.year)
        for cle, d in (("recus", "INBOX"), ("envoyes", _envoyes(M))):
            if not d or M.select(d, readonly=True)[0] != "OK": continue
            v = ((M.response("UIDVALIDITY")[1] or [b""])[0] or b"").decode(); k = s.setdefault(cle, {}); vus = set(k.get("vus", [])) if k.get("v") == v and any(f.get("compte") == c["id"] for f in L) else set()
            U = [int(x) for x in (M.uid("SEARCH", None, "SINCE", depuis)[1][0] or b"").split()][-MAXI * 3:]; neufs = [u for u in U if u not in vus][-MAXI:]
            for j in range(0, len(neufs), 20):
                for r in M.uid("FETCH", ",".join(map(str, neufs[j:j + 20])), "(UID FLAGS BODY.PEEK[]<0.%d>)" % OCTETS)[1] or []:
                    if not isinstance(r, tuple): continue
                    try: x, i = _message(r[1], c)
                    except Exception: continue                        # un mail mal formé n'arrête pas les autres
                    u = re.search(rb"UID (\d+)", r[0]); x["uid"] = int(u.group(1)) if u and cle == "recus" else None
                    if cle == "envoyes" and not i["moi"]: x["de"] = "moi"; i["moi"] = True
                    n += bool(_ranger(c, L, x, i, cle == "envoyes" or b"\\Seen" in r[0]))
            if cle == "recus":                                        # lus ailleurs (téléphone…) : la Boîte suit
                non = {int(x) for x in (M.uid("SEARCH", None, "UNSEEN", "SINCE", depuis)[1][0] or b"").split()}
                for f in L:
                    T = [x["uid"] for x in f["messages"] if x.get("uid")] if f.get("compte") == c["id"] else []
                    if T and set(T) & set(U): f["non_lu"] = bool(set(T) & non)
            k.update(v=v, vus=sorted(vus & set(U) | set(neufs)))
    finally:
        try: M.logout()
        except Exception: pass
    _garder(SUIVI, dict(_json(SUIVI, {}), **{c["id"]: s})); return n

def tout_relever():
    """Relève tous les comptes sans la fenêtre (GUSTAVE, tâches programmées). Rien si la Boîte est ouverte : elle le fait déjà."""
    import fcntl
    D = os.path.dirname(SUIVI); f = D + "/conversations.json"; C = comptes()
    if not C: return 0
    os.makedirs(D, exist_ok=True)
    with open(D + "/.ouverte", "w") as v:
        try: fcntl.flock(v, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: return 0
        L = _json(f, []); n = 0
        for c in C:
            try: n += relever(c, L)
            except Exception as e: print("courrier %s : %s" % (c["canal"], e))
        _garder(f, L); return n

def lu(c, conv, oui=True):
    T = [str(x["uid"]) for x in conv["messages"] if x.get("uid")]
    if not T: return
    M = _ouvrir(c)
    try: M.select("INBOX"); M.uid("STORE", ",".join(T if oui else T[-1:]), "+FLAGS" if oui else "-FLAGS", "(\\Seen)")
    finally: M.logout()

def repondre(c, conv, t):
    """Envoie la réponse, rattachée au fil. Rend le message à ajouter à la conversation."""
    if not re.fullmatch(r"[^@\s,;<>]+@[^@\s,;<>]+", conv["adresse"]): raise ValueError("L'adresse du destinataire est inconnue")
    m = EmailMessage(policy=email.policy.SMTP); ids = [x["mid"] for x in conv["messages"] if x.get("mid", "").startswith("<")]
    m["From"] = email.utils.formataddr((c.get("nom") or "", c["adresse"])); m["To"] = email.utils.formataddr((re.sub(r"[\r\n]", " ", conv["contact"]) if "@" not in conv["contact"] else "", conv["adresse"]))
    m["Subject"] = "Re: " + _nu(re.sub(r"[\r\n]+", " ", conv["sujet"])); m["Date"] = email.utils.localtime(); m["Message-ID"] = email.utils.make_msgid(domain=c["adresse"].rsplit("@", 1)[-1])
    if ids: m["In-Reply-To"] = ids[-1]; m["References"] = " ".join(ids[-12:])
    m.set_content(t); h, p = _hote(c["smtp"], 0); s = None
    for port in [p] if p else [465, 587]:                             # chiffré d'emblée, sinon chiffrement demandé avant de s'identifier : jamais en clair
        try: s = smtplib.SMTP_SSL(h, port, timeout=30, context=CONTEXTE()) if port != 587 else smtplib.SMTP(h, port, timeout=30); break
        except (OSError, smtplib.SMTPException) as e: err = e
    if not s: raise OSError("Le serveur d'envoi %s ne répond pas (%s)" % (h, err))
    with s:
        if port == 587: s.starttls(context=CONTEXTE())
        s.ehlo_or_helo_if_needed(); j = _secret(c, "smtp")
        if c.get("xoauth2"): s.auth("XOAUTH2", lambda _x=None: "user=%s\1auth=Bearer %s\1\1" % (c["smtp_user"], j))
        else: s.login(c["smtp_user"], j)
        s.send_message(m)
    if "gmail" not in c["smtp"] and "outlook" not in c["smtp"]:       # Google et Microsoft rangent eux-mêmes la copie
        try:
            M = _ouvrir(c); d = _envoyes(M)
            if d: M.append(d, "(\\Seen)", None, bytes(m))
            M.logout()
        except (OSError, imaplib.IMAP4.error): pass                    # la réponse est partie, seule la copie manque
    return {"de": "moi", "nom": c.get("nom") or c["adresse"], "texte": t, "quand": datetime.datetime.now().replace(microsecond=0).isoformat(), "mid": str(m["Message-ID"])}
