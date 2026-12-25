# OS XIII — téléviseurs DLNA (UPnP) : les trouver sur le réseau, leur faire lire une adresse, les arrêter. Aucune dépendance.
#   chercher() → [Tele]      jouer(tele, url, titre)      arreter(tele)
# La recherche part du port 8791/udp : c'est celui que le pare-feu d'OS XIII ouvre aux réponses du réseau local.
# Ce que répond un appareil n'est pas de confiance : taille limitée, et les commandes ne partent que vers l'appareil qui a répondu.
# Application développée par Matthieu Lamotte.
import re, html, socket, time, urllib.request, urllib.parse
from collections import namedtuple

Tele = namedtuple("Tele", "nom ip commande service")
MAXI = 256 * 1024


def _lire(url, donnees=None, entetes=None, delai=5):
    class Sur_place(urllib.request.HTTPRedirectHandler):          # pas de renvoi vers une autre adresse
        def redirect_request(self, *a): return None
    r = urllib.request.build_opener(urllib.request.ProxyHandler({}), Sur_place).open(urllib.request.Request(url, donnees, entetes or {}), timeout=delai)
    with r: return r.read(MAXI).decode("utf-8", "replace")


def _balise(t, xml):
    m = re.search(r"<(?:\w+:)?%s\b[^>]*>(.*?)</(?:\w+:)?%s>" % (t, t), xml, re.S)
    return html.unescape(m.group(1).strip()) if m else ""


def decrire(url, ip):
    """Fiche d'un appareil : None s'il ne sait pas lire une vidéo, ou s'il renvoie vers une autre machine que lui."""
    if urllib.parse.urlsplit(url).scheme != "http" or urllib.parse.urlsplit(url).hostname != ip: return None
    x = _lire(url); base = _balise("URLBase", x) or url
    for s in re.findall(r"<service>.*?</service>", x, re.S):
        t = _balise("serviceType", s)
        if not re.fullmatch(r"urn:schemas-upnp-org:service:AVTransport:\d", t): continue
        c = urllib.parse.urljoin(base, _balise("controlURL", s)); u = urllib.parse.urlsplit(c)
        if u.scheme == "http" and u.hostname == ip: return Tele((_balise("friendlyName", x) or "Téléviseur")[:60], ip, c, t)
    return None


def chercher(duree=4, port=8791, cible=("239.255.255.250", 1900)):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); L, vus = [], set()
    with s:
        try: s.bind(("", port))
        except OSError: s.bind(("", 0))
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        q = "M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\nST: urn:schemas-upnp-org:device:MediaRenderer:1\r\n\r\n".encode()
        fin = time.time() + duree; s.sendto(q, cible); relance = time.time() + 1
        while (r := fin - time.time()) > 0:
            s.settimeout(min(r, .5))
            try: d, (ip, _p) = s.recvfrom(4096)
            except socket.timeout:
                if relance and time.time() > relance: s.sendto(q, cible); relance = 0          # l'UDP se perd parfois en Wi-Fi
                continue
            m = re.search(rb"(?im)^location:\s*(\S+)", d)
            if not m or m.group(1) in vus or len(vus) > 40: continue
            vus.add(m.group(1))
            try: t = decrire(m.group(1).decode(), ip)
            except (OSError, ValueError): continue
            if t and t not in L: L.append(t)
    return sorted(L)


def _ordre(t, action, corps=""):
    x = ('<?xml version="1.0" encoding="utf-8"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
         '<u:%s xmlns:u="%s"><InstanceID>0</InstanceID>%s</u:%s></s:Body></s:Envelope>' % (action, t.service, corps, action)).encode()
    return _lire(t.commande, x, {"Content-Type": 'text/xml; charset="utf-8"', "SOAPACTION": '"%s#%s"' % (t.service, action)}, 10)


PROTOCOLE = "http-get:*:video/mpeg:DLNA.ORG_OP=00;DLNA.ORG_CI=1;DLNA.ORG_FLAGS=8D100000000000000000000000000000"

def jouer(t, url, titre="Écran"):
    e = html.escape
    fiche = ('<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"><item id="0" parentID="-1" restricted="1">'
             '<dc:title>%s</dc:title><upnp:class>object.item.videoItem.videoBroadcast</upnp:class><res protocolInfo="%s">%s</res></item></DIDL-Lite>' % (e(titre), PROTOCOLE, e(url)))
    try: _ordre(t, "Stop")
    except OSError: pass          # rien n'était en lecture
    _ordre(t, "SetAVTransportURI", "<CurrentURI>%s</CurrentURI><CurrentURIMetaData>%s</CurrentURIMetaData>" % (e(url), e(fiche)))
    _ordre(t, "Play", "<Speed>1</Speed>")


def arreter(t):
    try: _ordre(t, "Stop")
    except OSError: pass
