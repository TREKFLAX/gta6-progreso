# -*- coding: utf-8 -*-
"""TREKFLAX GTAHUB: tu sesión de rol en GTAHUB, en Discord, en un panel propio y en OBS.

Funciona por fuera del juego: mira si FiveM está abierto, lee el registro que FiveM escribe en tu disco y pregunta a la web
pública de GTAHUB cuánta gente hay. No abre el proceso del juego, no mete nada en él y no manda tus datos a ningún sitio.
"""
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

VERSION = "2.1.0"
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
WIN = sys.platform == "win32"

import fivem  # noqa: E402
import frases  # noqa: E402
import hub  # noqa: E402
import logros  # noqa: E402
import oficial  # noqa: E402
from discord import Discord  # noqa: E402

DATOS = AQUI / "datos"
F_AJUSTES, F_SES, F_LOG, F_PARAR, F_REINICIAR = DATOS / "ajustes.json", DATOS / "sesiones.jsonl", DATOS / "registro.txt", DATOS / ".parar", DATOS / ".reiniciar"
AJUSTES = {
    "activo": True, "servidor": "orion", "estado": "", "estados": ["De servicio", "Trabajando", "En un evento", "Haciendo contenido", "De tranquis"], "nombre": "", "organizacion": "", "rango": "", "codigo": "", "aviso": "#Publicidad",
    "kick": "", "twitch": "", "youtube": "", "instagram": "", "tiktok": "", "meta_semana": 10, "activos": 0, "frases": [], "imagen": "logo",
    "escenas": {"pronto": "Empezamos enseguida", "pausa": "Vuelvo en un momento", "fin": "Gracias por estar"}, "segundos": 20, "grupos": {k: True for k, _ in frases.GRUPOS}, "boton1": {"texto": "Jugar en GTAHUB", "enlace": "https://gtahub.gg/"}, "boton2": {"texto": "", "enlace": ""},
    "boton_directo": True, "application_id": "", "puerto": 47612, "registros": "",
}
TEXTOS = {"estado": 60, "nombre": 30, "organizacion": 60, "rango": 40, "codigo": 24, "aviso": 40, "kick": 40, "twitch": 40, "youtube": 60, "instagram": 40, "tiktok": 40}


def anotar(texto):
    try:
        DATOS.mkdir(exist_ok=True)
        if F_LOG.exists() and F_LOG.stat().st_size > 200000:
            F_LOG.write_text("", encoding="utf-8")
        with F_LOG.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%d/%m %H:%M:%S ") + texto + "\n")
    except OSError:
        pass


