# -*- coding: utf-8 -*-
"""Lee la última partida guardada de GTA VI y saca todas las estadísticas. SOLO LECTURA: nunca escribe en la partida.

Usa los lectores de Save Garage (GPL-3.0), en motor/partida.
"""
import ctypes
import ctypes.util
import glob
import hashlib
import json
import os
import struct
import sys
import time
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "motor" / "partida"))

import featurelib as fl  # noqa: E402
import missions  # noqa: E402
import statnames as sn  # noqa: E402
import checklist  # noqa: E402
import xboxsave as xs  # noqa: E402

TODO, JASON, LUCIA = "story000", "charjason", "charlucia"
H = 3.6e6

OBJETIVOS = {
    "STORY COMPLETION": "Historia", "OPTIONAL TASKS COMPLETED": "Tareas opcionales", "GANG OPERATIONS CLEARED": "Operaciones de bandas",
    "BANK JOBS FULLY COMPLETED": "Bancos completados", "PAYDAY LOAN JOBS FULLY COMPLETED": "Casas de préstamos",
    "SMASH 'N' GRABS FULLY COMPLETED": "Joyerías y casas de empeño", "STICK UPS FULLY COMPLETED": "Atracos a tiendas",
    "NARCOTICS FENCED": "Droga vendida", "JEWELRY FENCED": "Joyas vendidas", "MARKED BILLS FENCED": "Billetes marcados vendidos",
    "VAULTS HIT": "Cámaras acorazadas", "VEHICLES FENCED": "Vehículos vendidos", "KENTON SETS COMPLETED": "Colecciones de Kenton",
    "COLLECTIBLE CARD SETS FOUND": "Colecciones de cromos", "WAiNK LOCATIONS SCANNED": "Lugares WAiNK",
    "UNDERWATER DISCOVERIES FOUND": "Hallazgos submarinos", "MAGAZINES, BOOKS & COMICS FOUND": "Revistas, libros y cómics",
    "MEDITATION SPOTS COMPLETED": "Lugares de meditación", "DISCOVERED STYLES": "Estilos descubiertos", "UNIQUE RACES WON": "Carreras ganadas",
    "RACE CHALLENGE GOLD MEDALS": "Oros en desafíos de carreras", "SHOOTING RANGE GOLD MEDALS": "Oros en el campo de tiro",
    "VIDEO GAMES PLAYED": "Videojuegos jugados", "POOL OPPONENTS DEFEATED": "Rivales de billar", "MINI GOLF LOCATIONS PLAYED": "Minigolfs",
    "BASKETBALL HOOPS": "Canastas de baloncesto", "DRONE TIME TRIALS COMPLETED": "Contrarrelojes con dron", "STUNTS COMPLETED": "Acrobacias",
    "CHALLENGES COMPLETED": "Desafíos", "BRET'S TARGET DECKS": "Barajas de Bret", "BASE MODEL VEHICLES": "Vehículos descubiertos",
    "STANDARD ISSUE WEAPONS": "Armas descubiertas", "ANIMALS": "Animales",
}
SECCIONES = {"STORY & TASKS": "Historia y delitos", "EXPLORATION & ACTIVITIES": "Exploración y actividades", "DISCOVERY": "Descubrimientos"}
EN_DOLARES = ("NARCOTICS FENCED", "JEWELRY FENCED", "MARKED BILLS FENCED", "VEHICLES FENCED")


# ---- descifrado (AES-256-CTR) ----------------------------------------------------------------------------------------
def _libcrypto():
    if sys.platform == "win32":
        for d in (Path(sys.executable).resolve().parent, AQUI / "python"):
            p = d / "libcrypto-3.dll"
            if p.is_file():
                return ctypes.CDLL(str(p))
        raise OSError("falta libcrypto-3.dll")
    return ctypes.CDLL(ctypes.util.find_library("crypto") or "libcrypto.so.3")


