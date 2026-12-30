# -*- coding: utf-8 -*-
"""Textos de Discord en español para GTA VI Rich Presence.

Cambio local del 30/12/2026. gta6_rpc.py llama a traducir() justo antes de enviar a Discord. Lo que no se reconoce
(canciones, artistas, emisoras, misiones, marcas, nombres propios) se deja tal cual.
"""
import copy
import json
import re
import unicodedata
from pathlib import Path

PERSONAJES = {"Jason & Lucia": "Jason y Lucia", "Jason": "Jason", "Lucia": "Lucia"}

EXACTOS = {
    "Main Menu / Loading": "Menú principal / Cargando",
    "Loading Screen": "Cargando",
    "In Menu": "En pausa",
    "Switching Characters": "Cambiando de personaje",
    "Exploring Leonida": "Explorando Leonida",
    "On Foot": "A pie",
    "Boating on the Ocean": "Navegando por el mar",
    "Diving in the Ocean": "Buceando en el mar",
    "Swimming in the Ocean": "Nadando en el mar",
}

# frase en inglés: (español, preposición para la zona)
FRASES = {
    "In a Cutscene": ("Viendo una cinemática", "en"),
    "Riding as Passenger": ("De pasajero", "por"),
    "Exploring": ("Explorando", ""),
    "Driving": ("Conduciendo", "por"),
    "Riding": ("De paseo", "por"),
    "Cycling": ("En bici", "por"),
    "Flying": ("Volando", "sobre"),
    "Skydiving": ("En caída libre", "sobre"),
    "Parachuting": ("En paracaídas", "sobre"),
    "Boating": ("Navegando", "por"),
    "Diving": ("Buceando", "en"),
    "Swimming": ("Nadando", "en"),
    "Racing": ("En carrera", "por"),
    "Wasted": ("Eliminado", "en"),
    "Busted": ("Arrestado", "en"),
    "In a Shootout": ("En un tiroteo", "en"),
    "In a Fight": ("En una pelea", "en"),
    "On a Phone Call": ("Hablando por teléfono", "en"),
    "Incoming Call": ("Le están llamando", "en"),
    "On the Phone": ("Con el móvil", "en"),
    "On a Mission": ("En una misión", "en"),
    "In a Garage": ("En un garaje", "en"),
    "Customizing a Vehicle": ("Tuneando un vehículo", "en"),
    "Customizing": ("Tuneando", "en"),
    "Buying Guns": ("Comprando armas", "en"),
    "Shopping for Clothes": ("Comprando ropa", "en"),
    "Changing Clothes": ("Cambiándose de ropa", "en"),
    "Getting Nails Done": ("Haciéndose las uñas", "en"),
    "Getting a Haircut": ("Cortándose el pelo", "en"),
    "Getting a Tattoo": ("Haciéndose un tatuaje", "en"),
    "In the Gun Locker": ("En el armero", "en"),
    "At the Stash": ("En el alijo", "en"),
    "Refueling": ("Repostando", "en"),
    "Doing Yoga": ("Haciendo yoga", "en"),
    "Fishing": ("Pescando", "en"),
    "Meditating": ("Meditando", "en"),
    "Working Out": ("Entrenando", "en"),
    "Watching TV": ("Viendo la tele", "en"),
    "On the JoySystem": ("Jugando a la JoySystem", "en"),
    "Drone Racing": ("Carrera de drones", "en"),
    "Playing Basketball": ("Jugando al baloncesto", "en"),
    "Playing Football": ("Jugando al fútbol americano", "en"),
    "Playing Frisbee": ("Jugando al frisbee", "en"),
    "Playing Golf": ("Jugando al golf", "en"),
    "Playing Tennis": ("Jugando al tenis", "en"),
    "Playing Volleyball": ("Jugando al voleibol", "en"),
    "Playing Pool": ("Jugando al billar", "en"),
}
_FRASES = sorted(FRASES, key=len, reverse=True)

