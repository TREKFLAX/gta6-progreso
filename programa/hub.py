# -*- coding: utf-8 -*-
"""Lo que GTAHUB publica en su web: cuánta gente hay en cada servidor y quién está en directo."""
import json
import urllib.request

WEB = "https://gtahub.gg"
PAGINA = "https://trekflax-gtahub.pages.dev"
AGENTE = "TREKFLAX-GTAHUB/2.1"
SERVIDORES = {"orion": "Orion", "andromeda": "Andromeda", "pegasus": "English"}
_WEBS = ("https://kick.com/", "https://www.kick.com/", "https://twitch.tv/", "https://www.twitch.tv/", "https://www.youtube.com/", "https://youtube.com/", "https://www.tiktok.com/")


def _pedir(ruta):
    p = urllib.request.Request(WEB + ruta, headers={"User-Agent": AGENTE, "Accept": "application/json"})
    with urllib.request.urlopen(p, timeout=12) as r:
        return json.loads(r.read(400000).decode("utf-8"))


def version():
    try:
        p = urllib.request.Request(PAGINA + "/version.json", headers={"User-Agent": AGENTE})
        with urllib.request.urlopen(p, timeout=10) as r:
            v = str(json.loads(r.read(2000).decode("utf-8")).get("version"))
        return v if len(v) < 12 and all(x.isdigit() for x in v.split(".")) else ""
    except Exception:
        return ""


def _foto(u):
    u = str(u or "")
    return u[:400] if u.startswith(("https://files.kick.com/", "https://static-cdn.jtvnw.net/", "https://yt3.ggpht.com/", "https://yt3.googleusercontent.com/")) else ""


def jugadores():
    d = _pedir("/api/landing")
    r = {k: d[k] for k in ("orion", "andromeda", "pegasus", "connected", "peak") if isinstance(d.get(k), int)}
    if "orion" not in r:
        raise ValueError("respuesta distinta")
    return r


def directos():
    r = []
    for s in _pedir("/streams?lang=es"):
        u = str(s.get("channel_url") or "")
        if u.startswith(_WEBS):
            r.append({"web": str(s.get("platform") or "")[:12], "canal": str(s.get("channel") or "")[:60], "nombre": str(s.get("user_name") or "")[:60], "titulo": str(s.get("title") or "")[:160],
                      "viendo": s["viewer_count"] if isinstance(s.get("viewer_count"), int) else 0, "enlace": u[:300],
                      "foto": _foto(s.get("profile_image_url"))})
    return sorted(r, key=lambda x: -x["viendo"])[:40]
