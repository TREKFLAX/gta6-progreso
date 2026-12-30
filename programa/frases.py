# -*- coding: utf-8 -*-
"""Lo que va saliendo en la segunda línea de Discord y en la barra de OBS."""
import time
from datetime import date, timedelta

GRUPOS = [("servidor", "Gente conectada"), ("sesion", "Esta sesión"), ("historial", "Tus horas en GTAHUB"), ("directos", "Directos de GTAHUB"), ("codigo", "Tu código de creador"), ("organizacion", "Tu organización"), ("logros", "Tus logros"), ("propias", "Tus frases")]


def n(x, d=0):
    s = "{:,.{}f}".format(x, d).replace(",", "_").replace(".", ",").replace("_", ".")
    return s


def dur(seg):
    m = int(seg) // 60
    return "%d h %d min" % (m // 60, m % 60) if m >= 60 else "%d min" % m


def horas(seg):
    return n(seg / 3600, 1 if seg < 36000 * 10 else 0) + " h" if seg >= 3600 else dur(seg)


def puesto(a):
    return " • ".join(x for x in (a["organizacion"], a["rango"]) if x)


def por_dia(ses):
    """Segundos jugados cada día, partiendo las sesiones que pasan de medianoche."""
    r = {}
    for s in ses:
        a = s["inicio"]
        while a < s["fin"]:
            d = date.fromtimestamp(a)
            corte = min(s["fin"], time.mktime((d + timedelta(days=1)).timetuple()))
            r[d] = r.get(d, 0) + corte - a
            a = corte
    return r


def resumen(ses, ahora=None):
    """Cuentas de todas las sesiones guardadas (la de ahora incluida)."""
    ahora = ahora or time.time()
    hoy = date.fromtimestamp(ahora)
    if not ses:
        return None
    dias = por_dia(ses)
    lunes = hoy - timedelta(days=hoy.weekday())
    d, racha = hoy if hoy in dias else hoy - timedelta(days=1), 0
    while d in dias:
        racha, d = racha + 1, d - timedelta(days=1)
    larga = max(ses, key=lambda s: s["fin"] - s["inicio"])
    tramos = [0] * 24
    for s in ses:
        a = s["inicio"]
        while a < s["fin"]:
            b = min(s["fin"], a - a % 3600 + 3600)
            tramos[time.localtime(a).tm_hour] += b - a
            a = b
    return {"total": sum(s["fin"] - s["inicio"] for s in ses), "sesiones": len(ses), "hoy": dias.get(hoy, 0), "semana": sum(v for k, v in dias.items() if k >= lunes), "racha": racha, "dias": len(dias),
            "larga": {"seg": larga["fin"] - larga["inicio"], "t": larga["inicio"]}, "media": sum(s["fin"] - s["inicio"] for s in ses) / len(ses), "hora": max(range(24), key=lambda h: tramos[h]) if any(tramos) else None,
            "tramos": tramos, "desde": min(s["inicio"] for s in ses)}


def todas(a, servidor, gente, r, ses, directos, mio, pico, logro):
    """Lista de (grupo, texto). Solo lo que se sabe de verdad."""
    f = []
    if gente:
        k = a["servidor"]
        if gente.get(k):
            f.append(("servidor", "%s jugando en %s" % (n(gente[k]), servidor)))
        if gente.get("connected"):
            f.append(("servidor", "%s conectados a GTAHUB" % n(gente["connected"])))
        if pico and gente.get(k) and pico > gente[k]:
            f.append(("servidor", "Lo más lleno de hoy: %s en %s" % (n(pico), servidor)))
    if ses:
        s = time.time() - ses["inicio"]
        if s >= 600:
            f.append(("sesion", "%s de rol sin parar" % dur(s)))
        if r and r["sesiones"] > 1 and s > 600 and s >= r["larga"]["seg"] - 5:
            f.append(("sesion", "Mi sesión más larga hasta ahora"))
        f.append(("sesion", "Dentro desde las " + time.strftime("%H:%M", time.localtime(ses["inicio"]))))
    if r and r["sesiones"] > 1:
        f += [("historial", "Esta semana: " + horas(r["semana"])), ("historial", "Sesión número %d" % r["sesiones"]), ("historial", "En total: %s en %d días" % (horas(r["total"]), r["dias"])),
              ("historial", "Récord: %s seguidas" % dur(r["larga"]["seg"])), ("historial", "Mi hora: las %d:00" % r["hora"] if r["hora"] is not None else "")]
        if r["racha"] > 1:
            f.append(("historial", "%d días seguidos entrando" % r["racha"]))
    if mio:
        f.append(("directos", "En directo en %s%s" % (mio["web"].capitalize(), " • %s viendo" % n(mio["viendo"]) if mio["viendo"] else "")))
    if directos:
        f.append(("directos", "%d directos de GTAHUB ahora" % len(directos) if len(directos) > 1 else "1 directo de GTAHUB ahora"))
    if a["codigo"]:
        f.append(("codigo", ("Código %s en gtahub.gg%s" % (a["codigo"], " • " + a["aviso"] if a["aviso"] else ""))))
    if puesto(a):
        f.append(("organizacion", puesto(a)))
    if r and a["meta_semana"]:
        m = a["meta_semana"] * 3600
        f.append(("historial", "Meta de la semana cumplida: %d h" % a["meta_semana"] if r["semana"] >= m else "Meta de la semana: %d %%" % (r["semana"] * 100 // m)))
    if logro:
        f.append(("logros", "Último logro: " + logro["nombre"]))
    f += [("propias", x) for x in a["frases"]]
    return [x for x in f if x[1]]


class Rueda:
    def __init__(self):
        self.ultima, self.desde, self.vistas, self.sin_puesto = None, 0.0, [], 9

    def toca(self, lista, grupos, segundos, saltar=False):
        lista = [x for x in lista if grupos.get(x[0], True)]
        if not lista:
            self.ultima = None
            return None
        def clave(x):  # la misma frase con otra cifra cuenta como la misma
            return x[0] + "".join(c for c in x[1] if not c.isdigit() and c not in ".,")
        actual = next((x for x in lista if self.ultima and clave(x) == self.ultima), None)
        if actual and not saltar and time.monotonic() - self.desde < segundos:
            return actual
        mio = next((x for x in lista if x[0] == "organizacion"), None)
        if mio and self.sin_puesto >= 2 and (not actual or actual[0] != "organizacion"):  # tu organización sale una de cada tres
            self.ultima, self.desde, self.sin_puesto = clave(mio), time.monotonic(), 0
            return mio
        self.sin_puesto += 1
        lista = [x for x in lista if x is not mio] or lista
        nuevas = [x for x in lista if clave(x) not in self.vistas]
        if not nuevas:
            self.vistas = [self.ultima] if self.ultima and len(lista) > 1 else []
            nuevas = [x for x in lista if clave(x) not in self.vistas]
        otro = [x for x in nuevas if not actual or x[0] != actual[0]] or nuevas
        x = otro[0]
        self.ultima, self.desde = clave(x), time.monotonic()
        self.vistas.append(self.ultima)
        return x
