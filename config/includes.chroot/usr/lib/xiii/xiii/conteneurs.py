# OS XIII — services auto-hébergés en conteneurs (Podman, sans Docker Desktop), installés à la demande depuis le Pack conseillé :
#   Stirling PDF (boîte à outils PDF dans le navigateur), Pi-hole (bloqueur de pubs pour tout le réseau de la maison),
#   Chatwoot (messagerie clients), Paperless-ngx (archives de documents avec OCR), Immich (photothèque façon Google Photos),
#   Excalidraw (schémas), Open WebUI avec Ollama (modèles d'IA libres), Jellyfin (films et musiques pour la télé de la maison).
# Rien ne tourne avant le premier clic ; ensuite le service redémarre avec le PC (podman-restart.service) et s'ouvre dans
# une fenêtre d'application (Firefox en mode app). Source dans les listes : « conteneur:CLÉ ».
# Application développée par Matthieu Lamotte.
import os, json, shutil, subprocess, secrets, time, urllib.request

DOSSIER = "/var/lib/xiii/conteneurs"
SERVICES = {
    "stirling": {"nom": "Stirling PDF", "image": "docker.io/stirlingtools/stirling-pdf:latest", "ports": ["127.0.0.1:8794:8080"], "url": "http://127.0.0.1:8794",
                 "env": {"DOCKER_ENABLE_SECURITY": "false", "LANGS": "fr_FR"}, "volumes": ["stirling:/configs"]},
    "pihole": {"nom": "Pi-hole", "image": "docker.io/pihole/pihole:latest", "ports": ["53:53/tcp", "53:53/udp", "127.0.0.1:8795:80"], "url": "http://127.0.0.1:8795/admin",
               "env": {"TZ": "Europe/Paris", "FTLCONF_dns_listeningMode": "all"}, "volumes": ["pihole:/etc/pihole"], "mdp": "FTLCONF_webserver_api_password"},
    "excalidraw": {"nom": "Excalidraw", "image": "docker.io/excalidraw/excalidraw:latest", "ports": ["127.0.0.1:8798:80"], "url": "http://127.0.0.1:8798"},
    "openwebui": {"nom": "Open WebUI", "image": "ghcr.io/open-webui/open-webui:ollama", "ports": ["127.0.0.1:8797:8080"], "url": "http://127.0.0.1:8797",
                  "volumes": ["openwebui:/app/backend/data", "ollama:/root/.ollama"], "env": {"DEFAULT_LOCALE": "fr"}, "secret": "WEBUI_SECRET_KEY", "place": 12},
    # ouvert au réseau : la télé et les téléphones s'y connectent. Vos dossiers y sont en lecture seule.
    "jellyfin": {"nom": "Jellyfin", "image": "docker.io/jellyfin/jellyfin:latest", "reseau": True, "ports": ["8096:8096"], "url": "http://127.0.0.1:8096", "volumes": ["jellyfin-config:/config", "jellyfin-cache:/cache"],
                 "dossiers": ["VIDEOS", "MUSIC", "PICTURES"], "place": 3, "note": "Créez tout de suite le compte administrateur : tant qu'il n'existe pas, n'importe qui sur le réseau peut le créer."},
    "chatwoot": {"nom": "Chatwoot", "compose": "https://raw.githubusercontent.com/chatwoot/chatwoot/develop/docker-compose.production.yaml",
                 "env_modele": "https://raw.githubusercontent.com/chatwoot/chatwoot/develop/.env.example", "env": ".env", "url": "http://127.0.0.1:3000",
                 "sed": "s/^SECRET_KEY_BASE=.*/SECRET_KEY_BASE=@S1@/; s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=@S2@/; s/^RAILS_ENV=.*/RAILS_ENV=production/",
                 "prepa": "podman-compose run --rm rails bundle exec rails db:chatwoot_prepare"},
    "paperless": {"nom": "Paperless-ngx", "compose": "https://raw.githubusercontent.com/paperless-ngx/paperless-ngx/main/docker/compose/docker-compose.sqlite.yml",
                  "env_modele": "https://raw.githubusercontent.com/paperless-ngx/paperless-ngx/main/docker/compose/docker-compose.env", "env": "docker-compose.env",
                  "sed": "$ a PAPERLESS_OCR_LANGUAGE=fra\\nPAPERLESS_TIME_ZONE=Europe/Paris\\nPAPERLESS_SECRET_KEY=@S1@", "url": "http://127.0.0.1:8000"},
    "canvix": {"nom": "Design XIII (Canvix)", "compose": "https://raw.githubusercontent.com/mir-ashiq/canvix/main/docker-compose.prebuilt.yml",
               "env_modele": "https://raw.githubusercontent.com/mir-ashiq/canvix/main/.env.docker.prebuilt.example", "env": ".env",
               "sed": "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=@S2@/; $ a CANVIX_PORT=8796\\nCANVIX_MCP_TOKEN=@JETON@", "url": "http://127.0.0.1:8796",
               "apres": "ia_liens"},
    "immich": {"nom": "Immich", "compose": "https://github.com/immich-app/immich/releases/latest/download/docker-compose.yml",
               "env_modele": "https://github.com/immich-app/immich/releases/latest/download/example.env", "env": ".env",
               "sed": "s/^DB_PASSWORD=.*/DB_PASSWORD=@S2@/", "url": "http://127.0.0.1:2283", "reseau": True},          # l'appli du téléphone s'y connecte
}