ZONAS = {
    "Downtown Vice City": "el centro de Vice City",
    "Atlantic Ocean": "el Atlántico",
    "Gulf of Leonida": "el golfo de Leonida",
    "Leonida Keys": "los Cayos de Leonida",
    "Leonida Straits": "el estrecho de Leonida",
    "Leonida Bay": "la bahía de Leonida",
    "Lake Leonida": "el lago Leonida",
    "Mount Kalaga": "el monte Kalaga",
}

SITIOS = {
    "Jason's House": "casa de Jason",
    "Jason's Keys House": "casa de Jason",
    "Garage": "un garaje",
    "Abandoned Garage": "un garaje abandonado",
    "Abandoned Barn": "un granero abandonado",
    "Gun Store": "la armería",
    "Clothes Store": "la tienda de ropa",
    "Formal Clothes Store": "la tienda de trajes",
    "Sports Clothes Store": "la tienda de deportes",
    "Souvenir Clothes Store": "la tienda de recuerdos",
    "Souvenir Shop": "la tienda de recuerdos",
    "Thrift Clothes Store": "la tienda de segunda mano",
    "Shoe Store": "la zapatería",
    "Barbershop": "la barbería",
    "Tattoo Parlor": "el estudio de tatuajes",
    "Car Wash": "el lavadero de coches",
    "Gas Station": "la gasolinera",
    "Convenience Store": "el supermercado",
    "Liquor Store": "la licorería",
    "Jewelry Store": "la joyería",
    "High Value Jewelry Store": "la joyería de lujo",
    "Electronics Store": "la tienda de electrónica",
    "Pawn Shop": "la casa de empeños",
    "Dessert Shop": "la pastelería",
    "Radio Station": "la emisora de radio",
    "Ranger Station": "el puesto de guardabosques",
    "Guard Station": "el puesto de guardia",
    "Gang Hideout": "un escondite de bandas",
    "Biker Hideout": "un escondite de moteros",
    "Stash House": "un piso franco",
    "Leonida State Prison": "la prisión estatal",
    "Racing Mod Shop": "el taller de carreras",
    "Off-Road Mod Shop": "el taller todoterreno",
    "Luxury Mod Shop": "el taller de lujo",
    "Sports Bike Mod Shop": "el taller de motos",
    "Chopper Mod Shop": "el taller de choppers",
    "Lowrider Mod Shop": "el taller de lowriders",
    "Muscle Mod Shop": "el taller de muscle cars",
    "Tuner Mod Shop": "el taller de tuning",
}
_SITIOS_RE = [
    (re.compile(r"^(.+)'s Trailer$"), r"la caravana de \1"),
    (re.compile(r"^(.+?) Police Dept\.$"), r"la comisaría de \1"),
    (re.compile(r"^(.+?) Police Impound$"), r"el depósito policial de \1"),
    (re.compile(r"^(.+?) Car Wash$"), r"el lavadero \1"),
    (re.compile(r"^(.+?) Gas Station$"), r"la gasolinera \1"),
    (re.compile(r"^Fire Station (\d+)$"), r"el parque de bomberos \1"),
]

