"""Servidor local para el dashboard Angular. Solo biblioteca estándar.

Uso:  python3 servidor.py            (escucha en http://localhost:8765)

Endpoints:
  GET  /api/salud                 → {"ok": true}
  GET  /api/config                → config/variantes.json
  PUT  /api/config                → guarda config/variantes.json (deja copia en config/variantes.backup.json)
  GET  /api/datos                 → las 72 cartas (v1.4, mismas que v1.3) y las 8 Conquistas
  POST /api/simular               → {variantes, jugadores, partidas, semilla} inicia una corrida en segundo plano
  GET  /api/simular/estado        → estado y progreso de la corrida
  GET  /api/resultados            → salida/resumen.json de la última corrida
  POST /api/narrar                → {variante, jugadores, conquista, semilla} narra una partida
  GET  /reporte                   → salida/reporte.html
"""
import json
import shutil
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from migajeros.config import RAIZ, cargar_cartas, cargar_config, cargar_conquistas, limpiar_config

PUERTO = 8765
CONFIG = RAIZ / "config" / "variantes.json"
SALIDA = RAIZ / "salida"

MESA = {"actual": None}  # partida interactiva en curso (pestaña "Jugar" del tablero)

estado = {"estado": "libre", "progreso": 0, "total": 0, "mensaje": "", "inicio": None, "fin": None, "partidas": 0}
candado = threading.Lock()


def correr_simulacion(params):
    from migajeros.reporte import generar_html, guardar_csv
    from migajeros.resumen import construir, guardar
    from migajeros.simulador import correr

    def progreso(i, total):
        estado.update(progreso=i, total=total)

    try:
        filas, sim, variantes = correr(params.get("variantes") or None, params.get("jugadores") or None,
                                       params.get("partidas") or None, params.get("semilla"), None, progreso)
        SALIDA.mkdir(exist_ok=True)
        guardar_csv(filas, SALIDA / "resultados.csv")
        jugadores = sorted({f["jugadores"] for f in filas})
        generar_html(filas, variantes, jugadores, SALIDA / "reporte.html")
        guardar(construir(filas, variantes, {
            "jugadores": jugadores,
            "partidas": params.get("partidas") or sim["partidas_por_escala"],
            "semilla": sim["semilla"] if params.get("semilla") is None else params.get("semilla"),
        }), SALIDA / "resumen.json")
        estado.update(estado="terminado", fin=time.time(), partidas=len(filas),
                      mensaje=f"{len(filas)} partidas en {time.time() - estado['inicio']:.0f} s")
    except SystemExit as e:
        estado.update(estado="error", mensaje=str(e), fin=time.time())
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        estado.update(estado="error", mensaje=f"{type(e).__name__}: {e}", fin=time.time())


