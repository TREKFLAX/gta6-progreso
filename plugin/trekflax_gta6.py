# -*- coding: utf-8 -*-
"""TREKFLAX GTA6: tu partida de GTA VI y todas tus estadísticas, en Discord y en un panel propio. En español.

- El script del juego (juego/trekflax_gta6.luau) cuenta lo que pasa ahora. Solo lee.
- partida.py saca las estadísticas de la última partida guardada o autoguardada. Solo lee.
- Este programa lo junta, lo rota en Discord y abre un panel en http://127.0.0.1:47611

Licencia GPL-3.0. Usa piezas de GTA VI Rich Presence (michaelpopi1) y Save Garage (NotHGM). Ver CREDITOS.txt
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

VERSION = "1.1.1"
ESPERA_JUGANDO = 600
AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI / "motor" / "directo")]
WIN = sys.platform == "win32"

import gta6_rpc as g  # noqa: E402
import tarjetas  # noqa: E402

DATOS = AQUI / "datos"
REPO = "https://github.com/TREKFLAX/gta6-progreso/tree/main/plugin"
F_REINICIAR = DATOS / ".reiniciar"
F_AJUSTES, F_PARAR, F_ESTADO, F_HIST, F_LOG = DATOS / "ajustes.json", DATOS / ".parar", DATOS / "sesion.json", DATOS / "historial.jsonl", DATOS / "registro.txt"
BASE = json.loads((AQUI / "motor" / "directo" / "base.json").read_text(encoding="utf-8"))
AJUSTES = {
    "activo": True, "modo": "mezcla", "segundos": 20, "ocultar_misiones": False, "grupos": {k: True for k, _ in tarjetas.GRUPOS},
    "boton1": {"texto": "Descargar este plugin", "enlace": REPO}, "boton2": {"texto": "", "enlace": ""},
    "imagen": "zona", "puerto": 47611, "application_id": BASE["application_id"], "mods": "",
}
MODOS = ("mezcla", "directo", "estadisticas")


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


def escribir_json(ruta, d):
    DATOS.mkdir(exist_ok=True)
    tmp = Path(str(ruta) + ".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, ruta)


def _boton(b):
    b = b if isinstance(b, dict) else {}
    t, u = str(b.get("texto") or "").strip()[:32], str(b.get("enlace") or "").strip()[:500]
    return {"texto": t, "enlace": u if u.startswith(("https://", "http://")) else ""}


def validar(nuevo, actual):
    """Aplica solo lo conocido y con valores válidos."""
    a = json.loads(json.dumps(actual))
    if not isinstance(nuevo, dict):
        return a
    for k in ("activo", "ocultar_misiones"):
        if isinstance(nuevo.get(k), bool):
            a[k] = nuevo[k]
    if nuevo.get("modo") in MODOS:
        a["modo"] = nuevo["modo"]
    if nuevo.get("imagen") in ("zona", "logo"):
        a["imagen"] = nuevo["imagen"]
    if isinstance(nuevo.get("segundos"), (int, float)) and not isinstance(nuevo["segundos"], bool):
        a["segundos"] = int(min(300, max(10, nuevo["segundos"])))
    if isinstance(nuevo.get("grupos"), dict):
        for k, _ in tarjetas.GRUPOS:
            if isinstance(nuevo["grupos"].get(k), bool):
                a["grupos"][k] = nuevo["grupos"][k]
    for k in ("boton1", "boton2"):
        if isinstance(nuevo.get(k), dict):
            a[k] = _boton(nuevo[k])
    return a


def cargar_ajustes():
    guardado = leer_json(F_AJUSTES)
    a = validar(guardado, AJUSTES)
    if str(guardado.get("application_id") or "").isdigit():
        a["application_id"] = str(guardado["application_id"])
    if isinstance(guardado.get("puerto"), int) and 1024 < guardado["puerto"] < 65536:
        a["puerto"] = guardado["puerto"]
    if isinstance(guardado.get("mods"), str):
        a["mods"] = guardado["mods"]
    return a


def carpeta_mods(a):
    return Path(a["mods"]) if a.get("mods") else AQUI.parent / "mods"


class Canal(g.DiscordIPC):
    """La conexión con Discord. poner() dice si Discord ha aceptado la tarjeta."""

    def poner(self, act):
        try:
            self._send(self.OP_FRAME, {"cmd": "SET_ACTIVITY", "args": {"pid": os.getpid(), "activity": act}, "nonce": str(time.time_ns())})
            op, d = self._recv()
            if op == self.OP_PING:
                self._send(self.OP_PONG, {})
                op, d = self._recv()
            if op == self.OP_CLOSE:
                self.close()
                return False, "Discord ha cerrado la conexión"
            if d.get("evt") == "ERROR":
                return False, str((d.get("data") or {}).get("message"))[:300]
            return True, ""
        except Exception as x:
            self.close()
            return False, "%s: %s" % (type(x).__name__, x)


class Programa:
    def __init__(self):
        self.ajustes = cargar_ajustes()
        self.candado = threading.RLock()
        d = AQUI / "motor" / "directo"
        self.sitios, self.coches = g.load_places(d / "places.json"), g.load_vehicles(d / "vehicles.json")
        self.zonas, self.canciones = g.load_map_regions(d / "map_regions.json"), g.load_radio_tracks(d / "radio_tracks.json")
        self.rueda = tarjetas.Rueda()
        self.live, self.ses, self.live_en, self.live_marca = {}, {}, 0.0, None
        self.est, self.est_marca, self.leyendo, self.fallo_partida = None, None, False, ""
        self.jugando, self.inicio, self.leida_en = False, None, -1000.0
        self.base = None
        self.actividad, self.tarjeta, self.lista = None, None, []
        self.discord, self.usuario = "sin conectar", ""
        self.saltar = self.reiniciar = False
        self.historial = self._cargar_historial()
        guardado = leer_json(F_ESTADO)
        self.guardado = guardado if guardado.get("inicio") else {}

    # ---- datos en directo --------------------------------------------------------------------------------------------
    def leer_directo(self):
        c = carpeta_mods(self.ajustes) / "scripts" / ".data"
        mejor = None
        for nombre in ("trekflax_gta6.json", "discord_rpc.json"):
            try:
                st = (c / nombre).stat()
            except OSError:
                continue
            if mejor is None or st.st_mtime > mejor[1]:
                mejor = (c / nombre, st.st_mtime, st.st_size)
        if mejor is None:
            self.live, self.ses = {}, {}
            return
        self.live_en = mejor[1]
        if mejor[1:] != self.live_marca:
            d = leer_json(mejor[0])
            if isinstance(d.get("live"), dict):
                self.live_marca, self.live = mejor[1:], d["live"]
                self.ses = d["sesion"] if isinstance(d.get("sesion"), dict) else {}
                arma = self.live.get("arma")
                self.live["arma_nombre"] = self._arma(arma) if isinstance(arma, int) and arma not in (0, 0xA2719263) else ""

    def _arma(self, h):
        try:
            import partida
            return partida.NOMBRES_ARMAS.get(h, "")
        except Exception:
            return ""

    def directo(self):
        """El estado en vivo, o None si el juego no lo está mandando."""
        if self.live and self.live.get("active", True) and time.time() - self.live_en < 40:
            return self.live
        return None

    # ---- partida guardada --------------------------------------------------------------------------------------------
    def mirar_partida(self):
        if self.leyendo:
            return
        # Leer la partida cuesta varios segundos de procesador y disco: con el juego abierto, como mucho cada 10 minutos.
        if time.monotonic() - self.leida_en < (ESPERA_JUGANDO if self.jugando else 45):
            return
        import partida
        u = partida.ultima()
        if not u or u == self.est_marca or time.time() - u[1] < 3:
            return
        self.leyendo, self.leida_en = True, time.monotonic()
        threading.Thread(target=self._leer_partida, args=(u,), daemon=True).start()

    def _leer_partida(self, u):
        try:
            hilo_de_fondo()
            import partida
            t = time.time()
            e = partida.leer(u[0])
            with self.candado:
                self.est, self.est_marca, self.fallo_partida = e, u, ""
                self._apuntar_historial()
            anotar("Partida leída en %.1f s: %s, %s %%" % (time.time() - t, e["titulo"], e["total"]))
        except Exception as x:  # partida a medio escribir o versión nueva del juego: se sigue con la anterior
            self.fallo_partida = "%s: %s" % (type(x).__name__, x)
            if not isinstance(x, OSError):
                self.est_marca = u
            anotar("No he podido leer la partida (%s)" % self.fallo_partida)
        finally:
            self.leyendo = False

    def _resumen(self):
        e = self.est
        ob = {o["nombre"]: o["llevas"] for o in e["objetivos"]}
        return {"t": int(e["fecha"]), "total": e["total"], "historia": e["historia"], "misiones": e["misiones"], "horas": e["horas"]["total"], "km": e["km"], "ganado": e["dinero"]["ganado"],
                "bajas": e["combate"]["fuera"]["total"], "vehiculos": ob.get("Vehículos descubiertos"), "armas": ob.get("Armas descubiertas"), "bandas": e["bandas"]}

    def _cargar_historial(self):
        try:
            return [json.loads(l) for l in F_HIST.read_text(encoding="utf-8").splitlines() if l.strip()]
        except (OSError, ValueError):
            return []

    def _apuntar_historial(self):
        r = self._resumen()
        if self.historial and (r["t"] <= self.historial[-1]["t"] or (r["t"] - self.historial[-1]["t"] < 600 and r["total"] == self.historial[-1]["total"])):
            return
        self.historial.append(r)
        try:
            DATOS.mkdir(exist_ok=True)
            with F_HIST.open("a", encoding="utf-8") as f:
                f.write(json.dumps(r) + "\n")
        except OSError:
            pass

    def _sesion(self):
        """Punto de partida de esta sesión: la primera partida leída desde que abriste el juego."""
        if not self.jugando:
            self.base = None
            return
        if self.base is None and self.est:
            if self.guardado and self.inicio and abs(self.guardado.get("inicio", 0) - self.inicio) < 60:
                self.base = self.guardado["base"]
            else:
                antes = [h for h in self.historial if self.inicio and h["t"] <= self.inicio + 60]
                self.base = antes[-1] if antes and self.inicio - antes[-1]["t"] < 5 * 86400 and self.est["fecha"] > self.inicio else self._resumen()
                self.guardado = {"inicio": self.inicio or int(time.time()), "base": self.base}
                escribir_json(F_ESTADO, self.guardado)

    def _hora_de_inicio(self, ini, visto_cerrado):
        """Cuándo se abrió el juego. Windows no lo da: ViceHook escribe este archivo justo al arrancar."""
        ahora = int(time.time())
        if ini:
            return int(ini)
        try:
            t = int((carpeta_mods(self.ajustes) / "ViceHookLoader.log").stat().st_mtime)
        except OSError:
            return ahora
        margen = 600 if visto_cerrado else 86400  # si lo he visto cerrado, tiene que ser de ahora mismo
        return t if 0 <= ahora - t < margen else ahora

    # ---- tarjeta de Discord ------------------------------------------------------------------------------------------
    def _cancion(self, live):
        if not live or not live.get("radio_station"):
            return ""
        t = "♪ " + live["radio_station"]
        s = g.lookup_radio_track(self.canciones, live.get("radio_track_hash", 0), live.get("radio_song_text_hash", 0))
        return t + " • " + s[0] + (" — " + s[1] if s[1] else "") if s else t

    def _clima(self, live):
        if not live:
            return ""
        import es_discord
        t = g.lookup_weather(live.get("weather_hash", 0), next_hash=live.get("weather_next_hash", 0), rain_level=live.get("rain_level", -1.0), weather_blend=live.get("weather_blend", -1.0), clock_h=live.get("clock_h"))
        return es_discord.CLIMA.get(t, t)

    def montar(self):
        """Actividad completa para Discord, o None si no hay que mostrar nada."""
        a = self.ajustes
        if not a["activo"] or not self.jugando:
            self.tarjeta, self.lista = None, []
            return None
        live = self.directo()
        disp = dict(BASE["display"])
        disp.update({"show_mission": not a["ocultar_misiones"], "show_chapter": True, "show_radio": False, "radio_listening_mode": False, "show_song_button": False, "show_button_1": False, "show_button_2": False,
                     "show_weather": False, "show_money": False, "show_speed": False, "show_clock": False, "show_wanted": False, "use_mph": False, "icon_option": 5 if a["imagen"] == "zona" else 1})
        info = {"mission": None if a["ocultar_misiones"] else (self.est or {}).get("titulo"), "completion_pct": (self.est or {}).get("total")}
        if live is not None and self.est:
            live = dict(live, story_chapter=self.est["capitulo"])
            if live.get("in_mission"):  # el título guardado es el de la misión anterior
                info["mission"] = None
        act = g._traducir_es(g.build_activity(
            display_cfg=disp, assets_cfg=BASE["assets"], vise_live=live or ({"online": True, "paused": True, "protagonist": self.live.get("protagonist", "")} if self.live and self.live_en > (self.inicio or 0) else {"online": True, "loading": True}), save_info=info, log_activity=None, session_start=self.inicio or int(time.time()), places=self.sitios,
            buttons_cfg=[], vise_installed=True, radio_tracks=self.canciones, vehicles=self.coches, map_regions=self.zonas)) or {}
        principal = act.get("state") or ""
        self.lista = tarjetas.hechas(self.est, live, self.ses if live else None, self.base, principal, self._cancion(live), self._clima(live))
        self.tarjeta = self.rueda.texto(self.lista, a["grupos"], a["modo"], a["segundos"], self.saltar)
        self.saltar = False
        estrellas = int((live or {}).get("wanted_level") or 0)
        if estrellas and act.get("details"):
            act["details"] = (act["details"] + " • " + "★" * estrellas)[:128]
        act.pop("state", None)
        if self.tarjeta:
            act["state"] = self.tarjeta[1][:128]
        im = act.setdefault("assets", {})
        if self.est:
            e, quien = self.est, (live or {}).get("protagonist")
            im["large_text"] = ("%s • %s %% completado" % (im.get("large_text", "Grand Theft Auto VI").split(" • ")[0], tarjetas.n(e["total"], 2)))[:128]
            if im.get("small_image") and quien in ("Jason", "Lucia"):
                k = quien.lower()
                im["small_text"] = ("%s • %s h jugadas • %s fuera de combate" % (quien, tarjetas.n(e["horas"][k], 1), tarjetas.n(e["combate"]["fuera"][k])))[:128]
        bot = [{"label": b["texto"], "url": b["enlace"]} for b in (a["boton1"], a["boton2"]) if b["texto"] and b["enlace"]]
        act.pop("buttons", None)
        if bot:
            act["buttons"] = bot
        return act

    # ---- bucle -------------------------------------------------------------------------------------------------------
    def bucle(self, vueltas=None):
        ipc = Canal(self.ajustes["application_id"])
        ultimo, enviado, t_juego, t_partida, t_conex, avisado, visto_cerrado = "", 0.0, 0.0, 0.0, 0.0, None, False
        while vueltas is None or vueltas > 0:
            if vueltas is not None:
                vueltas -= 1
            if F_PARAR.exists():
                F_PARAR.unlink(missing_ok=True)
                break
            if F_REINICIAR.exists():  # para poder actualizarlo sin tocar nada
                F_REINICIAR.unlink(missing_ok=True)
                self.reiniciar = True
                break
            ahora = time.monotonic()
            try:
                if ahora - t_juego >= 5 or t_juego == 0:
                    t_juego = ahora
                    r, ini, _, _ = g.find_running_game(BASE["process_names"])
                    if r is not None:
                        if r and not self.jugando:
                            self.inicio = self._hora_de_inicio(ini, visto_cerrado)
                            anotar("Juego abierto desde las " + time.strftime("%H:%M", time.localtime(self.inicio)))
                            self.base = None
                        elif self.jugando and not r:
                            anotar("Juego cerrado")
                            retirar_script_viejo(self.ajustes)
                        self.jugando = bool(r)
                        visto_cerrado = visto_cerrado or not r
                self.leer_directo()
                if ahora - t_partida >= 10 or t_partida == 0:
                    t_partida = ahora
                    self.mirar_partida()
                with self.candado:
                    self._sesion()
                    act = self.montar()
                    self.actividad = act
                if act is None:
                    if ipc.connected:
                        ipc.poner(None)
                        ipc.close()
                        self.discord, ultimo = "en espera", ""
                else:
                    if ipc.connected and not ipc.check_connection():
                        self.discord, ultimo = "sin conectar", ""
                    if not ipc.connected and ahora - t_conex >= 10:
                        t_conex = ahora
                        if ipc.connect():
                            self.discord, self.usuario, ultimo = "conectado", (ipc.user or {}).get("display_name", ""), ""
                            anotar("Conectado a Discord")
                        else:
                            self.discord = "Discord cerrado"
                    firma = json.dumps(act, sort_keys=True)
                    if ipc.connected and firma != ultimo and ahora - enviado >= 4:
                        ok, error = ipc.poner(act)
                        enviado = ahora
                        ultimo = firma if ok or ipc.connected else ""
                        if error != avisado:
                            avisado = error
                            anotar("Discord ha aceptado la tarjeta" if ok else "Discord no acepta la tarjeta: " + error)
                        if ok:
                            escribir_json(DATOS / "ultima-tarjeta.json", act)
            except Exception as x:
                anotar("Fallo: %s: %s" % (type(x).__name__, x))
            time.sleep(2.0)
        if ipc.connected:
            ipc.poner(None)
            ipc.close()

    # ---- para el panel -----------------------------------------------------------------------------------------------
    def estado(self):
        with self.candado:
            live = self.directo()
            return {"version": VERSION, "jugando": self.jugando, "directo": live is not None, "live": live, "sesion": self.ses if live else None, "base": self.base, "est": self.est, "fallo": self.fallo_partida,
                    "discord": self.discord, "usuario": self.usuario, "actividad": self.actividad, "tarjeta": self.tarjeta, "tarjetas": len(self.lista), "ajustes": self.ajustes, "grupos": tarjetas.GRUPOS,
                    "resumen": self._resumen() if self.est else None, "historial": self.historial[-400:], "cancion": self._cancion(live), "clima": self._clima(live), "inicio": self.inicio, "ahora": time.time()}


# ---- panel web, solo en este ordenador ------------------------------------------------------------------------------
TIPOS = {".woff2": "font/woff2", ".ico": "image/x-icon", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8"}


def servidor(prog):
    puerto = prog.ajustes["puerto"]
    permitidos = {"127.0.0.1:%d" % puerto, "localhost:%d" % puerto}
    fijos = {"/" + f.relative_to(AQUI / "web").as_posix(): f for f in (AQUI / "web").rglob("*") if f.suffix in TIPOS}
    paginas = {"/": ("panel.html", "text/html; charset=utf-8"), "/obs": ("obs.html", "text/html; charset=utf-8")}

    class Peticion(BaseHTTPRequestHandler):
        def _manda(self, codigo, cuerpo, tipo="application/json; charset=utf-8", cache="no-store"):
            b = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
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
                f, tipo = paginas[ruta]
                self._manda(200, (AQUI / "web" / f).read_bytes(), tipo)
            elif ruta in fijos:
                fijo = fijos[ruta].suffix in (".woff2", ".ico")
                self._manda(200, fijos[ruta].read_bytes(), TIPOS[fijos[ruta].suffix], "max-age=86400" if fijo else "no-store")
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
            n = min(int(self.headers.get("Content-Length") or 0), 20000)
            try:
                d = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return self._manda(400, {"error": "datos"})
            if self.path == "/api/ajustes":
                with prog.candado:
                    prog.ajustes = validar(d, prog.ajustes)
                    escribir_json(F_AJUSTES, prog.ajustes)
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


# ---- instalar, parar y volver atrás ----------------------------------------------------------------------------------
class Unico:
    """Para que no haya dos copias abiertas a la vez."""

    def __init__(self):
        self.h = None

    def coger(self):
        if not WIN:
            return True
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateMutexW.restype, k.CreateMutexW.argtypes = wintypes.HANDLE, [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        h = k.CreateMutexW(None, False, "Local\\TREKFLAX_GTA6")
        if h and ctypes.get_last_error() == 183:
            k.CloseHandle(h)
            return False
        self.h = h
        return True

    def soltar(self):
        if self.h:
            import ctypes
            from ctypes import wintypes
            k = ctypes.windll.kernel32
            k.CloseHandle.argtypes = [wintypes.HANDLE]
            k.CloseHandle(self.h)
            self.h = None


def prioridad_baja():
    """El juego va primero: este programa cede el procesador."""
    if WIN:
        import ctypes
        from ctypes import wintypes
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = wintypes.HANDLE
        k.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)


def hilo_de_fondo():
    """La lectura de la partida va en el modo de fondo de Windows: solo usa lo que le sobra al juego."""
    if WIN:
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentThread.restype = wintypes.HANDLE
        k.SetThreadPriority.argtypes = [wintypes.HANDLE, ctypes.c_int]
        k.SetThreadPriority(k.GetCurrentThread(), 0x00010000)


def parar():
    c = Unico()
    if c.coger():
        c.soltar()
        F_PARAR.unlink(missing_ok=True)
        return True
    DATOS.mkdir(exist_ok=True)
    F_PARAR.write_text("parar", encoding="utf-8")
    for _ in range(40):
        time.sleep(0.25)
        if c.coger():
            c.soltar()
            F_PARAR.unlink(missing_ok=True)
            return True
    F_PARAR.unlink(missing_ok=True)
    return False


def arrancar():
    py = AQUI / "python" / "pythonw.exe"
    subprocess.Popen([str(py), str(AQUI / "trekflax_gta6.py")], cwd=str(AQUI), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True,
                     creationflags=getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))


def carpeta_anterior():
    return Path(os.environ.get("LOCALAPPDATA", "")) / "GTA6-Discord-RPC"


def retirar_script_viejo(a):
    """Con el juego cerrado, quita el script del mod de Discord anterior: el nuestro hace su trabajo. Queda guardado."""
    s = carpeta_mods(a) / "scripts"
    viejo, nuestro = s / "discord_rpc.luau", s / "trekflax_gta6.luau"
    try:
        if viejo.is_file() and nuestro.is_file():
            d = AQUI / "anterior"
            d.mkdir(exist_ok=True)
            shutil.move(str(viejo), str(d / "discord_rpc.quitado.luau"))
            anotar("Quitado el script del mod anterior")
    except OSError as x:
        anotar("No he podido quitar el script anterior: %s" % x)


def copiar_scripts(a):
    s = carpeta_mods(a) / "scripts"
    (s / "lib").mkdir(parents=True, exist_ok=True)
    (s / "lib" / "trekflax_gta6_datos.luau").write_bytes((AQUI / "juego" / "lib" / "trekflax_gta6_datos.luau").read_bytes())
    (s / "trekflax_gta6.luau").write_bytes((AQUI / "juego" / "trekflax_gta6.luau").read_bytes())


def instalar():
    a = cargar_ajustes()
    print("TREKFLAX GTA6", VERSION)
    print()
    mods = carpeta_mods(a)
    if not mods.is_dir():
        print("No encuentro la carpeta «mods» del juego.")
        print("Pon la carpeta TREKFLAX-GTA6 dentro de la carpeta donde está el juego, al lado de «mods», y abre Instalar.cmd otra vez.")
        return 1
    if not list(mods.glob("[Vv]ice[Ll]uau.asi")):
        print("Falta ViceHook con ViceLuau: sin él no se puede saber lo que haces en el juego.")
        print("Instálalo desde https://github.com/0x000NULL/vicehook/releases/latest y abre Instalar.cmd otra vez.")
        return 1
    import partida
    if not partida.hay_claves():
        print("- Bajando de GitHub el archivo que permite leer la partida (la cifra el juego)...")
        try:
            partida.bajar_claves()
            print("  Hecho")
        except Exception as x:
            print("  No se ha podido (%s). Funcionará sin estadísticas; ábrelo otra vez cuando tengas internet." % x)
    ini = g._windows_startup_dir()
    ant = carpeta_anterior()
    if ant.is_dir():
        print("- Tienes GTA VI Rich Presence: los dos a la vez se pisan, así que lo paro. Quitar.cmd lo vuelve a poner.")
        if g._stop_installed_instance(ant) != 0:
            print("  No responde: ciérralo tú a mano.")
        lnk = ini / "GTA6-Discord-RPC.lnk"
        if lnk.is_file():
            (AQUI / "anterior").mkdir(exist_ok=True)
            shutil.move(str(lnk), str(AQUI / "anterior" / lnk.name))
    copiar_scripts(a)
    print("- Script del juego puesto en", mods / "scripts")
    jugando, _, _, _ = g.find_running_game(BASE["process_names"])
    if not jugando:
        retirar_script_viejo(a)
    parar()
    py = str(AQUI / "python" / "pythonw.exe")
    g._create_windows_shortcut(ini / "TREKFLAX-GTA6.lnk", py, '"%s"' % (AQUI / "trekflax_gta6.py"), AQUI, show_cmd=7)
    arrancar()
    print("- En marcha. Arrancará solo con Windows y se activará al abrir el juego.")
    if jugando:
        print("- Tienes el juego abierto: ciérralo y ábrelo para que empiece a mandar datos.")
    time.sleep(3)
    abrir_panel(a)
    return 0


def quitar():
    a = cargar_ajustes()
    print("Quitando TREKFLAX GTA6")
    parar()
    ini = g._windows_startup_dir()
    (ini / "TREKFLAX-GTA6.lnk").unlink(missing_ok=True)
    s = carpeta_mods(a) / "scripts"
    copia = next((f for f in (AQUI.parent / "mods-apartados" / "discord-2.0.3" / "discord_rpc.luau", AQUI / "anterior" / "discord_rpc.quitado.luau") if f.is_file()), None)
    if copia:
        (s / "discord_rpc.luau").write_bytes(copia.read_bytes())
    for f in (s / "trekflax_gta6.luau", s / "lib" / "trekflax_gta6_datos.luau"):
        f.unlink(missing_ok=True)
    lnk, ant = AQUI / "anterior" / "GTA6-Discord-RPC.lnk", carpeta_anterior()
    if lnk.is_file():
        shutil.move(str(lnk), str(ini / lnk.name))
    if ant.is_dir():
        g._start_windows_background(ant, False)
    print("Hecho. La carpeta de este programa se puede borrar cuando quieras.")
    return 0


def abrir_panel(a):
    import webbrowser
    webbrowser.open("http://127.0.0.1:%d/" % a["puerto"])


def main():
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "--instalar":
        return instalar()
    if orden == "--quitar":
        return quitar()
    if orden == "--parar":
        print("Parado." if parar() else "No responde.")
        return 0
    if orden == "--arrancar":  # en segundo plano, sin abrir el panel
        parar()
        arrancar()
        return 0
    if orden == "--panel":
        c = Unico()
        if c.coger():  # no estaba en marcha
            c.soltar()
            arrancar()
            time.sleep(3)
        abrir_panel(cargar_ajustes())
        return 0
    c = Unico()
    if not c.coger():
        return 0
    F_PARAR.unlink(missing_ok=True)
    F_REINICIAR.unlink(missing_ok=True)
    prioridad_baja()
    anotar("Arranca la versión " + VERSION)
    p = Programa()
    if WIN:
        r, _, _, _ = g.find_running_game(BASE["process_names"])
        if r is False:
            retirar_script_viejo(p.ajustes)
    web = servidor(p)
    try:
        p.bucle()
    finally:
        anotar("Se reinicia" if p.reiniciar else "Se para")
        if web:
            web.shutdown()
            web.server_close()
        c.soltar()
    if p.reiniciar and WIN:
        arrancar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