VEHICULOS = {
    "Ambulance": "una ambulancia",
    "Bus": "un autobús",
    "Airport Bus": "un autobús del aeropuerto",
    "Rental Bus": "un autobús de alquiler",
    "Freight Train": "un tren de mercancías",
    "Metrotrain": "el metro",
    "Trailer": "un remolque",
    "Quad Trailer": "un remolque para quads",
    "Boat Trailer": "un remolque para barcos",
    "Bulldozer": "un buldócer",
    "Wheelchair": "una silla de ruedas",
    "Kayak": "un kayak",
    "Inflatable Flamingo": "un flamenco hinchable",
    "Inflatable Tow Ring": "un flotador de arrastre",
    "Rhino Tank": "un tanque Rhino",
}
# verbo en inglés: (español, artículo, preposición para la zona)
VERBOS = {
    "Driving": ("Conduciendo", "un", "por"),
    "Riding": ("En", "una", "por"),
    "Cycling on": ("Pedaleando en", "una", "por"),
    "Flying": ("Pilotando", "un", "sobre"),
    "Boating in": ("Navegando en", "un", "por"),
    "Racing": ("En carrera con", "un", "por"),
    "Customizing": ("Tuneando", "un", "en"),
}
_VEHICULO = re.compile(r"^(Driving|Riding|Cycling on|Flying|Boating in|Racing|Customizing) an? (.+)$")
_ZONA = re.compile(r"^(.+?) (in|over|at) (.+)$")

CLIMA = {
    "Clear": "Despejado", "Clear Skies": "Despejado", "Clear Night": "Noche despejada", "Sunny": "Soleado",
    "Extra Sunny": "Muy soleado", "Cloudy": "Nublado", "Partly Cloudy": "Parcialmente nublado", "Overcast": "Cubierto",
    "Drizzle": "Llovizna", "Rain": "Lluvia", "Heavy Rain": "Lluvia fuerte", "Showers": "Chubascos", "Hail": "Granizo",
    "Foggy": "Niebla", "Misty": "Neblina", "Hazy": "Calima", "Windy": "Viento", "Snowy": "Nieve",
    "Thunderstorm": "Tormenta", "Tropical Storm": "Tormenta tropical", "Hurricane": "Huracán",
    "Sandstorm": "Tormenta de arena",
}

BOTONES = {
    "Get GTA VI RPC Mod": "Descargar este mod",
    "Listen to Song": "Escuchar la canción",
}

LARGO = 36  # a partir de aquí la tarjeta de Discord suele cortar la línea

# ---- Misiones (30/12/2026) -------------------------------------------------------------------------------------------
# Títulos de la historia en español por capítulo: con ViceHook el mod no puede leer el capítulo en directo sin congelar el
# juego, así que sale de la última misión de la partida guardada.
CAPITULOS = {
    1: "Prólogo;Día de pesca;Equípate;Es solo un rasguño;Costes de laboratorio;Fontanería;Atención no deseada;¡Oye, Arnold!;Island Dreams;Feng Shui;De vuelta a casa;Entrega de Donnie;BuckMe;Con los pies en la tierra;Cielos despejados;Construyendo una vida;Libertad por un día;Terreno pantanoso;Don Desaparecido;Recalibración;Trampa para turistas;Hogar, dulce hogar;Hora del alta",
    2: "¿Qué hay en la bolsa?;Viaje de chicas;Moses;Persiguiendo ambulancias;Donde las Dunk, las toman;Desayuno turbulento;Pausa para el café;Prepárate para Vice City;Delicias vespertinas;Hora de salida",
    3: "Bienvenidos a Vice City;A elección del repartidor;De dudosa procedencia;Sabiduría materna;Ven, gatito, gatito;Intimando con Boobie;De cena con los Heder;Servicio de vehículos;Primeras impresiones;Artista principal;Tráfico en Crosstown;Comprobación de crédito;Correr o morir;Pillados;Sinfrontera National Bank;Especialista en seguridad;Clonando llaves, haciéndome de oro;Propiedad de la empresa;Palabra de seguridad;Cooties;El eslabón perdido;Costes explosivos;Fardo a fardo;La vivienda en Leónida sur;El golpe del cártel",
    4: "Ocean Beach;Otra vida;Coches de empresa;Asesoramiento jurídico;Pesos pesados;Juerga de cristal;Dispara a la cámara;Se va notando;Sangre, sudor y ciclos;Inyección de capital;Solo amateurs;Exceso de equipaje;La hora de la verdad;Trabajo sucio;Aventuras de canguro;Pruebas dantescas;Cosas de críos;Despliegue ofensivo;Método de entrega;Monitoreo;Espíritu de equipo;A pedir de boca;Cabezas de cartel;Robo en el AIVC;Ocaso;Empezar de cero",
    5: "Pájaro en mano;Demasiadas libertades;A cara de perro;Yo nací en VC;Operación Bestia Gloriosa;Abe el honesto;Custodia preventiva;El final del camino",
}


