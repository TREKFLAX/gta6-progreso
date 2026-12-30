# -*- coding: utf-8 -*-
"""Las frases que van rotando en la segunda línea de Discord."""
import re
import time

GRUPOS = [
    ("principal", "Zona, capítulo y misión"), ("sesion", "Sesión actual"), ("radio", "Radio y canción"), ("mundo", "Hora y tiempo en Leonida"),
    ("progreso", "Progreso y misiones"), ("objetivos", "Objetivos, uno a uno"), ("volante", "Kilómetros y vehículos"), ("combate", "Combate y armas"),
    ("dinero", "Dinero"), ("policia", "Policía"), ("robos", "Robos y bandas"), ("curiosidades", "Curiosidades"),
]
SEGUIDAS = ("principal", "sesion", "radio", "mundo")  # salen más a menudo, porque cambian mientras juegas


def n(v, dec=0):
    """1234567.8 -> '1.234.568' (formato español)"""
    if v is None:
        return "0"
    if isinstance(v, int) or dec == 0:
        return "{:,}".format(int(round(v))).replace(",", ".")
    t = "{:,.{}f}".format(v, dec).replace(",", "_").replace(".", ",").replace("_", ".")
    return re.sub(r",0+$", "", t)


def uno(v, singular, plural):
    return "%s %s" % (n(v), singular if v == 1 else plural)


