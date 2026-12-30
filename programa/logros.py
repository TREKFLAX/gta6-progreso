# -*- coding: utf-8 -*-
"""Logros propios, calculados con tus sesiones. No son de GTAHUB."""
import time
from datetime import timedelta

from frases import por_dia

HORAS = [(5, "Recién llegado"), (10, "Ya te conocen"), (25, "Vecino de Los Santos"), (50, "Cara conocida"), (100, "De toda la vida"), (250, "Parte del mapa"), (500, "Leyenda de la ciudad")]
LARGA = [(2, "Sesión de verdad"), (4, "Turno completo"), (6, "Turno doble")]
RACHA = [(3, "Tres seguidos"), (7, "La semana entera"), (14, "Dos semanas sin fallar"), (30, "Un mes sin fallar")]
SEMANA = [(10, "Semana fuerte"), (20, "Media jornada"), (40, "Jornada completa")]
DIAS = [(10, "Diez días de rol"), (30, "Treinta días de rol"), (100, "Cien días de rol")]


def _fila(grupo, icono, nombre, pide, meta, llevas, cuando, unidad):
    return {"grupo": grupo, "icono": icono, "nombre": nombre, "pide": pide, "meta": meta, "llevas": round(min(llevas, meta), 2), "hecho": cuando, "unidad": unidad}


def calcular(ses):
    r, total, hitos = [], 0.0, {}
    larga, t_larga, noche = 0.0, {}, None
    for s in ses:
        d = s["fin"] - s["inicio"]
        for h, _ in HORAS:
            if h not in hitos and total + d >= h * 3600:
                hitos[h] = s["inicio"] + h * 3600 - total
        total += d
        larga = max(larga, d)
        for h, _ in LARGA:
            if h not in t_larga and d >= h * 3600:
                t_larga[h] = s["inicio"] + h * 3600
        if noche is None:
            a = s["inicio"]
            while a < s["fin"]:
                if 3 <= time.localtime(a).tm_hour < 6:
                    noche = a
                    break
                a = a - a % 3600 + 3600
    dias = por_dia(ses)
    orden = sorted(dias)
    racha = mejor = 0
    t_racha, antes = {}, None
    for d in orden:
        racha = racha + 1 if antes and d - antes == timedelta(days=1) else 1
        mejor, antes = max(mejor, racha), d
        for n, _ in RACHA:
            if racha >= n:
                t_racha.setdefault(n, time.mktime(d.timetuple()))
    sem, t_sem = {}, {}
    for d in orden:
        k = d - timedelta(days=d.weekday())
        sem[k] = sem.get(k, 0) + dias[d]
        for h, _ in SEMANA:
            if sem[k] >= h * 3600:
                t_sem.setdefault(h, time.mktime(d.timetuple()))
    r += [_fila("Horas de rol", "reloj", n, "%d horas en total" % h, h, total / 3600, hitos.get(h), "h") for h, n in HORAS]
    r += [_fila("Sesiones largas", "rayo", n, "%d horas sin salir" % h, h, larga / 3600, t_larga.get(h), "h") for h, n in LARGA]
    r += [_fila("Constancia", "fuego", n, "%d días seguidos" % d, d, mejor, t_racha.get(d), "días") for d, n in RACHA]
    r += [_fila("Constancia", "estrella", n, "%d días distintos" % d, d, len(orden), time.mktime(orden[d - 1].timetuple()) if len(orden) >= d else None, "días") for d, n in DIAS]
    r += [_fila("Semanas", "meta", n, "%d horas en una semana" % h, h, max(sem.values(), default=0) / 3600, t_sem.get(h), "h") for h, n in SEMANA]
    r.append(_fila("Semanas", "luna", "Búho", "Estar dentro entre las 3 y las 6", 1, 1 if noche else 0, noche, ""))
    return r


def siguiente(lista):
    """El que tienes más cerca."""
    faltan = [x for x in lista if not x["hecho"]]
    return max(faltan, key=lambda x: x["llevas"] / x["meta"]) if faltan else None


def ultimo(lista):
    hechos = [x for x in lista if x["hecho"]]
    return max(hechos, key=lambda x: x["hecho"]) if hechos else None


__all__ = ["calcular", "siguiente", "ultimo"]