class Manejador(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json(self, datos, codigo=200):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self._cors()
        self.end_headers()
        self.wfile.write(cuerpo)

    def _leer_json(self):
        largo = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(largo) or b"{}")

    def log_message(self, fmt, *args):
        if "/api/simular/estado" not in (args[0] if args else ""):
            super().log_message(fmt, *args)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        ruta = self.path.split("?")[0]
        if ruta == "/api/salud":
            return self._json({"ok": True})
        if ruta == "/api/config":
            return self._json(json.loads(CONFIG.read_text(encoding="utf-8")))
        if ruta == "/api/datos":
            return self._json({"cartas": cargar_cartas(), "conquistas": cargar_conquistas()})
        if ruta == "/api/exportar":
            from migajeros import paquetes
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(self.path).query)
            try:
                if q.get("set"):
                    paquete = paquetes.leer_set(q["set"][0])
                else:
                    paquete = paquetes.armar(q.get("nombre", ["Configuración actual"])[0])
            except ValueError as e:
                return self._json({"error": str(e)}, 404)
            cuerpo = json.dumps(paquete, ensure_ascii=False, indent=2).encode("utf-8")
            archivo = "migajeros-" + paquetes.slug(paquete.get("nombre") or "config") + ".json"
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="{archivo}"')
            self.send_header("Content-Length", str(len(cuerpo)))
            self._cors()
            self.end_headers()
            return self.wfile.write(cuerpo)
        if ruta == "/api/sets":
            from migajeros import paquetes
            return self._json({"sets": paquetes.listar_sets(), "actual": paquetes.resumen(paquetes.armar())})
        if ruta == "/api/mesa/estado":
            mesa = MESA["actual"]
            if not mesa:
                return self._json({"activa": False})
            ver_todo = "ver_todo=1" in self.path
            ver_turno = "ver_turno=1" in self.path  # el jugador del turno pidió ver sus cartas
            return self._json(dict(mesa.estado(ver_todo, ver_turno), activa=True))
        if ruta == "/api/simular/estado":
            return self._json(estado)
        if ruta == "/api/resultados":
            archivo = SALIDA / "resumen.json"
            if not archivo.exists():
                return self._json({"error": "Todavía no hay resultados. Corré una simulación."}, 404)
            return self._json(json.loads(archivo.read_text(encoding="utf-8")))
        if ruta == "/reporte":
            archivo = SALIDA / "reporte.html"
            if archivo.exists():
                cuerpo = archivo.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                return self.wfile.write(cuerpo)
        return self._json({"error": "no encontrado"}, 404)

    def do_PUT(self):
        if self.path == "/api/config":
            try:
                datos = self._leer_json()
                for clave in ("simulacion", "base", "variantes"):
                    if clave not in datos:
                        raise ValueError(f"falta la sección '{clave}'")
                shutil.copy(CONFIG, CONFIG.with_name("variantes.backup.json"))
                datos = limpiar_config(datos)  # descarta parámetros de reglamentos viejos (escalado, version_cartas...)
                CONFIG.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
                cargar_config()  # valida que se pueda leer
                return self._json({"ok": True})
            except Exception as e:  # noqa: BLE001
                return self._json({"error": str(e)}, 400)
        return self._json({"error": "no encontrado"}, 404)

    def do_POST(self):
        if self.path.startswith("/api/sets/") or self.path == "/api/importar":
            from migajeros import paquetes
            p = self._leer_json()
            try:
                if self.path == "/api/sets/guardar":
                    return self._json({"ok": True, "archivo": paquetes.guardar_set(p.get("nombre", ""), p.get("descripcion", ""))})
                if self.path == "/api/sets/cargar":
                    paquetes.aplicar(paquetes.leer_set(p.get("archivo", "")))
                    return self._json({"ok": True})
                if self.path == "/api/sets/borrar":
                    paquetes.borrar_set(p.get("archivo", ""))
                    return self._json({"ok": True})
                if self.path == "/api/importar":
                    paquete = p.get("paquete")
                    paquetes.validar(paquete)
                    archivo = paquetes.importar_como_set(paquete, p.get("nombre")) if p.get("guardar_como_set", True) else None
                    if p.get("aplicar"):
                        paquetes.aplicar(paquete)
                    return self._json({"ok": True, "archivo": archivo, "resumen": paquetes.resumen(paquete)})
            except ValueError as e:
                return self._json({"error": str(e)}, 400)
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                return self._json({"error": f"{type(e).__name__}: {e}"}, 400)
            return self._json({"error": "no encontrado"}, 404)
        if self.path == "/api/mesa/nueva":
            from migajeros.mesa import Mesa
            p = self._leer_json()
            try:
                if MESA["actual"]:
                    MESA["actual"].cerrar()
                MESA["actual"] = Mesa(p.get("variante") or "v1_6_oficial", p.get("jugadores") or [], p.get("conquista") or None,
                                      p.get("semilla"), bool(p.get("pausa_ia", True)), bool(p.get("sortear")))
            except Exception as e:  # noqa: BLE001
                return self._json({"error": str(e)}, 400)
            return self._json({"ok": True})
        if self.path == "/api/mesa/responder":
            p = self._leer_json()
            mesa = MESA["actual"]
            if not mesa or not mesa.responder(p.get("id"), p.get("respuesta")):
                return self._json({"error": "No hay una pregunta con ese número (¿ya se respondió?)"}, 409)
            time.sleep(0.05)  # deja avanzar la partida hasta la próxima pregunta
            return self._json({"ok": True})
        if self.path == "/api/mesa/cerrar":
            if MESA["actual"]:
                MESA["actual"].cerrar()
                MESA["actual"] = None
            return self._json({"ok": True})
        if self.path == "/api/simular":
            with candado:
                if estado["estado"] == "corriendo":
                    return self._json({"error": "Ya hay una simulación corriendo"}, 409)
                params = self._leer_json()
                estado.update(estado="corriendo", progreso=0, total=1, mensaje="", inicio=time.time(), fin=None, partidas=0)
                threading.Thread(target=correr_simulacion, args=(params,), daemon=True).start()
            return self._json({"ok": True})
        if self.path == "/api/narrar":
            from migajeros.simulador import una_partida
            p = self._leer_json()
            sim, variantes = cargar_config()
            nombre = p.get("variante") or "v1_6_oficial"
            if nombre not in variantes:
                return self._json({"error": f"variante desconocida: {nombre}"}, 400)
            semilla = p.get("semilla")
            semilla = int(time.time()) if semilla in (None, "") else semilla
            try:
                res, lineas = una_partida(variantes[nombre], sim, int(p.get("jugadores") or 4), semilla,
                                          narrar=True, conquista_id=p.get("conquista") or None)
            except Exception as e:  # noqa: BLE001
                return self._json({"error": str(e)}, 400)
            turnos = res.pop("turnos_narrados", [])
            return self._json({"resultado": res, "lineas": lineas, "turnos": turnos, "semilla": semilla})
        return self._json({"error": "no encontrado"}, 404)


if __name__ == "__main__":
    servidor = ThreadingHTTPServer(("127.0.0.1", PUERTO), Manejador)
    print(f"Servidor de Migajeros en http://localhost:{PUERTO}  (Ctrl+C para cortar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