def _clave(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip()


_CAPITULO_DE = {_clave(t): n for n, ts in CAPITULOS.items() for t in ts.split(";")}
_ARCHIVO = Path(__file__).with_name("capitulo.json")
_ultimo = {"n": 0, "leido": False}


def capitulo(mision):
    """Capítulo de la última misión guardada. Si es una secundaria, el último capítulo conocido. 0 si no se sabe."""
    if not mision:
        return 0
    if not _ultimo["leido"]:
        _ultimo["leido"] = True
        try:
            n = int(json.loads(_ARCHIVO.read_text(encoding="utf-8")).get("capitulo", 0))
            _ultimo["n"] = n if 1 <= n <= 5 else 0
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    n = _CAPITULO_DE.get(_clave(mision), 0)
    if n and n != _ultimo["n"]:
        _ultimo["n"] = n
        try:
            _ARCHIVO.write_text(json.dumps({"capitulo": n}), encoding="utf-8")
        except OSError:
            pass
    return n or _ultimo["n"]


def _junta(prep, nombre):
    return (prep + " " + nombre).strip()


def _zona(z):
    return ZONAS.get(z, z)


def _sitio(s):
    if s in SITIOS:
        return SITIOS[s]
    for patron, cambio in _SITIOS_RE:
        if patron.match(s):
            return patron.sub(cambio, s)
    return s


def _lugar(texto):
    """'Gun Store in Ocean Beach' -> 'la armería, Ocean Beach'"""
    if " in " in texto:
        sitio, zona = texto.rsplit(" in ", 1)
        return _sitio(sitio) + ", " + re.sub(r"^(el|la|los|las) ", "", _zona(zona))
    return _sitio(texto) if _sitio(texto) != texto else _zona(texto)


def _vehiculo(verbo, resto):
    es, articulo, prep = VERBOS[verbo]
    nombre, zona, sitio = resto, "", ""
    m = _ZONA.match(resto)
    if m:
        nombre = m.group(1)
        if m.group(2) == "at":
            sitio = _sitio(m.group(3))
        else:
            zona = _zona(m.group(3))
    cosa = VEHICULOS.get(nombre) or articulo + " " + nombre
    base = es + " " + cosa
    if sitio:
        return base + " en " + sitio
    if zona:
        largo = base + " " + _junta(prep, zona)
        if len(largo) > LARGO and verbo == "Driving":
            largo = "En " + cosa + " " + _junta(prep, zona)
        return largo
    return base


def _linea1(texto):
    if texto in EXACTOS:
        return EXACTOS[texto]
    m = re.match(r"^(.*?)( • \$[\d,]+)$", texto)
    if m:
        return _linea1(m.group(1)) + m.group(2).replace(",", ".")
    m = re.match(r"^(.*?) \((-?\d+) (MPH|KM/H)\)$", texto)
    if m:
        return "%s (%s %s)" % (_linea1(m.group(1)), m.group(2), "km/h" if m.group(3) == "KM/H" else "mph")
    m = re.match(r"^(.+) as (Jason & Lucia|Jason|Lucia)$", texto)
    if m:
        return _linea1(m.group(1)) + " con " + PERSONAJES[m.group(2)]
    m = _VEHICULO.match(texto)
    if m and texto not in FRASES and not texto.startswith("Customizing a Vehicle"):
        return _vehiculo(m.group(1), m.group(2))
    for frase in _FRASES:
        if texto == frase:
            return FRASES[frase][0]
        if texto.startswith(frase + " "):
            es, prep = FRASES[frase]
            resto = texto[len(frase) + 1:]
            if frase == "Exploring":
                return es + " " + _zona(resto)
            if resto.startswith("at "):
                return es + (": " if frase == "On a Mission" else " en ") + _lugar(resto[3:])
            if resto.startswith(("in ", "over ")):
                return es + " " + _junta(prep, _zona(resto.split(" ", 1)[1]))
    m = re.match(r"^Playing (.+)$", texto)
    if m:
        return "Jugando a " + m.group(1)
    m = re.match(r"^Using (.+)$", texto)
    if m:
        return "Usando " + m.group(1)
    m = re.match(r"^(?:At|In) (.+)$", texto)
    if m:
        return "En " + _lugar(m.group(1))
    return texto


def _porcentaje(texto):
    texto = re.sub(r"\((\d+)\.(\d)%\)", r"(\1,\2 %)", texto)
    return re.sub(r"^(\d+)\.(\d)% Complete$", r"\1,\2 % completado", texto)


def _linea2(texto):
    partes = []
    for p in texto.split(" • "):
        m = re.match(r"^(Ch\.|Chapter) (\d)(.*)$", p)
        if m:
            p = ("Cap. " if m.group(1) == "Ch." else "Capítulo ") + m.group(2) + m.group(3)
        elif re.match(r"^★+ Wanted$", p):
            p = p.replace("Wanted", "Buscado")
        elif re.match(r"^\$[\d,]+$", p):
            p = p.replace(",", ".")
        elif p in CLIMA:
            p = CLIMA[p]
        elif p in PERSONAJES:
            p = PERSONAJES[p]
        elif p in ZONAS:
            p = re.sub(r"^(el|la|los|las) ", "", ZONAS[p])
            p = p[0].upper() + p[1:]
        elif p.startswith("Playing on "):
            p = "Jugando en " + p[11:]
        partes.append(_porcentaje(p))
    return " • ".join(partes)


def _flotante(texto):
    cola = ""
    m = re.match(r"^(.*?)( • \$[\d,]+)$", texto)
    if m:
        texto, cola = m.group(1), m.group(2).replace(",", ".")
    if texto == "Jason & Lucia together":
        texto = "Jason y Lucia juntos"
    elif texto.startswith("Playing as "):
        texto = "Jugando con " + texto[11:]
    elif texto == "Grand Theft Auto VI Radio":
        texto = "Radio de Grand Theft Auto VI"
    elif texto.endswith(" • Grand Theft Auto VI"):
        z = texto[:-len(" • Grand Theft Auto VI")]
        z = re.sub(r"^(el|la|los|las) ", "", ZONAS.get(z, z))
        texto = z[0].upper() + z[1:] + " • Grand Theft Auto VI"
    elif texto.startswith("Running on "):
        texto = "Jugando con " + texto[11:]
    return texto + cola


def traducir(actividad):
    """Copia de la actividad con los textos en español. No toca imágenes, enlaces ni tiempos."""
    if not isinstance(actividad, dict):
        return actividad
    a = copy.deepcopy(actividad)
    if a.get("type") != 2:  # en modo «Escuchando», las dos líneas son la canción y el artista
        if isinstance(a.get("details"), str):
            a["details"] = _linea1(a["details"])[:128]
        if isinstance(a.get("state"), str):
            a["state"] = _linea2(a["state"])[:128]
    textos = a.get("assets")
    if isinstance(textos, dict):
        for k in ("large_text", "small_text"):
            if isinstance(textos.get(k), str):
                textos[k] = _flotante(textos[k])[:128]
    for b in a.get("buttons") or []:
        if isinstance(b, dict) and isinstance(b.get("label"), str):
            t = b["label"]
            if t.startswith("Listen on "):
                t = "Escuchar en " + t[10:]
            b["label"] = BOTONES.get(t, t)[:32]
    return a
