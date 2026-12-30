# -*- coding: utf-8 -*-
"""Logo e imágenes oficiales de GTAHUB. No van dentro del programa: se bajan tal cual de gtahub.gg y se guardan en «datos»."""
import os
import struct
import time
import urllib.request

import hub

IMAGENES = {
    "logo.webp": "/static/img/logoComplete.webp", "logo.png": "/images/favicon/android-icon-192x192.png", "fondo.webp": "/static/img/background.webp",
    "orion.webp": "/static/img/orion.webp", "andromeda.webp": "/static/img/andromeda.webp", "pegasus.webp": "/static/img/pegasus.webp",
}
ENLACE_LOGO = "https://gtahub.gg/images/favicon/android-icon-192x192.png"  # Discord las coge directamente de su web
ENLACE_SERVIDOR = "https://gtahub.gg/static/img/%s.webp"


def _es_imagen(b):
    return b[:4] == b"RIFF" and b[8:12] == b"WEBP" or b[:8] == b"\x89PNG\r\n\x1a\n"


def bajar(carpeta, anotar, forzar=False):
    """Baja lo que falte o tenga más de 30 días. Si algo falla, se queda lo que hubiera."""
    carpeta.mkdir(parents=True, exist_ok=True)
    bien = 0
    for nombre, ruta in IMAGENES.items():
        f = carpeta / nombre
        if not forzar and f.is_file() and time.time() - f.stat().st_mtime < 30 * 86400:
            bien += 1
            continue
        try:
            p = urllib.request.Request(hub.WEB + ruta, headers={"User-Agent": hub.AGENTE})
            with urllib.request.urlopen(p, timeout=20) as r:
                b = r.read(3_000_000)
            if not _es_imagen(b):
                raise ValueError("no es una imagen")
            tmp = f.with_suffix(".tmp")
            tmp.write_bytes(b)
            os.replace(tmp, f)
            bien += 1
        except Exception as x:
            anotar("No he podido bajar %s de gtahub.gg (%s: %s)" % (nombre, type(x).__name__, x))
    if bien:
        _icono(carpeta)
    return bien == len(IMAGENES)


def _icono(carpeta):
    """El mismo logo, metido tal cual en un .ico para los accesos directos de Windows."""
    try:
        b = (carpeta / "logo.png").read_bytes()
        ancho, alto = struct.unpack(">II", b[16:24])
        (carpeta / "logo.ico").write_bytes(struct.pack("<HHHBBBBHHII", 0, 1, 1, ancho % 256, alto % 256, 0, 0, 1, 32, len(b), 22) + b)
    except (OSError, struct.error):
        pass


def listo(carpeta):
    return all((carpeta / n).is_file() for n in IMAGENES)
