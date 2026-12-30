# -*- coding: utf-8 -*-
"""Saber si estás en GTAHUB sin tocar el juego: solo mira qué programas hay abiertos y lee el registro que FiveM escribe en tu disco."""
import os
import re
import sys
import time
from pathlib import Path

WIN = sys.platform == "win32"
_MS = re.compile(rb"^\[\s*(\d+)\]")
_FECHA = re.compile(r"CitizenFX_log_(\d{4}-\d{2}-\d{2}T\d{6})\.log$")
MINIMO = 120  # una entrada de menos de 2 minutos no cuenta como sesión


def abierto():
    """True si FiveM está abierto. Solo lista nombres, no abre el proceso. None si no se ha podido mirar."""
    try:
        return any(n.lower().startswith("fivem") for n in _procesos())
    except Exception:
        return None


def _procesos():
    if not WIN:
        for p in Path("/proc").glob("[0-9]*/cmdline"):
            try:
                yield os.path.basename(p.read_bytes().split(b"\0")[0].decode("utf-8", "replace"))
            except OSError:
                continue
        return
    import ctypes
    from ctypes import wintypes

    class E32(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t), ("mod", wintypes.DWORD), ("hilos", wintypes.DWORD),
                    ("padre", wintypes.DWORD), ("prio", ctypes.c_long), ("flags", wintypes.DWORD), ("nombre", ctypes.c_wchar * 260)]

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateToolhelp32Snapshot.restype, k.CreateToolhelp32Snapshot.argtypes = wintypes.HANDLE, [wintypes.DWORD, wintypes.DWORD]
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(E32)]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    h = k.CreateToolhelp32Snapshot(2, 0)
    if h in (None, wintypes.HANDLE(-1).value):
        raise OSError("sin lista de procesos")
    try:
        e = E32()
        e.dwSize = ctypes.sizeof(E32)
        sigue = k.Process32FirstW(h, ctypes.byref(e))
        while sigue:
            yield e.nombre
            sigue = k.Process32NextW(h, ctypes.byref(e))
    finally:
        k.CloseHandle(h)


def carpeta(ajuste=""):
    if ajuste:
        return Path(ajuste)
    return Path(os.environ.get("LOCALAPPDATA", "")) / "FiveM" / "FiveM.app" / "logs"


def registros(ajuste=""):
    try:
        return sorted(f for f in carpeta(ajuste).iterdir() if _FECHA.search(f.name))
    except OSError:
        return []


class Registro:
    """Un registro de FiveM. leer() sigue por donde iba."""

    def __init__(self, ruta):
        self.ruta = Path(ruta)
        self.base = time.mktime(time.strptime(_FECHA.search(self.ruta.name).group(1), "%Y-%m-%dT%H%M%S"))
        self.pos, self.resto, self.ms = 0, b"", 0
        self.estado, self.hub, self.sesiones = "menu", False, []  # menu, conectando, cargando, dentro

    def leer(self):
        try:
            with open(self.ruta, "rb") as f:
                f.seek(self.pos)
                while True:
                    b = f.read(1 << 20)
                    if not b:
                        break
                    self.pos += len(b)
                    lineas = (self.resto + b).split(b"\n")
                    self.resto = lineas.pop()[-20000:]
                    for l in lineas:
                        self._linea(l)
        except OSError:
            pass
        return self

    @property
    def abierta(self):
        return self.sesiones[-1] if self.sesiones and self.sesiones[-1]["fin"] is None else None

    def _cerrar(self):
        if self.abierta:
            self.abierta["fin"] = self.base + self.ms / 1000

    def _linea(self, l):
        m = _MS.match(l)
        if not m:
            return
        ms = int(m.group(1))
        if b"OnConnectionProgress: Requesting server variables" in l or b"OnConnectionProgress: Handshaking" in l and self.abierta:
            self._cerrar()
            self.estado, self.hub = "conectando", False
        elif b"Required resources:" in l:
            self.hub = b"gtahub" in l.lower()
        elif b"Received connectOK" in l:
            self._cerrar()
            self.estado = "cargando"
            self.sesiones.append({"inicio": self.base + ms / 1000, "fin": None, "hub": self.hub})
        elif self.estado == "cargando" and b"Done running INIT_SESSION init functions" in l:
            self.estado = "dentro"
        elif b"SHUTDOWN_SESSION" in l or b"OnConnectionError" in l:
            self._cerrar()
            self.estado = "menu"
        self.ms = max(self.ms, ms)

    def terminadas(self, fin=None):
        """Las sesiones de GTAHUB de este registro. La última acaba en la última línea, o en «fin» si se sabe mejor."""
        r = []
        for s in self.sesiones:
            f = s["fin"] if s["fin"] is not None else max(self.base + self.ms / 1000, fin or 0)
            if s["hub"] and f - s["inicio"] >= MINIMO:
                r.append({"inicio": int(s["inicio"]), "fin": int(f)})
        return r
