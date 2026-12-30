# -*- coding: utf-8 -*-
"""Conexión con el Discord de este ordenador, en su propio hilo para que nunca pare al resto."""
import json
import os
import socket
import struct
import sys
import threading
import time

WIN = sys.platform == "win32"


class _Tubo:
    def __init__(self, n):
        if WIN:
            self.f = open(r"\\.\pipe\discord-ipc-%d" % n, "r+b", buffering=0)
            self._leer, self._mandar, self.cerrar = self.f.read, self.f.write, self.f.close
        else:
            self.f = socket.socket(socket.AF_UNIX)
            self.f.connect(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "discord-ipc-%d" % n))
            self._leer, self._mandar, self.cerrar = self.f.recv, self.f.sendall, self.f.close

    def manda(self, op, d):
        b = json.dumps(d).encode("utf-8")
        self._mandar(struct.pack("<II", op, len(b)) + b)

    def _justo(self, n):
        b = b""
        while len(b) < n:
            x = self._leer(n - len(b))
            if not x:
                raise ConnectionError("Discord ha cerrado la conexión")
            b += x
        return b

    def recibe(self):
        while True:
            op, n = struct.unpack("<II", self._justo(8))
            d = json.loads(self._justo(min(n, 1 << 20)) or b"{}")
            if op == 3:
                self.manda(4, d)
                continue
            return op, d


class Discord(threading.Thread):
    def __init__(self, anotar):
        super().__init__(daemon=True)
        self.anotar, self.app, self.quiero = anotar, "", None
        self.estado, self.usuario, self.puesta, self.acabar = "espera", "", None, False

    def _conecta(self):
        for n in range(10):
            try:
                t = _Tubo(n)
            except OSError:
                continue
            try:
                t.manda(0, {"v": 1, "client_id": self.app})
                op, d = t.recibe()
            except (OSError, ValueError):
                t.cerrar()
                continue
            if op == 2:
                t.cerrar()
                self.estado = "id"
                self.anotar("Discord no reconoce el ID de la aplicación: %s" % d.get("message"))
                return None
            self.usuario = ((d.get("data") or {}).get("user") or {}).get("global_name") or ""
            self.estado = "conectado"
            self.anotar("Conectado a Discord")
            return t
        self.estado = "cerrado"
        return None

    def _pon(self, t, act):
        t.manda(1, {"cmd": "SET_ACTIVITY", "args": {"pid": os.getpid(), "activity": act}, "nonce": str(time.time_ns())})
        op, d = t.recibe()
        if op == 2:
            raise ConnectionError(d.get("message"))
        return str((d.get("data") or {}).get("message"))[:300] if d.get("evt") == "ERROR" else ""

    def run(self):
        t, app, firma, espera, avisado = None, "", None, 0.0, None
        while True:
            time.sleep(1.0)
            quiero = None if self.acabar else self.quiero
            try:
                if t and (app != self.app or quiero is None):
                    try:
                        self._pon(t, None)
                    finally:
                        t.cerrar()
                        t, self.puesta, firma, self.estado = None, None, None, "espera"
                if self.acabar:
                    return
                if not self.app:
                    self.estado = "falta"
                    continue
                if quiero is None:
                    if self.estado not in ("id",) or app != self.app:
                        self.estado = "espera"
                    continue
                if not t:
                    if time.monotonic() < espera and app == self.app:
                        continue
                    espera, app = time.monotonic() + 10, self.app
                    t, firma = self._conecta(), None
                    if self.estado == "id":
                        espera = time.monotonic() + 60
                    if not t:
                        continue
                f = json.dumps(quiero, sort_keys=True)
                if f != firma:
                    e = self._pon(t, quiero)
                    firma, self.puesta = f, None if e else quiero
                    if e != avisado:
                        avisado = e
                        self.anotar("Discord no acepta la tarjeta: " + e if e else "Discord ha aceptado la tarjeta")
                    time.sleep(3)
            except Exception as x:
                self.anotar("Discord: %s: %s" % (type(x).__name__, x))
                try:
                    t and t.cerrar()
                except OSError:
                    pass
                t, firma, self.puesta, self.estado = None, None, None, "cerrado"
