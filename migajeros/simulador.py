"""Corre lotes de partidas (opcionalmente en paralelo) y devuelve una fila por partida."""
import os
import random
from concurrent.futures import ProcessPoolExecutor

from .config import cargar_cartas, cargar_config, cargar_conquistas
from .motor import Partida


def sortear_perfiles(rng, poblacion, n):
    nombres = [k for k, v in poblacion.items() if v > 0]
    pesos = [poblacion[k] for k in nombres]
    return rng.choices(nombres, weights=pesos, k=n)


def elegir_conquista(rng, conquistas, reglas):
    elegida = reglas.get("conquista", "aleatoria")
    if elegida == "aleatoria":
        return rng.choice(conquistas)
    return next(c for c in conquistas if c["id"] == elegida)


def una_partida(reglas, sim, n, semilla, narrar=False, conquista_id=None):
    rng = random.Random(semilla)
    conquistas = cargar_conquistas()
    if conquista_id:
        reglas = dict(reglas, conquista=conquista_id)
    conq = elegir_conquista(rng, conquistas, reglas)
    perfiles = sortear_perfiles(rng, sim["poblacion"], n)
    p = Partida(reglas, cargar_cartas(), conq, perfiles, sim["perfiles"], rng,
                narrar=narrar)
    res = p.jugar()
    if narrar:  # turno a turno, para el tablero (Partida narrada)
        res["turnos_narrados"] = p.turnos_narrados
        res["conquista_nombre"] = conq["nombre"]
        res["meta"] = p.r["meta_migajas"]
    return res, p.lineas


def _lote(args):
    nombre, reglas, sim, n, desde, hasta, semilla = args
    filas = []
    for k in range(desde, hasta):
        res, _ = una_partida(reglas, sim, n, f"{semilla}-{nombre}-{n}-{k}")
        res.update(variante=nombre, jugadores=n, partida=k)
        filas.append(res)
    return filas


def correr(variantes_sel=None, jugadores=None, partidas=None, semilla=None, procesos=None, progreso=None):
    sim, variantes = cargar_config()
    nombres = variantes_sel or list(variantes)
    faltan = [v for v in nombres if v not in variantes]
    if faltan:
        raise SystemExit(f"Variantes desconocidas: {', '.join(faltan)}. Disponibles: {', '.join(variantes)}")
    jugadores = jugadores or sim["jugadores"]
    partidas = partidas or sim["partidas_por_escala"]
    semilla = sim["semilla"] if semilla is None else semilla
    procesos = sim.get("procesos", 0) if procesos is None else procesos
    procesos = procesos or os.cpu_count() or 1

    tareas, paso = [], 25
    for v in nombres:
        for n in jugadores:
            for d in range(0, partidas, paso):
                tareas.append((v, variantes[v], sim, n, d, min(d + paso, partidas), semilla))
    filas = []
    if procesos == 1:
        for i, t in enumerate(tareas):
            filas += _lote(t)
            if progreso:
                progreso(i + 1, len(tareas))
    else:
        with ProcessPoolExecutor(max_workers=procesos) as ex:
            for i, f in enumerate(ex.map(_lote, tareas)):
                filas += f
                if progreso:
                    progreso(i + 1, len(tareas))
    return filas, sim, {v: variantes[v] for v in nombres}
