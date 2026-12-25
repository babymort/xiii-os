# OS XIII — rendus en cours, quel que soit le logiciel : on regarde quels programmes écrivent une vidéo, une image ou un son.
# Aucun réglage dans Kdenlive, Blender ou HandBrake : la lecture se fait dans /proc, sans rien ralentir.
#   lister() → [{"appli", "fichier", "octets", "depuis" (secondes), "pid"}]
# Application développée par Matthieu Lamotte.
import os, time

MOTEURS = {"melt": "Kdenlive", "kdenlive_render": "Kdenlive", "kdenlive": "Kdenlive", "shotcut": "Shotcut", "blender": "Blender", "ffmpeg": "FFmpeg", "HandBrakeCLI": "HandBrake", "ghb": "HandBrake",
           "resolve": "DaVinci Resolve", "natron": "Natron", "NatronRenderer": "Natron", "synfig": "Synfig", "olive-editor": "Olive", "gst-launch-1.0": "GStreamer", "realesrgan-ncnn-vulkan": "Agrandir"}
SORTIES = (".mp4", ".mov", ".mkv", ".webm", ".mxf", ".avi", ".m4v", ".mts", ".wav", ".flac", ".mp3", ".aac", ".m4a", ".opus", ".gif", ".exr", ".png", ".tif", ".tiff", ".jpg", ".dpx", ".part", ".xiii-partiel")


def _depuis(pid, racine):
    """Secondes écoulées depuis le lancement du programme."""
    with open("%s/%s/stat" % (racine, pid)) as f: debut = int(f.read().rsplit(")", 1)[1].split()[19]) / os.sysconf("SC_CLK_TCK")
    with open(racine + "/uptime") as f: return max(0, float(f.read().split()[0]) - debut)


def _ecrit(pid, racine):
    """Le plus gros fichier de sortie que ce programme a ouvert en écriture."""
    L = []; d = "%s/%s/fd" % (racine, pid)
    for n in os.listdir(d):
        try:
            c = os.readlink(os.path.join(d, n))
            if not c.startswith("/") or not c.lower().endswith(SORTIES): continue
            with open("%s/%s/fdinfo/%s" % (racine, pid, n)) as f: mode = next(int(l.split()[1], 8) for l in f if l.startswith("flags"))
            if mode & 3: L.append((os.path.getsize(c), c))
        except (OSError, StopIteration, ValueError): pass
    return max(L) if L else None


def lister(racine="/proc"):
    R = {}
    for pid in os.listdir(racine):
        if not pid.isdigit(): continue
        try:
            with open("%s/%s/cmdline" % (racine, pid), "rb") as f: nom = os.path.basename(f.read().split(b"\0")[0].decode(errors="replace"))
            appli = MOTEURS.get(nom) or MOTEURS.get(nom.split("-")[0] if nom.startswith("blender") else "")
            if not appli: continue
            x = _ecrit(pid, racine)
            if x and x[1] not in R: R[x[1]] = {"appli": appli, "fichier": x[1], "octets": x[0], "depuis": _depuis(pid, racine), "pid": int(pid)}
        except (OSError, IndexError, ValueError): pass          # programme terminé entre-temps, ou d'un autre compte
    return sorted(R.values(), key=lambda r: -r["depuis"])


def duree(s):
    s = int(s); return "%d s" % s if s < 60 else "%d min" % (s // 60) if s < 3600 else "%d h %02d" % (s // 3600, s // 60 % 60)
