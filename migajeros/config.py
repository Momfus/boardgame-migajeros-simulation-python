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


def cargar_config(ruta="config/variantes.json"):
    datos = _leer(ruta)
    variantes = {n: _mezclar(datos["base"], c) for n, c in datos["variantes"].items()}
    return datos["simulacion"], variantes


ARCHIVOS_CARTAS = {"v1_1": "data/cartas.json", "v1_2": "data/cartas_v1_2.json", "v1_3": "data/cartas_v1_3.json"}


def cargar_cartas(version="v1_1"):
    """Cartas del mazo común según la versión del reglamento ('v1_1' = GDD original, 'v1_2', 'v1_3')."""
    return _leer(ARCHIVOS_CARTAS.get(version or "v1_1", ARCHIVOS_CARTAS["v1_1"]))["cartas"]


CLAVES_SIN_APLANAR = {"escalado"}  # estos dicts por jugadores los resuelve armar_mazo


def _es_por_jugadores(v):
    return isinstance(v, dict) and v and all(k in {"3", "4", "5", "6"} for k in v)


def resolver_por_jugadores(reglas, n):
    """Devuelve una copia de las reglas donde todo valor {"3":..,"4":..,"5":..,"6":..} se reemplaza
    por el de la escala n (v1.2: parámetros por cantidad de jugadores). 'escalado' queda intacto."""
    def r(v, clave=None):
        if clave in CLAVES_SIN_APLANAR:
            return copy.deepcopy(v)
        if _es_por_jugadores(v):
            return v.get(str(n), next(iter(v.values())))
        if isinstance(v, dict):
            return {k: r(x, k) for k, x in v.items()}
        return v
    return r(reglas)


def cargar_conquistas():
    return _leer("data/conquistas.json")["conquistas"]
