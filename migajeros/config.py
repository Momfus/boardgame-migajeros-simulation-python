"""Carga de datos y variantes. Cada variante hereda de 'base' (merge profundo)."""
import copy
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _leer(ruta):
    with open(RAIZ / ruta, encoding="utf-8") as f:
        return json.load(f)


def _mezclar(base, cambios):
    salida = copy.deepcopy(base)
    for clave, valor in cambios.items():
        if isinstance(valor, dict) and isinstance(salida.get(clave), dict):
            salida[clave] = _mezclar(salida[clave], valor)
        else:
            salida[clave] = valor
    return salida


# Parámetros de reglamentos viejos o variantes descartadas: ya no existen en las reglas v1.3.
# Si aparecen en una configuración importada o vieja, se ignoran.
CLAVES_OBSOLETAS = {
    "escalado",                  # mazo escalado por jugadores (v1.1): el mazo es fijo de 72
    "version_cartas",            # cartas v1.1 / v1.2: solo existe v1.3
    "banco_vacio_corona",        # v1.2: Banco vacío coronaba al líder
    "banco_sin_fondos",          # v1.3: siempre paga el líder
    "impuesto_lider",            # corte al líder: probado y no adoptado
    "bono_trato_activo",         # el activo no cobra Bono de Trato
    "bono_trato_cartas_socio",   # Bono de Trato en cartas: descartado en v1.2
    "bono_trato_solo_si_menos",
    "renta_por_monton",          # la renta es +1 en total
    "crisis_solo_por_capricho",  # la Crisis la dispara cualquier causa
    "capricho_gasta_accion",     # cumplir un Capricho siempre gasta una acción
    "te_hace_caso_cartas",       # «Te hace caso» de v1.1: reemplazado por Negarse / Aceptar
}
CLAVES_OBSOLETAS_DC = {"prohibido_lider"}  # siempre: el líder no puede salir


def _sin_obsoletas(reglas):
    r = {k: v for k, v in reglas.items() if k not in CLAVES_OBSOLETAS and k.lstrip("_") not in CLAVES_OBSOLETAS}
    if isinstance(r.get("darse_cuenta"), dict):
        r["darse_cuenta"] = {k: v for k, v in r["darse_cuenta"].items() if k.lstrip("_") not in CLAVES_OBSOLETAS_DC}
    return r


def limpiar_config(datos):
    """Copia de config/variantes.json sin los parámetros obsoletos (en base y en cada variante)."""
    datos = copy.deepcopy(datos)
    datos["base"] = _sin_obsoletas(datos.get("base", {}))
    datos["variantes"] = {n: _sin_obsoletas(v) for n, v in datos.get("variantes", {}).items()}
    return datos


def cargar_config(ruta="config/variantes.json"):
    datos = limpiar_config(_leer(ruta))
    variantes = {n: _mezclar(datos["base"], c) for n, c in datos["variantes"].items()}
    return datos["simulacion"], variantes


ARCHIVO_CARTAS = "data/cartas_v1_3.json"


def cargar_cartas():
    """Las 72 cartas del mazo común del reglamento vigente (v1.3)."""
    return _leer(ARCHIVO_CARTAS)["cartas"]


def _es_por_jugadores(v):
    return isinstance(v, dict) and v and all(k in {"3", "4", "5", "6"} for k in v)


def resolver_por_jugadores(reglas, n):
    """Devuelve una copia de las reglas donde todo valor {"3":..,"4":..,"5":..,"6":..} se reemplaza
    por el de la escala n (parámetros por cantidad de jugadores; el mazo no cambia)."""
    def r(v):
        if _es_por_jugadores(v):
            return v.get(str(n), next(iter(v.values())))
        if isinstance(v, dict):
            return {k: r(x) for k, x in v.items()}
        return v
    return r(reglas)


def cargar_conquistas():
    return _leer("data/conquistas.json")["conquistas"]