# Podman passe devant le pare-feu : un port publié sans adresse est ouvert à tout le réseau. Ces services ne servent qu'à ce PC.
LOCAL = r"""sed -i -E 's/^([[:space:]]*-[[:space:]]*["'"'"']?)(([0-9]+|\$\{[^}]*\}):[0-9]+)/\1127.0.0.1:\2/' docker-compose.yaml"""


def root(cmd, **kw):
    return subprocess.run(["pkexec", "sh", "-c", cmd], capture_output=True, text=True, **kw)


MARQUES = os.path.expanduser("~/.local/share/xiii/conteneurs")


def installe(cle):
    return bool(shutil.which("podman")) and os.path.exists(os.path.join(MARQUES, cle))


def dossiers(s):
    """Dossiers personnels montrés au service, en lecture seule. Un dossier absent vaut « dossier personnel » chez GLib : on ne donne jamais tout le compte."""
    from gi.repository import GLib
    D = [GLib.get_user_special_dir(getattr(GLib.UserDirectory, "DIRECTORY_" + n)) for n in s.get("dossiers", [])]
    return [d for d in D if d and ":" not in d and os.path.isdir(d) and os.path.realpath(d) != os.path.realpath(os.path.expanduser("~"))]


def commande_run(cle, s, mdp=None):
    c = ["podman", "run", "-d", "--name", "xiii-" + cle, "--restart=always"]
    for p in s.get("ports", []): c += ["-p", p]
    for k, v in dict(s.get("env", {}), **({s["mdp"]: mdp} if s.get("mdp") and mdp else {})).items(): c += ["-e", "%s=%s" % (k, v)]
    if s.get("secret"): c += ["-e", "%s=%s" % (s["secret"], secrets.token_hex(32))]
    for v in s.get("volumes", []): c += ["-v", "xiii-" + v]
    for d in dossiers(s): c += ["-v", "%s:/media/%s:ro" % (d, os.path.basename(d))]
    return c + [s["image"]]