def leer_json(ruta):
    try:
        d = json.loads(Path(ruta).read_text(encoding="utf-8-sig"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def escribir(ruta, texto):
    DATOS.mkdir(exist_ok=True)
    tmp = Path(str(ruta) + ".tmp")
    tmp.write_text(texto, encoding="utf-8")
    os.replace(tmp, ruta)


def validar(nuevo, actual):
    """Aplica solo lo conocido y con valores válidos."""
    a = json.loads(json.dumps(actual))
    if not isinstance(nuevo, dict):
        return a
    for k in ("activo", "boton_directo"):
        if isinstance(nuevo.get(k), bool):
            a[k] = nuevo[k]
    if nuevo.get("servidor") in hub.SERVIDORES:
        a["servidor"] = nuevo["servidor"]
    for k, largo in TEXTOS.items():
        if isinstance(nuevo.get(k), str):
            a[k] = " ".join(nuevo[k].split())[:largo]
    for k in ("kick", "twitch", "youtube", "instagram", "tiktok"):
        a[k] = a[k].rstrip("/").split("/")[-1].lstrip("@")
    for k, largo, tope in (("estados", 60, 12), ("frases", 100, 20)):
        if isinstance(nuevo.get(k), list):
            a[k] = [" ".join(x.split())[:largo] for x in nuevo[k] if isinstance(x, str) and x.strip()][:tope]
    for k, tope in (("meta_semana", 168), ("activos", 1000000)):
        if isinstance(nuevo.get(k), (int, float)) and not isinstance(nuevo[k], bool):
            a[k] = int(min(tope, max(0, nuevo[k])))
    if nuevo.get("imagen") in ("logo", "servidor"):
        a["imagen"] = nuevo["imagen"]
    if isinstance(nuevo.get("escenas"), dict):
        for k in a["escenas"]:
            if isinstance(nuevo["escenas"].get(k), str) and nuevo["escenas"][k].strip():
                a["escenas"][k] = " ".join(nuevo["escenas"][k].split())[:60]
    if isinstance(nuevo.get("segundos"), (int, float)) and not isinstance(nuevo["segundos"], bool):
        a["segundos"] = int(min(300, max(10, nuevo["segundos"])))
    if isinstance(nuevo.get("grupos"), dict):
        for k, _ in frases.GRUPOS:
            if isinstance(nuevo["grupos"].get(k), bool):
                a["grupos"][k] = nuevo["grupos"][k]
    for k in ("boton1", "boton2"):
        if isinstance(nuevo.get(k), dict):
            t, u = str(nuevo[k].get("texto") or "").strip()[:32], str(nuevo[k].get("enlace") or "").strip()[:500]
            a[k] = {"texto": t, "enlace": u if u.startswith(("https://", "http://")) else ""}
    if isinstance(nuevo.get("application_id"), str):
        i = nuevo["application_id"].strip()
        if i == "" or i.isdigit() and i.isascii() and 17 <= len(i) <= 20:
            a["application_id"] = i
    return a


def cargar_ajustes():
    g = leer_json(F_AJUSTES)
    a = validar(g, AJUSTES)
    if isinstance(g.get("puerto"), int) and 1024 < g["puerto"] < 65536:
        a["puerto"] = g["puerto"]
    if isinstance(g.get("registros"), str):
        a["registros"] = g["registros"]
    return a


class Programa:
    def __init__(self):
        self.ajustes, self.candado = cargar_ajustes(), threading.RLock()
        self.sesiones = self._cargar()
        self.reg, self.abierto, self.visto_en, self.antes_cerrado = None, False, 0.0, False
        self.gente, self.gente_en, self.directos, self.directos_en, self.fallo_web = {}, 0.0, [], 0.0, ""
        self.muestras, self.pico, self.pico_dia = [], {}, ""
        self.rueda, self.lista, self.frase, self.actividad = frases.Rueda(), [], None, None
        self.saltar = self.reiniciar = False
        self.nueva = ""
        self.mirado = 0.0  # la última vez que alguien pidió el panel o la barra
        self.discord = Discord(anotar)
        self._logros, self._logros_n = [], None

    # ---- sesiones ----------------------------------------------------------------------------------------------------
    def _cargar(self):
        r = {}
        try:
            for l in F_SES.read_text(encoding="utf-8").splitlines():
                try:
                    s = json.loads(l)
                    r[int(s["inicio"])] = {"inicio": int(s["inicio"]), "fin": int(s["fin"]), "servidor": str(s.get("servidor") or "")}
                except (ValueError, KeyError, TypeError):
                    continue
        except OSError:
            pass
        return [r[k] for k in sorted(r)]

    def _guardar(self, nuevas):
        """Añade o alarga sesiones. FiveM borra sus registros viejos, así que aquí quedan para siempre."""
        cambia = False
        for s in nuevas:
            v = next((x for x in self.sesiones if abs(x["inicio"] - s["inicio"]) < 5), None)
            if v is None:
                self.sesiones.append(dict(s, servidor=s.get("servidor", "")))
                cambia = True
            elif s["fin"] > v["fin"] + 1:
                v["fin"], cambia = s["fin"], True
        if cambia:
            self.sesiones.sort(key=lambda x: x["inicio"])
            escribir(F_SES, "".join(json.dumps(s) + "\n" for s in self.sesiones))
        return cambia

    def repasar(self):
        """Recupera de los registros de FiveM las sesiones que falten."""
        n = len(self.sesiones)
        for f in fivem.registros(self.ajustes["registros"]):
            if self.reg and f == self.reg.ruta:
                continue
            self._guardar(fivem.Registro(f).leer().terminadas())
        if len(self.sesiones) > n:
            anotar("Sesiones recuperadas de FiveM: %d" % (len(self.sesiones) - n))

    def ahora(self):
        """La sesión de GTAHUB abierta, o None."""
        s = self.reg.abierta if self.abierto and self.reg else None
        return s if s and s["hub"] else None

    def con_la_de_ahora(self):
        s = self.ahora()
        r = [x for x in self.sesiones if not s or abs(x["inicio"] - s["inicio"]) >= 5]
        if s:
            r.append({"inicio": int(s["inicio"]), "fin": int(time.time()), "servidor": self.ajustes["servidor"]})
        return [x for x in r if x["fin"] > x["inicio"]]

    def situacion(self):
        """cerrado, menu, conectando, cargando, dentro u otro (otro servidor de FiveM)."""
        if not self.abierto:
            return "cerrado"
        if not self.reg:
            return "menu"
        e = self.reg.estado
        if e in ("cargando", "dentro") and not self.reg.hub:
            return "otro"
        return e

    def mirar_juego(self):
        a = fivem.abierto()
        if a is None:
            return
        if a and not self.abierto:
            self.abierto, self.visto_en, self.reg = True, time.time(), None
            anotar("FiveM abierto")
        elif self.abierto and not a:
            if self.reg:
                self._cerrar_registro(time.time())
            self.abierto, self.reg = False, None
            anotar("FiveM cerrado")
            self.repasar()
        self.antes_cerrado = self.antes_cerrado or not a
        if not self.abierto:
            return
        lista = fivem.registros(self.ajustes["registros"])
        if lista and (self.reg is None or lista[-1] != self.reg.ruta):
            r = fivem.Registro(lista[-1])
            # si he visto abrirse FiveM, el registro tiene que ser de ahora y no el de la última vez
            if not (self.reg is None and self.antes_cerrado and r.base < self.visto_en - 180):
                if self.reg:
                    self._cerrar_registro(None)
                self.reg = r
        if self.reg:
            antes = self.situacion()
            self.reg.leer()
            s = self.situacion()
            if s != antes and s in ("dentro", "otro", "menu"):
                anotar({"dentro": "Dentro de GTAHUB", "otro": "En otro servidor", "menu": "En el menú de FiveM"}[s])
            hechas = [dict(x, servidor=self.ajustes["servidor"]) for x in self.reg.terminadas(time.time()) if x["fin"] - x["inicio"] >= fivem.MINIMO]
            if hechas and time.time() - self._apuntado > 60:  # cada minuto, por si se va la luz
                self._apuntado = time.time()
                self._guardar(hechas)

    _apuntado = 0.0

    def _cerrar_registro(self, fin):
        self.reg.leer()
        self._guardar([dict(x, servidor=self.ajustes["servidor"]) for x in self.reg.terminadas(fin)])

    # ---- web de GTAHUB -----------------------------------------------------------------------------------------------
    def hilo_web(self):
        espera, t_version = {"gente": 0.0, "directos": 0.0}, 0.0
        while True:
            time.sleep(1.5)
            t = time.monotonic()
            if not (self.abierto or time.time() - self.mirado < 90):
                continue
            if t >= t_version:  # solo pregunta qué versión es la última; no manda nada
                t_version = t + 6 * 3600
                v = hub.version()
                self.nueva = v if v and tuple(map(int, v.split("."))) > tuple(map(int, VERSION.split("."))) else ""
            for que, cada, pedir in (("gente", 60, hub.jugadores), ("directos", 120, hub.directos)):
                if t < espera[que]:
                    continue
                espera[que] = t + cada
                try:
                    d = pedir()
                    with self.candado:
                        if que == "gente":
                            self.gente, self.gente_en, self.fallo_web = d, time.time(), ""
                            self._muestra(d)
                        else:
                            self.directos, self.directos_en = d, time.time()
                except Exception as x:
                    m = "%s: %s" % (type(x).__name__, x)
                    if que == "gente" and m != self.fallo_web:
                        self.fallo_web = m
                        anotar("La web de GTAHUB no responde (%s)" % m)

    def _muestra(self, d):
        hoy = time.strftime("%Y-%m-%d")
        if self.pico_dia != hoy:
            self.pico, self.pico_dia = {}, hoy
        for k in hub.SERVIDORES:
            if k in d:
                self.pico[k] = max(self.pico.get(k, 0), d[k])
        self.muestras = [m for m in self.muestras if m["t"] > time.time() - 86400][-1500:] + [dict({k: d.get(k) for k in hub.SERVIDORES}, t=int(time.time()))]

    def gente_ahora(self):
        return self.gente if time.time() - self.gente_en < 400 else {}

    def directos_ahora(self):
        return self.directos if time.time() - self.directos_en < 500 else []

    def mi_directo(self):
        mios = {(w, self.ajustes[w].lower()) for w in ("kick", "twitch") if self.ajustes[w]}
        return next((d for d in self.directos_ahora() if (d["web"].lower(), d["canal"].lower()) in mios), None)

    def logros(self, ses):
        clave = (len(ses), ses[-1]["fin"] // 60 if ses else 0)
        if clave != self._logros_n:
            self._logros, self._logros_n = logros.calcular(ses), clave
        return self._logros

    # ---- tarjeta -----------------------------------------------------------------------------------------------------
    def montar(self):
        a, sit, s = self.ajustes, self.situacion(), self.ahora()
        nombre, mio = hub.SERVIDORES[a["servidor"]], self.mi_directo()
        ses = self.con_la_de_ahora()
        r = frases.resumen(ses)
        self.lista = frases.todas(a, nombre, self.gente_ahora(), r, s, self.directos_ahora(), mio, self.pico.get(a["servidor"]), logros.ultimo(self.logros(ses)))
        self.frase = self.rueda.toca(self.lista, a["grupos"], a["segundos"], self.saltar)
        self.saltar = False
        if not a["activo"] or sit in ("cerrado", "menu", "otro") or sit == "conectando" and not self.reg.hub:
            return None
        act = {"type": 0, "details": ("Entrando en GTAHUB " + nombre if sit != "dentro" else (a["estado"] + " en GTAHUB " + nombre if a["estado"] else "Jugando en GTAHUB " + nombre))[:128], "instance": False}
        if s:
            act["timestamps"] = {"start": int(s["inicio"])}
        if self.frase and sit == "dentro":
            act["state"] = self.frase[1][:128]
        act["assets"] = {"large_image": oficial.ENLACE_LOGO if a["imagen"] == "logo" else oficial.ENLACE_SERVIDOR % a["servidor"], "large_text": (frases.puesto(a) or "GTAHUB " + nombre)[:128]}
        if a["imagen"] == "servidor":
            act["assets"].update({"small_image": oficial.ENLACE_LOGO, "small_text": "GTAHUB"})
        bot = [b for b in (a["boton1"], a["boton2"]) if b["texto"] and b["enlace"]]
        if mio and a["boton_directo"]:
            bot = bot[:1] + [{"texto": "Ver mi directo", "enlace": mio["enlace"]}]
        if bot:
            act["buttons"] = [{"label": b["texto"], "url": b["enlace"]} for b in bot]
        return act

    def bucle(self):
        self.repasar()
        threading.Thread(target=oficial.bajar, args=(DATOS / "oficial", anotar), daemon=True).start()
        self.discord.start()
        threading.Thread(target=self.hilo_web, daemon=True).start()
        fallo = ""
        while True:
            if F_PARAR.exists():
                F_PARAR.unlink(missing_ok=True)
                break
            if F_REINICIAR.exists():
                F_REINICIAR.unlink(missing_ok=True)
                self.reiniciar = True
                break
            try:
                with self.candado:
                    self.mirar_juego()
                    self.actividad = self.montar()
                    self.discord.app, self.discord.quiero = self.ajustes["application_id"], self.actividad
            except Exception as x:
                m = "%s: %s" % (type(x).__name__, x)
                if m != fallo:
                    fallo = m
                    anotar("Fallo: " + m)
            time.sleep(2.0)
        if self.reg and self.abierto:
            self._cerrar_registro(time.time())
        self.discord.acabar = True
        self.discord.join(4)

    def estado(self):
        self.mirado = time.time()
        with self.candado:
            s, ses = self.ahora(), self.con_la_de_ahora()
            lista = self.logros(ses)
            return {"version": VERSION, "nueva": self.nueva, "web": hub.PAGINA, "puesto": frases.puesto(self.ajustes), "situacion": self.situacion(), "inicio": s["inicio"] if s else None, "servidor": hub.SERVIDORES[self.ajustes["servidor"]], "servidores": hub.SERVIDORES, "gente": self.gente_ahora(), "pico": self.pico,
                    "muestras": self.muestras, "directos": self.directos_ahora(), "mio": self.mi_directo(), "resumen": frases.resumen(ses), "sesiones": ses[-3000:], "logros": lista, "logro_ultimo": logros.ultimo(lista), "logro_siguiente": logros.siguiente(lista), "frase": self.frase, "lista": self.lista, "actividad": self.actividad,
                    "discord": self.discord.estado, "usuario": self.discord.usuario, "ajustes": self.ajustes, "grupos": frases.GRUPOS, "fallo_web": self.fallo_web, "oficial": oficial.listo(DATOS / "oficial"), "fivem": fivem.carpeta(self.ajustes["registros"]).is_dir(), "ahora": time.time()}


# ---- panel web, solo en este ordenador ------------------------------------------------------------------------------
TIPOS = {".woff2": "font/woff2", ".ico": "image/x-icon", ".png": "image/png", ".svg": "image/svg+xml", ".webp": "image/webp", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8"}


def servidor(prog):
    puerto = prog.ajustes["puerto"]
    permitidos = {"127.0.0.1:%d" % puerto, "localhost:%d" % puerto}
    fijos = {"/" + f.relative_to(AQUI / "web").as_posix(): f for f in (AQUI / "web").rglob("*") if f.suffix in TIPOS}
    paginas = {"/": "panel.html", "/obs": "obs-barra.html", "/obs/marcador": "obs-marcador.html", "/obs/meta": "obs-meta.html", "/obs/escena": "obs-escena.html"}

    class Peticion(BaseHTTPRequestHandler):
        def _manda(self, codigo, cuerpo, tipo="application/json; charset=utf-8", cache="no-store"):
            b = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            for k, v in (("Content-Type", tipo), ("Content-Length", str(len(b))), ("Cache-Control", cache), ("X-Content-Type-Options", "nosniff")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(b)

        def _vale(self):
            if self.headers.get("Host") in permitidos:
                return True
            self._manda(403, {"error": "no permitido"})
            return False

        def do_GET(self):
            if not self._vale():
                return
            ruta = self.path.split("?")[0]
            if ruta in paginas:
                self._manda(200, (AQUI / "web" / paginas[ruta]).read_bytes(), "text/html; charset=utf-8")
            elif ruta in fijos:
                f = fijos[ruta]
                self._manda(200, f.read_bytes(), TIPOS[f.suffix], "max-age=86400" if f.suffix in (".woff2", ".ico", ".svg") else "no-store")
            elif ruta.startswith("/oficial/") or ruta == "/favicon.ico":
                ruta = "/oficial/logo.png" if ruta == "/favicon.ico" else ruta
                f = DATOS / "oficial" / ruta[9:]
                if ruta[9:] in oficial.IMAGENES and f.is_file():
                    self._manda(200, f.read_bytes(), TIPOS[f.suffix], "max-age=3600")
                else:
                    self._manda(404, {"error": "aún no está"})
            elif ruta == "/api/estado":
                self._manda(200, prog.estado())
            else:
                self._manda(404, {"error": "no existe"})

        def do_POST(self):
            # la cabecera propia impide que otra página web pueda cambiar los ajustes
            if not self._vale():
                return
            if self.headers.get("X-Trekflax") != "1":
                return self._manda(403, {"error": "no permitido"})
            try:
                d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 20000)) or b"{}")
            except ValueError:
                return self._manda(400, {"error": "datos"})
            if self.path == "/api/ajustes":
                with prog.candado:
                    prog.ajustes = validar(d, prog.ajustes)
                    escribir(F_AJUSTES, json.dumps(prog.ajustes, ensure_ascii=False, indent=1))
                return self._manda(200, prog.ajustes)
            if self.path == "/api/siguiente":
                prog.saltar = True
                return self._manda(200, {"ok": True})
            self._manda(404, {"error": "no existe"})

        def log_message(self, *a):
            pass

    try:
        s = ThreadingHTTPServer(("127.0.0.1", puerto), Peticion)
    except OSError as x:
        anotar("El panel no puede usar el puerto %d (%s)" % (puerto, x))
        return None
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


# ---- instalar, abrir y quitar ----------------------------------------------------------------------------------------
class Unico:
    """Para que no haya dos copias abiertas a la vez."""
    h = None

    def coger(self):
        if not WIN:
            import fcntl
            DATOS.mkdir(exist_ok=True)
            f = open(DATOS / ".candado", "w")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                return False
            self.h = f
            return True
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateMutexW.restype, k.CreateMutexW.argtypes = wintypes.HANDLE, [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        h = k.CreateMutexW(None, False, "Local\\TREKFLAX_GTAHUB")
        if h and ctypes.get_last_error() == 183:
            k.CloseHandle(h)
            return False
        self.h = h
        return True

    def soltar(self):
        if self.h and WIN:
            import ctypes
            from ctypes import wintypes
            k = ctypes.WinDLL("kernel32")
            k.CloseHandle.argtypes = [wintypes.HANDLE]
            k.CloseHandle(self.h)
        elif self.h:
            self.h.close()
        self.h = None


def en_marcha():
    c = Unico()
    if c.coger():
        c.soltar()
        return False
    return True


def parar():
    if en_marcha():
        DATOS.mkdir(exist_ok=True)
        F_PARAR.write_text("parar", encoding="utf-8")
        for _ in range(60):
            time.sleep(0.25)
            if not en_marcha():
                break
    F_PARAR.unlink(missing_ok=True)
    return not en_marcha()


def _python(ventana=False):
    return str(AQUI / "python" / ("python.exe" if ventana else "pythonw.exe")) if WIN else sys.executable


def arrancar():
    subprocess.Popen([_python(), str(AQUI / "trekflax_gtahub.py")], cwd=str(AQUI), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True,
                     creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))


def acceso_inicio():
    return Path(os.environ.get("APPDATA", str(DATOS))) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "TREKFLAX-GTAHUB.lnk"


def crear_acceso(ruta, orden=""):
    """Acceso directo de Windows. Los textos van por variables de entorno para que ninguna ruta rara se ejecute como orden."""
    env = dict(os.environ, TX_L=str(ruta), TX_P=_python(), TX_A='"%s"%s' % (AQUI / "trekflax_gtahub.py", " " + orden if orden else ""), TX_D=str(AQUI), TX_I=str(DATOS / "oficial" / "logo.ico"))
    ps = "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:TX_L);$s.TargetPath=$env:TX_P;$s.Arguments=$env:TX_A;$s.WorkingDirectory=$env:TX_D;$s.IconLocation=$env:TX_I;$s.Save()"
    r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ps], env=env, capture_output=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.returncode == 0 and Path(ruta).is_file()


def abrir_panel():
    import webbrowser
    puerto = cargar_ajustes()["puerto"]
    import socket
    for _ in range(40):
        with socket.socket() as s:
            s.settimeout(0.5)
            if s.connect_ex(("127.0.0.1", puerto)) == 0:
                break
        time.sleep(0.25)
    webbrowser.open("http://127.0.0.1:%d/" % puerto)


def instalar():
    print("TREKFLAX GTAHUB", VERSION, "\n")
    if not fivem.carpeta(cargar_ajustes()["registros"]).is_dir():
        print("- No encuentro FiveM en su sitio de siempre. Se instala igual: se activará cuando entres por primera vez.")
    print("- Bajando el logo y las imágenes de gtahub.gg: " + ("hecho" if oficial.bajar(DATOS / "oficial", anotar) else "falta alguna, lo intentaré más tarde"))
    parar()
    print("- Arranque con Windows: " + ("puesto" if crear_acceso(acceso_inicio()) else "no he podido ponerlo"))
    arrancar()
    print("- En marcha. Se activa solo cuando entras en GTAHUB.")
    abrir_panel()
    return 0


def quitar():
    print("Quitando TREKFLAX GTAHUB")
    parado = parar()
    acceso_inicio().unlink(missing_ok=True)
    print("Hecho. La carpeta de este programa se puede borrar cuando quieras." if parado else "Sigue abierto. Reinicia el PC y borra la carpeta.")
    return 0


def main():
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "--instalar":
        return instalar()
    if orden == "--quitar":
        return quitar()
    if orden == "--parar":
        return 0 if parar() else 1
    if orden == "--panel":  # el icono del escritorio: la primera vez también lo instala
        if WIN and not acceso_inicio().is_file():
            oficial.bajar(DATOS / "oficial", anotar)
            anotar("Arranque con Windows " + ("puesto" if crear_acceso(acceso_inicio()) else "sin poner"))
        if not en_marcha():
            arrancar()
        abrir_panel()
        return 0
    uno = Unico()
    if not uno.coger():
        return 0
    F_PARAR.unlink(missing_ok=True)
    F_REINICIAR.unlink(missing_ok=True)
    anotar("Arranca la versión " + VERSION)
    p = Programa()
    s = servidor(p)
    try:
        p.bucle()
    finally:
        if s:
            s.shutdown()
            s.server_close()
        uno.soltar()
    if p.reiniciar:
        anotar("Se reinicia")
        arrancar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