def duracion(s):
    m = int(s // 60)
    if m < 1:
        return "recién empezada"
    return "%d min" % m if m < 60 else ("%d h" % (m // 60) if m % 60 == 0 else "%d h %d min" % (m // 60, m % 60))


def hechas(est, live, ses, base, original, cancion, clima):
    """Lista de (grupo, texto). Solo entran las que tienen algo que contar."""
    t = []
    a = lambda g, x: t.append((g, x)) if x else None
    if original:
        a("principal", original)
    if ses and ses.get("segundos", 0) >= 60:
        km = (ses.get("km_vehiculo") or 0) + (ses.get("km_pie") or 0)
        a("sesion", "Sesión: %s%s" % (duracion(ses["segundos"]), " • %s km" % n(km, 1) if km >= 0.1 else ""))
        if ses.get("vmax", 0) >= 60:
            a("sesion", "Sesión: máxima de %s km/h" % n(ses["vmax"]))
        if ses.get("vmax_aire", 0) >= 60:
            a("sesion", "Sesión: ha volado a %s km/h" % n(ses["vmax_aire"]))
        x = [uno(ses[k], s, p) for k, s, p in (("busquedas", "vez buscado", "veces buscado"), ("muertes", "muerte", "muertes"), ("arrestos", "arresto", "arrestos")) if ses.get(k)]
        a("sesion", "Sesión: " + " • ".join(x) if x else "")
        a("sesion", "Sesión: ha cogido %s" % uno(ses["vehiculos"], "vehículo", "vehículos") if ses.get("vehiculos", 0) >= 2 else "")
    if est and base:
        x = []
        d = round(est["total"] - base["total"], 2)
        if d > 0:
            x.append("+%s %%" % n(d, 2))
        if est["misiones"] > base["misiones"]:
            x.append(uno(est["misiones"] - base["misiones"], "misión", "misiones"))
        g = est["dinero"]["ganado"] - base["ganado"]
        if g > 0:
            x.append("+%s $" % n(g))
        a("sesion", "Avance de la sesión: " + " • ".join(x) if x else "")
        b = est["combate"]["fuera"]["total"] - base["bajas"]
        a("sesion", "Sesión: %s fuera de combate" % n(b) if b > 0 else "")
    if cancion:
        a("radio", cancion)
    if live and live.get("online") and not live.get("loading"):
        a("mundo", "%02d:%02d en Leonida%s" % (live.get("clock_h", 0), live.get("clock_m", 0), " • " + clima if clima else ""))
        if live.get("arma_nombre") and not live.get("in_vehicle"):
            a("mundo", "Lleva en la mano: " + live["arma_nombre"])
    if not est:
        return t

    cap = next((c for c in est["capitulos"] if c["capitulo"] == est["capitulo"]), None)
    a("progreso", "%s %% completado • Historia %s %%" % (n(est["total"], 2), n(est["historia"], 1)))
    a("progreso", "%s • Cap. %d: %d de %d" % (uno(est["misiones"], "misión", "misiones"), cap["capitulo"], cap["hechas"], cap["total"]) if cap else "")
    a("progreso", "%s objetivos de %s al 100 %%" % (n(est["completos"]), n(len(est["objetivos"]))) if est["completos"] else "")
    a("progreso", "%s h jugadas • Jason %s, Lucia %s" % (n(est["horas"]["total"], 1), n(est["horas"]["jason"], 1), n(est["horas"]["lucia"], 1)))
    for o in est["objetivos"]:
        if o["llevas"] and o["de"]:
            d = " $" if o["dolares"] else ""
            a("objetivos", "%s: %s%s" % (o["nombre"], n(o["llevas"]) + d, " de " + n(o["de"]) + d if o["pct"] < 100 else " (100 %)"))

    v = est["vehiculos"]
    a("volante", "%s km recorridos • Máx. %s km/h" % (n(est["km"]), n(est["vmax"])))
    a("volante", "Su favorito: %s, %s km" % (v[0]["nombre"], n(v[0]["km"])) if v else "")
    for c in est["conduccion"]:
        a("volante", "En %s: %s km" % (c["nombre"].lower(), n(c["km"])) if c["km"] >= 10 and c["nombre"] != "Coche" else "")
    ch = sum(c["choques"] for c in est["conduccion"])
    a("volante", "%s al volante en %s h" % (uno(ch, "choque", "choques"), n(est["horas_volante"]["total"], 1)) if ch else "")

    k = est["combate"]
    a("combate", "%s fuera de combate • %s a la cabeza" % (n(k["fuera"]["total"]), n(k["cabeza"]["total"])) if k["fuera"]["total"] else "")
    a("combate", "%s disparos • %s %% de acierto" % (n(k["disparos"]["total"]), n(k["precision"]["total"], 1)) if k["disparos"]["total"] else "")
    a("combate", "Ha caído %s" % uno(k["muertes"]["total"], "vez", "veces") + " en toda la partida" if k["muertes"]["total"] else "Todavía no ha caído ni una vez")
    for i, w in enumerate(est["armas"][:3]):
        a("combate", "%s: %s, %s" % (("Arma favorita", "Segunda arma", "Tercera arma")[i], w["nombre"], uno(w["bajas"], "baja", "bajas")) if w["bajas"] else "")

    d = est["dinero"]
    a("dinero", "Tiene %s $ entre Jason y Lucia" % n(d["jason"] + d["lucia"]))
    a("dinero", "Ha ganado %s $ en total" % n(d["ganado"]))
    a("dinero", "Ha gastado %s $" % n(d["gastado"]))
    if d["gastos"]:
        a("dinero", "En lo que más gasta: %s, %s $" % (d["gastos"][0]["nombre"].lower(), n(d["gastos"][0]["valor"])))
    if d["ventas"]:
        a("dinero", "Lo que más vende: %s, %s $" % (d["ventas"][0]["nombre"].lower(), n(d["ventas"][0]["valor"])))

    p = est["policia"]
    a("policia", "%s buscado • %s" % (uno(p["buscado"]["total"], "vez", "veces"), uno(p["escapado"]["total"], "huida", "huidas")) if p["buscado"]["total"] else "")
    a("policia", "%s h con la policía detrás" % n(p["horas"], 1) if p["horas"] >= 0.1 else "")
    top = [x for x in p["niveles"] if x["veces"]]
    a("policia", "Máximo: %s, %s" % ("★" * top[-1]["nivel"], uno(top[-1]["veces"], "vez", "veces")) if top else "")
    a("policia", "%s fuera de combate" % uno(k["policias"]["total"], "policía", "policías") if k["policias"]["total"] else "")

    r = est["robos"]
    a("robos", "%s" % uno(r["vehiculos"]["total"], "vehículo robado", "vehículos robados") if r["vehiculos"]["total"] else "")
    a("robos", "%s a locales • %s $" % (uno(r["tiendas"]["total"], "atraco", "atracos"), n(r["botin"])) if r["tiendas"]["total"] else "")
    a("robos", "Ha quitado %s $ a las bandas" % n(r["botin_bandas"]) if r["botin_bandas"] else "")
    b = sorted((x for x in est["lista_bandas"] if x["golpes"]), key=lambda x: -x["golpes"])
    a("robos", "Banda más golpeada: %s, %s" % (b[0]["nombre"], uno(b[0]["golpes"], "golpe", "golpes")) if b else "")

    for c in est["curiosidades"]:
        if c["valor"]:
            a("curiosidades", "%s: %s%s" % (c["nombre"], n(c["valor"], 1), " " + c["unidad"] if c["unidad"] else ""))
    return t


class Rueda:
    """Reparte las tarjetas: una de lo que pasa ahora y una estadística, por turnos, sin repetir hasta dar la vuelta."""

    def __init__(self):
        self.i_ahora = self.i_grupo = 0
        self.pos = {}
        self.turno = 0
        self.actual = None
        self.desde = 0.0

    def siguiente(self, lista, grupos, modo):
        por = {}
        for g, x in lista:
            if grupos.get(g, True):
                por.setdefault(g, []).append(x)
        if modo == "directo":
            por = {g: x for g, x in por.items() if g in SEGUIDAS}
        elif modo == "estadisticas":
            por = {g: x for g, x in por.items() if g not in ("principal", "radio", "mundo")}
        ahora = [g for g in SEGUIDAS if g in por]
        resto = [g for g, _ in GRUPOS if g in por and g not in SEGUIDAS]
        self.turno += 1
        if ahora and (not resto or self.turno % 2 == 1):
            g = ahora[self.i_ahora % len(ahora)]
            self.i_ahora += 1
        elif resto:
            g = resto[self.i_grupo % len(resto)]
            self.i_grupo += 1
        else:
            return None
        i = self.pos.get(g, 0)
        self.pos[g] = i + 1
        return (g, por[g][i % len(por[g])])

    def texto(self, lista, grupos, modo, segundos, forzar=False):
        ahora = time.monotonic()
        if self.actual and not forzar and ahora - self.desde < segundos and grupos.get(self.actual[0], True):
            if self.actual[0] == "principal":  # la zona y la misión se ponen al día sin esperar al cambio
                nuevo = next((x for g, x in lista if g == "principal"), None)
                if nuevo:
                    self.actual = ("principal", nuevo)
            return self.actual
        self.actual, self.desde = self.siguiente(lista, grupos, modo), ahora
        return self.actual