def _aes_ctr_openssl(clave, contador, datos):
    c = _libcrypto()
    c.EVP_CIPHER_CTX_new.restype = ctypes.c_void_p
    c.EVP_aes_256_ctr.restype = ctypes.c_void_p
    c.EVP_CIPHER_CTX_free.argtypes = [ctypes.c_void_p]
    c.EVP_EncryptInit_ex.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
    c.EVP_EncryptUpdate.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_int), ctypes.c_char_p, ctypes.c_int]
    x = c.EVP_CIPHER_CTX_new()
    try:
        if c.EVP_EncryptInit_ex(x, c.EVP_aes_256_ctr(), None, bytes(clave), bytes(contador)) != 1:
            raise OSError("AES")
        sale, n = ctypes.create_string_buffer(len(datos) + 32), ctypes.c_int(0)
        if c.EVP_EncryptUpdate(x, sale, ctypes.byref(n), bytes(datos), len(datos)) != 1 or n.value != len(datos):
            raise OSError("AES")
        return sale.raw[: n.value]
    finally:
        c.EVP_CIPHER_CTX_free(x)


def _aes_ctr_puro(clave, contador, datos):
    """El mismo AES sin librerías, por si faltara la de Windows. Más lento, igual resultado."""
    p, s = [0] * 256, [0] * 256
    a = b = 1
    while True:
        a = a ^ ((a << 1) & 255) ^ (0x1B if a & 128 else 0)
        b ^= b << 1; b ^= b << 2; b ^= b << 4; b &= 255
        if b & 128:
            b ^= 9
        q = b ^ (((b << 1) | (b >> 7)) & 255) ^ (((b << 2) | (b >> 6)) & 255) ^ (((b << 3) | (b >> 5)) & 255) ^ (((b << 4) | (b >> 4)) & 255)
        s[a] = q ^ 0x63
        if a == 1:
            break
    s[0] = 0x63
    x2 = lambda v: ((v << 1) & 255) ^ (0x1B if v & 128 else 0)
    T0 = [(x2(v) << 24) | (v << 16) | (v << 8) | (x2(v) ^ v) for v in s]
    T = [T0] + [[((v >> r) | (v << (32 - r))) & 0xFFFFFFFF for v in T0] for r in (8, 16, 24)]
    T1, T2, T3 = T[1:]
    w = list(struct.unpack(">8I", bytes(clave)))
    rc = 1
    for i in range(8, 60):
        t = w[i - 1]
        if i % 8 == 0:
            t = ((t << 8) | (t >> 24)) & 0xFFFFFFFF
        if i % 4 == 0:
            t = (s[t >> 24] << 24) | (s[(t >> 16) & 255] << 16) | (s[(t >> 8) & 255] << 8) | s[t & 255]
        if i % 8 == 0:
            t ^= rc << 24
            rc = x2(rc)
        w.append(w[i - 8] ^ t)
    n = int.from_bytes(bytes(contador), "big")
    flujo = bytearray()
    for _ in range((len(datos) + 15) // 16):
        a, b, c, d = struct.unpack(">4I", (n & ((1 << 128) - 1)).to_bytes(16, "big"))
        n += 1
        a ^= w[0]; b ^= w[1]; c ^= w[2]; d ^= w[3]
        for k in range(4, 56, 4):
            a, b, c, d = (
                T0[a >> 24] ^ T1[(b >> 16) & 255] ^ T2[(c >> 8) & 255] ^ T3[d & 255] ^ w[k],
                T0[b >> 24] ^ T1[(c >> 16) & 255] ^ T2[(d >> 8) & 255] ^ T3[a & 255] ^ w[k + 1],
                T0[c >> 24] ^ T1[(d >> 16) & 255] ^ T2[(a >> 8) & 255] ^ T3[b & 255] ^ w[k + 2],
                T0[d >> 24] ^ T1[(a >> 16) & 255] ^ T2[(b >> 8) & 255] ^ T3[c & 255] ^ w[k + 3],
            )
        f = lambda p, q, r, t, k: ((s[p >> 24] << 24) | (s[(q >> 16) & 255] << 16) | (s[(r >> 8) & 255] << 8) | s[t & 255]) ^ w[k]
        flujo += struct.pack(">4I", f(a, b, c, d, 56), f(b, c, d, a, 57), f(c, d, a, b, 58), f(d, a, b, c, 59))
    m = len(datos)
    return (int.from_bytes(bytes(datos), "big") ^ int.from_bytes(bytes(flujo[:m]), "big")).to_bytes(m, "big")


def _ctr(claves, datos):
    try:
        return _aes_ctr_openssl(claves.key, claves.counter, datos)
    except Exception:  # si la librería de Windows falla por lo que sea, se hace sin ella
        return _aes_ctr_puro(claves.key, claves.counter, datos)


xs.ctr_crypt = _ctr
_CLAVES = None


CLAVES_URL = "https://raw.githubusercontent.com/alfizari/GTA-6-Save-decrypt/ea3b8f4b83cd50c49c253016258994c5e912d7a9/gta6_save_tool.py"
CLAVES_SHA = "c3d68ab1112b276d2bb91ceab80ad757e29e5216860b111b9e23ed3574605be4"


def _claves():
    global _CLAVES
    if _CLAVES is None:
        for f in (AQUI / "datos" / "claves.json", AQUI / "motor" / "claves.json"):
            if f.is_file():
                _CLAVES = xs.parse_keys(f.read_bytes())
                return _CLAVES
        raise RuntimeError("faltan las claves de lectura: abre Instalar.cmd con internet")
    return _CLAVES


def hay_claves():
    try:
        return bool(_claves())
    except Exception:
        return False


def bajar_claves(datos=None):
    """La partida va cifrada por el juego. Este programa no trae las claves: las toma, como texto y sin ejecutarlo, de un
    archivo público de GitHub, y solo si es exactamente ese archivo. Se guardan en datos/claves.json."""
    if datos is None:
        with urllib.request.urlopen(CLAVES_URL, timeout=30) as r:
            datos = r.read(262144)
    if hashlib.sha256(datos).hexdigest() != CLAVES_SHA:
        raise RuntimeError("el archivo de claves no es el esperado")
    claves = xs.parse_keys(datos)
    (AQUI / "datos").mkdir(exist_ok=True)
    (AQUI / "datos" / "claves.json").write_text(xs.keys_json(claves), encoding="utf-8")
    return True


# ---- buscar la partida -----------------------------------------------------------------------------------------------
def carpetas():
    """Donde guardan la partida los programas que abren el juego en PC."""
    fuera = []
    for v in ("APPDATA", "LOCALAPPDATA"):
        b = os.environ.get(v)
        if b:
            fuera += [Path(b) / n / "data" for n in ("app.skuza.vodka", "larp", "clancy", "Kelvaroq", "Coroq", "app.tequila.launcher", "app.polka.launcher", "warp-hustler", "Hustler", "Suspect")]
    return [f for f in fuera if f.is_dir()]


def ultima(datos=None):
    """(ruta, fecha) de la partida más reciente, contando los autoguardados. None si no hay."""
    mejor = None
    for d in datos or carpetas():
        for r in glob.glob(str(Path(d) / "*" / "saves" / "*" / "*" / "SARC*" / "v*" / "0")):
            try:
                st = os.stat(r)
            except OSError:
                continue
            if st.st_size >= 0x170 and (mejor is None or st.st_mtime > mejor[1]):
                mejor = (r, st.st_mtime)
    return mejor


# ---- estadísticas ----------------------------------------------------------------------------------------------------
_N = {fl.h(n): n for n in sn.BASE_NAMES}
if isinstance(sn.INFERRED_BASE, dict):
    _N.update({(k if isinstance(k, int) else fl.h(k)): v for k, v in sn.INFERRED_BASE.items()})
_Q = {fl.h(n): n for n in sn.QUALIFIER_NAMES}
_O = {fl.h(n): n for n in sn.OWNER_NAMES}
_TIPOS = {"pistol": "Pistola", "revolver": "Revólver", "smg": "Subfusil", "autorifle": "Fusil automático", "tacrifle": "Fusil semiautomático",
          "shotgun": "Escopeta", "sniper": "Francotirador", "melee": "Cuerpo a cuerpo", "thrown": "Arrojadiza", "launched": "Lanzador"}
_ARMAS = {"weaponspec_melee_hammer_default": "Martillo", "weaponspec_melee_bat_default": "Bate de béisbol", "weaponspec_melee_knife_default": "Cuchillo de caza",
          "weaponspec_melee_knuckle_default": "Puño americano", "weaponspec_melee_poolcue_default": "Taco de billar", "weaponspec_thrown_bomb_default": "Bomba lapa",
          "weaponspec_thrown_flashbang_default": "Granada cegadora", "weaponspec_thrown_molotov_default": "Molotov",
          "weaponspec_launched_speargun_default": "Arpón Arras Bullhead", "weaponspec_launched_rpg_default": "Lanzacohetes H-AT"}
_COCHES = {"digger": "Excavadora Digger", "lurepredator": "Lure Predator", "mobilityscooter": "Scooter de movilidad"}


def _bonito(s):
    return " ".join(w.capitalize() if (len(w) > 3 or w == "VOM") and w.isalpha() and w.isupper() else w for w in s.split())


def _r(x, n=1):
    x = round(float(x), n)
    return int(x) if n == 0 else x


def calcular(jsav):
    """Todas las estadísticas de una partida ya descifrada."""
    s = fl.Save(jsav)
    st = fl.Stats(s.text(fl.STATS))
    v = {}
    for (b, q, o), (g, r) in st.where.items():
        v[(_N.get(b, b), "" if q == 0 else _Q.get(q, q), _O.get(o, o))] = st.groups[g]["value"][r]
    G = lambda b, q="", o=TODO: v.get((b, q, o)) or 0
    E = lambda q: G("lifetimemoneyearned", q)
    S = lambda q: G("lifetimemoneyspent", q)
    chk = checklist.read(jsav)
    mis = missions.read(jsav)["missions"]
    partes = checklist._part_readers()
    try:
        comp = partes["compendium"](jsav)["types"]
    except Exception:
        comp = []
    try:
        bandas = partes["gangs"](jsav)
    except Exception:
        bandas = {"gangs": [], "locations": []}
    linea = {l["label"]: l for l in chk["lines"]}
    ll = lambda k, c="shown": (linea.get(k) or {}).get(c) or 0

    objetivos, visto = [], False
    for l in chk["lines"]:
        if l["label"].startswith("COCAINE"):
            if visto:
                continue
            visto, nombre = True, "Flamencos de cocaína o listas de música"
        else:
            nombre = OBJETIVOS.get(l["label"], l["label"].capitalize())
        objetivos.append({"seccion": SECCIONES.get(l["section"], l["section"]), "nombre": nombre,
                          "llevas": None if l["of"] is None else int(float(l["shown"])), "de": None if l["of"] is None else int(float(l["of"])),
                          "pct": _r(l["percent"] or 0), "dolares": l["label"] in EN_DOLARES})

    total_ms = G("totalplayingtimems")
    pers = lambda b, q="", div=1, n=0: {"total": _r(G(b, q) / div, n), "jason": _r(G(b, q, JASON) / div, n), "lucia": _r(G(b, q, LUCIA) / div, n)}
    gastos = [("Mejoras de vehículos", S("vehiclemods")), ("Matrículas y registro", S("vehicleregistration")), ("Reparar y recuperar vehículos", S("vehiclemaintenance")),
              ("Garajes", S("properties")), ("Tatuajes", S("tattoos")), ("Ropa", S("clothes")), ("Armas, mejoras y munición", S("weaponsmods") + S("weapons") + S("ammo") + S("armor")),
              ("Taxis y varios", S("misc")), ("Ocio", S("activities") + S("parachute")), ("Piercings, pelo y uñas", S("piercings") + S("hair") + S("makeup") + S("nails")),
              ("Comida y bebida", S("fooddrinksnacks")), ("Compra de vehículos", S("vehiclepurchases"))]
    ingresos = [("Vendido a peristas", E("soldfence")), ("Misiones y tareas", E("tasks")), ("Recogido en cajas y por el suelo", E("pickups")), ("Atracos", E("robberies")),
                ("Tesoros de Kenton", E("soldcollectibles")), ("Intereses del banco", E("interest"))]
    ingresos.append(("Sin origen apuntado", max(0, E("") - sum(x for _, x in ingresos))))
    ventas = [("Joyas", E("soldjewelry")), ("Vehículos", E("soldvehicles")), ("Droga", E("solddrugs")), ("Billetes marcados", E("soldcash"))]
    orden = lambda l: [{"nombre": k, "valor": int(x)} for k, x in sorted(l, key=lambda z: -z[1]) if x]

    pie, tierra, agua, aire = G("time", "travelledfoot"), G("time", "landcraft"), G("time", "watercraft"), G("time", "aircraft")
    nombres = dict(_ARMAS)
    coches = dict(_COCHES)
    for i, d in ((2, nombres), (1, coches)):
        if len(comp) > i:
            d.update({e["name"]: _bonito(e["label"]) for e in comp[i]["entries"] if e.get("name") and e.get("label") and e["name"] not in d})
    NOMBRES_ARMAS.update({fl.h(q): nom for q, nom in nombres.items()})
    armas = []
    for q, nom in nombres.items():
        k, inc, sh, held = G("kills", q), G("incapacitations", q), G("shots", q), G("heldduration", q)
        if k or inc or sh or held:
            t = q.split("_")
            armas.append({"nombre": nom, "tipo": _TIPOS.get(t[1] if len(t) > 1 else "", ""), "bajas": k + inc, "muertos": k, "cabeza": G("headshots", q), "disparos": sh,
                          "precision": _r(G("accuracy", q)) if sh else None, "lejos": _r(G("furthestkill", q)), "minutos": _r(held / 6e4)})
    armas.sort(key=lambda a: (-a["bajas"], -a["disparos"]))
    veh = []
    for q in {q for (b, q, o), x in v.items() if isinstance(q, str) and q.endswith("_base_spec") and b in ("dist", "fastestspeed", "stolen") and x}:
        veh.append({"nombre": coches.get(q[:-10], q[:-10].capitalize()), "km": _r(G("dist", q) / 1000), "minutos": _r(G("timetraveling", q) / 6e4, 0), "vmax": _r(G("fastestspeed", q), 0),
                    "robado": G("stolen", q), "mejoras": G("spendvehiclemods", q)})
    veh.sort(key=lambda a: (-a["km"], a["nombre"]))
    cap = [{"capitulo": c, "hechas": sum(bool(m["done"]) for m in mis if m["chapter"] == c and not m["optional"]),
            "total": sum(1 for m in mis if m["chapter"] == c and not m["optional"])} for c in range(1, 6)]
    actual = next((c["capitulo"] for c in cap if c["hechas"] < c["total"]), 5)

    K = lambda b, q="", div=1, n=0: _r(G(b, q) / div, n)
    curios = [(a, b, c, u) for a, b, c, u in [
        ("Al volante", "Caballito más largo", K("longestdist", "wheelie", n=1), "m"), ("Al volante", "A una rueda en total", K("totaldist", "wheelie", 1000, 2), "km"),
        ("Al volante", "Ventanillas rotas", K("windowsbroken"), ""), ("Al volante", "Ruedas reventadas a tiros", K("tirespoppedbygunshot"), ""),
        ("Al volante", "Veces que se ha bajado de un vehículo", K("exitedvehicles"), ""), ("Al volante", "Viajes en RydeMe", K("numpurchased", "rydeme"), ""),
        ("Al volante", "Veces en el taller de pintura", K("paynsprayed"), ""), ("Al volante", "Vehículos destrozados", K("destroyed", "landcraft") + K("destroyed", "aircraft") + K("destroyed", "watercraft"), ""),
        ("Al volante", "Accidentes graves", G("largeaccidents"), ""),
        ("A pie", "Tiempo caminando", K("time", "walking", H, 1), "h"), ("A pie", "Tiempo en sigilo", K("time", "stealth", 6e4), "min"), ("A pie", "Nadando y buceando", K("timeinwater", "", 6e4), "min"),
        ("A pie", "Caídas sobrevividas", K("survivedfreefalls"), ""), ("A pie", "Caída más alta sobrevivida", K("longestsurvivedfreefall", n=1), "m"), ("A pie", "Tiempo bailando", K("time", "dancing", 6e4, 1), "min"),
        ("Delincuente", "Objetos saqueados", K("looted", "objects"), ""), ("Delincuente", "Personas registradas", K("looted", "humans"), ""), ("Delincuente", "Cajas fuertes abiertas", K("robbedsafes"), ""),
        ("Delincuente", "Vitrinas vaciadas", K("robbedcabinets"), ""), ("Delincuente", "Cajas registradoras", K("robbedtills"), ""), ("Delincuente", "Veces con la máscara puesta", K("numtimesused", "masks"), ""),
        ("Delincuente", "Cámaras de seguridad rotas", K("destroyed", "cctv"), ""), ("Delincuente", "Coches puenteados", K("hotwired", "vehicle"), ""), ("Delincuente", "Robos a conductores", K("carjackings"), ""),
        ("Combate", "Concentración activada", K("specialabilityactivenum"), "veces"), ("Combate", "Recargas", K("timesreloaded"), ""), ("Combate", "Granadas y arrojadizas", K("throws"), ""),
        ("Combate", "Mejor racha de muertes", K("streakbest", "kills"), ""), ("Combate", "Muertes de un solo disparo", K("kills", "oneshot"), ""), ("Combate", "Impactos recibidos", K("hitsreceived"), ""),
        ("Vida diaria", "Entrenamientos en el gimnasio", K("numworkoutscompleted"), ""), ("Vida diaria", "Tiempo entrenando", K("totaltime", "exercising", 6e4), "min"),
        ("Vida diaria", "Comidas y bebidas", K("numconsumed", "food") + K("numconsumed", "drink"), ""), ("Vida diaria", "Copas de alcohol", K("numconsumed", "alcoholicdrink"), ""),
        ("Vida diaria", "Peces pescados", K("totalcaught", "fish"), ""), ("Vida diaria", "Usos del detector de metales", K("numtimesused", "metaldetector"), ""),
        ("Vida diaria", "Gatos acariciados", K("praised", "discoverable_name_group_cat"), ""), ("Vida diaria", "Ataques de tiburón tigre", K("attackedby", "discoverable_name_shark_tiger"), ""),
        ("Jason y Lucia", "Tiempo de la mano", K("totalplayingtimems", "partnerhandholding", 6e4, 1), "min"), ("Jason y Lucia", "Tiempo juntos", _r(G("totalplayingtimems", "", "withpartner") / H), "h"),
        ("Jason y Lucia", "Buenas palabras", K("numpositivetemperamentevents"), ""), ("Jason y Lucia", "Provocaciones", K("numnegativetemperamentevents"), ""),
        ("Jason y Lucia", "Días pasados en Leonida", K("totalplayinggametimesec", "", 86400, 1), "días"), ("Jason y Lucia", "Sesión más larga sin parar", K("longestplayingtimems", "", H, 1), "h"),
    ]]
    return {
        "total": _r(chk["overall"]["stored"], 2), "historia": _r(ll("STORY COMPLETION", "percent"), 2), "capitulo": actual, "capitulos": cap,
        "misiones": sum(bool(m["done"]) for m in mis), "bandas": ll("GANG OPERATIONS CLEARED"), "bandas_de": ll("GANG OPERATIONS CLEARED", "of"), "objetivos": objetivos,
        "completos": sum(1 for o in objetivos if o["pct"] >= 100),
        "horas": pers("totalplayingtimems", "", H, 1), "km": _r(G("dist", "travelled") / 1000), "km_vehiculo": pers("dist", "invehicle", 1000, 1), "horas_volante": pers("time", "invehicle", H, 1),
        "dinero": {"jason": int(G("moneyownednow", "", JASON)), "lucia": int(G("moneyownednow", "", LUCIA)), "banco": int(G("moneyownednowsavings", "", JASON)),
                   "ganado": int(E("")), "gastado": int(sum(x for _, x in gastos)), "perdido": int(G("lifetimemoneylost", "wasted")),
                   "ingresos": orden(ingresos), "gastos": orden(gastos), "ventas": orden(ventas)},
        "combate": {"muertos": pers("kills", "human"), "noqueados": pers("knockouts", "human"), "fuera": pers("killsorknockouts", "human"), "policias": pers("killsorknockouts", "cop"),
                    "animales": G("kills", "animal"), "cabeza": pers("headshots"), "disparos": pers("shots"), "precision": pers("weaponaccuracy", n=1), "muertes": pers("deaths"),
                    "horas": _r(G("timeincombat") / H), "minutos_apuntando": _r(G("timeaimingdownsights") / 6e4, 0),
                    "como": [{"nombre": t, "valor": G("kills", q)} for q, t in (("gun", "Con arma de fuego"), ("frombehind", "Por la espalda"), ("closerange", "De cerca"), ("fromhip", "Desde la cadera"),
                                                                              ("oneshot", "De un solo tiro"), ("unaware", "Sin que te vieran"), ("runover", "Atropello"), ("explosion", "Explosión"))]},
        "policia": {"buscado": pers("reachedwantedlevel", "any"), "escapado": pers("evadedwantedlevel", "any"), "horas": _r(G("timeinwantedlevel", "any") / H),
                    "niveles": [{"nivel": n, "veces": G("reachedwantedlevel", "level%d" % n), "minutos": _r(G("timeinwantedlevel", "level%d" % n) / 6e4)} for n in range(1, 7)]},
        "robos": {"vehiculos": pers("stolen", "vehicle"), "tiendas": pers("robbed", "shop"), "botin": int(G("robbedcashvalue")), "botin_bandas": int(G("valuestolen", "allgangs")),
                  "sitios": [{"nombre": t, "atracos": G("robbed", q), "botin": int(G("robbedcashvalue", q))} for q, t in (
                      ("jewelrystorerobberylocations", "Joyerías"), ("pawnstorerobberylocations", "Casas de empeño"), ("conveniencestorerobberylocations", "Tiendas 24 h"), ("clothingstorerobberylocations", "Tiendas de ropa"),
                      ("liquorstorerobberylocations", "Licorerías"), ("fastfoodjointrobberylocations", "Comida rápida"), ("barrobberylocations", "Bares"), ("paydayloanrobberylocations", "Casas de préstamos"),
                      ("delistorerobberylocations", "Delis"), ("electronicsstorerobberylocations", "Electrónica"), ("tattoorobberylocations", "Tatuajes"))]},
        "lista_bandas": [{"nombre": {"Other criminals": "Criminales sueltos"}.get(b["name"], b["name"]), "golpes": b["counters"]["cleared"], "botin": b["counters"]["goodsStolen"],
                          "bajas": b["counters"]["membersKilled"]} for b in bandas.get("gangs", []) if b.get("counters")],
        "vmax": _r(G("fastestspeed"), 0),
        "conduccion": [{"nombre": t, "km": _r(G("distdriving", q) / 1000), "horas": _r(G("timedriving", q) / H, 2), "choques": G("numbercrashes", q)} for q, t in (
            ("car", "Coche"), ("bike", "Moto"), ("plane", "Avión"), ("heli", "Helicóptero"), ("boat", "Barco"), ("bicycle", "Bici"), ("quadbike", "Quad"))],
        "tiempo": [{"nombre": k, "horas": _r(x / H)} for k, x in (("A pie", pie), ("Coche y moto", tierra), ("Barco", agua), ("Aire", aire), ("Escenas, menús y otros", max(0, total_ms - pie - tierra - agua - aire)))],
        "armas": armas, "vehiculos": veh, "curiosidades": [{"tema": a, "nombre": b, "valor": c, "unidad": u} for a, b, c, u in curios],
    }


NOMBRES_ARMAS = {}  # hash del arma -> nombre, para el dato en directo


def leer(ruta):
    """Lee un archivo de partida y devuelve sus estadísticas, con título, fecha y si es autoguardado."""
    crudo = Path(ruta).read_bytes()
    # sin repasar el sello de integridad, que es lo más lento: aquí solo se lee, y se comprueban cabecera, tamaños y datos
    jsav, h = xs.decode(crudo, _claves(), check_tag=False)
    d = calcular(jsav)
    titulo = h.title.strip()
    auto = bool(h.autosave) or titulo.startswith("(")
    if titulo.startswith("(") and ")" in titulo:
        titulo = titulo.split(")", 1)[1].strip()
    d.update({"titulo": titulo, "autoguardado": auto, "fecha": os.stat(ruta).st_mtime, "leido": time.time()})
    return d


if __name__ == "__main__":
    t0 = time.time()
    r = sys.argv[1] if len(sys.argv) > 1 else (ultima() or [None])[0]
    if not r:
        print("No encuentro ninguna partida.")
    else:
        print(json.dumps(leer(r), ensure_ascii=False, indent=1))
        print("Leído en %.2f s" % (time.time() - t0), file=sys.stderr)