def installer(cle, progres=lambda t: None):
    s = SERVICES[cle]; q = lambda a: "'" + str(a).replace("'", "'\\''") + "'"
    if (libre := shutil.disk_usage("/var").free / 1e9) < s.get("place", 0): raise RuntimeError("il faut %d Go libres, il en reste %d" % (s["place"], libre))
    progres("Installation de Podman et téléchargement de %s (mot de passe administrateur)…" % s["nom"])
    pre = "command -v podman >/dev/null || (apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y podman%s); systemctl enable --now podman-restart.service 2>/dev/null; " % (
        " podman-compose" if "compose" in s else "")
    if cle == "pihole":   # le port 53 doit être libre (résolveur local de systemd-resolved)
        pre += "mkdir -p /etc/systemd/resolved.conf.d; printf '[Resolve]\\nDNSStubListener=no\\n' > /etc/systemd/resolved.conf.d/xiii-pihole.conf; systemctl restart systemd-resolved 2>/dev/null; "
    if "compose" in s:
        d = os.path.join(DOSSIER, cle)
        jeton = secrets.token_hex(24)
        sed = s.get("sed", "").replace("@S1@", secrets.token_hex(32)).replace("@S2@", secrets.token_hex(12)).replace("@JETON@", jeton)
        cmd = pre + "mkdir -p %s && cd %s && curl -fsSL %s -o docker-compose.yaml && curl -fsSL %s -o %s && " % (q(d), q(d), q(s["compose"]), q(s["env_modele"]), q(s["env"]))
        if not s.get("reseau"): cmd += LOCAL + " && "
        if sed: cmd += "sed -i %s %s && " % (q(sed), q(s["env"]))
        if s.get("prepa"): cmd += s["prepa"] + " && "
        cmd += "podman-compose up -d"
        r = root(cmd, timeout=3600)
    else:
        mdp = secrets.token_urlsafe(9) if s.get("mdp") else None
        r = root(pre + " ".join(q(a) for a in commande_run(cle, s, mdp)), timeout=1800)
        if mdp and r.returncode == 0:
            os.makedirs(os.path.expanduser("~/.config/xiii"), exist_ok=True)
            with open(os.open(os.path.expanduser("~/.config/xiii/%s-mot-de-passe.txt" % cle), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f: f.write(mdp + "\n")
            progres("Mot de passe de l'interface %s : %s (gardé dans ~/.config/xiii)" % (s["nom"], mdp))
    if r.returncode: raise RuntimeError(((r.stderr or "").strip().splitlines() or ["installation annulée"])[-1][:200])
    os.makedirs(MARQUES, exist_ok=True); open(os.path.join(MARQUES, cle), "w").write(time.strftime("%F %T\n"))
    if "compose" in s and "@JETON@" in s.get("sed", ""):          # jeton MCP gardé côté utilisateur (pont vers Claude, Gemini, Codex)
        f = os.path.expanduser("~/.config/xiii/%s-mcp" % cle); os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, "w").write(json.dumps({"url": s["url"] + "/api/mcp", "jeton": jeton})); os.chmod(f, 0o600)
    if s.get("note"): subprocess.Popen(["notify-send", "-u", "critical", "-a", s["nom"], s["nom"], s["note"]], stderr=subprocess.DEVNULL)
    if s.get("apres") == "ia_liens":
        from . import ia_liens
        progres("Branchement de Design XIII aux IA installées… " + ia_liens.resume(ia_liens.brancher()))


def lancer(cle):
    s = SERVICES[cle]
    if "compose" in s: root("cd %s && podman-compose up -d" % os.path.join(DOSSIER, cle))
    else: subprocess.run(["pkexec", "podman", "start", "xiii-" + cle], capture_output=True)
    for _ in range(40):                                       # le temps que le service réponde
        try: urllib.request.urlopen(s["url"], timeout=1); break
        except Exception: time.sleep(.5)
    nav = ["firefox-esr", "--new-window", s["url"]] if shutil.which("firefox-esr") else ["xdg-open", s["url"]]
    subprocess.Popen(nav, start_new_session=True)


def retirer(cle):
    s = SERVICES[cle]
    if "compose" in s: ok = root("cd %s && podman-compose down -v; rm -rf %s" % ((os.path.join(DOSSIER, cle),) * 2)).returncode == 0
    else: ok = root("podman rm -f xiii-%s" % cle).returncode == 0
    if cle == "pihole": root("rm -f /etc/systemd/resolved.conf.d/xiii-pihole.conf; systemctl restart systemd-resolved")
    if ok:
        try: os.remove(os.path.join(MARQUES, cle))
        except OSError: pass
    return ok
