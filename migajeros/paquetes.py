"""Paquetes de configuración: un solo .json con TODO lo que define el juego que se simula.

Formato (formato "migajeros-config", versión 1):
  {
    "formato": "migajeros-config", "version": 1,
    "nombre": "Mi set", "descripcion": "...", "creado": "2026-11-28T20:30:00",
    "config": { ... config/variantes.json completo (reglas base, variantes, bots, simulación) ... },
    "datos":  { "cartas_v1_3.json": {...}, "conquistas.json": {...} }
  }

Sirve para:
  - exportar la configuración actual y abrirla en otra computadora (importar),
  - guardar "sets de reglas" con nombre en sets/<nombre>.json e ir alternando entre ellos.
"""
import json
import re
import shutil
from datetime import datetime

from .config import RAIZ, cargar_cartas, cargar_config, cargar_conquistas, limpiar_config

FORMATO = "migajeros-config"
# Únicos archivos de datos vigentes. Los de reglamentos viejos (cartas.json v1.1, cartas_v1_2.json) se ignoran al importar.
ARCHIVOS_DATOS = ("cartas_v1_3.json", "conquistas.json")
CONFIG = RAIZ / "config" / "variantes.json"
DATOS = RAIZ / "data"
SETS = RAIZ / "sets"
RESPALDO = RAIZ / "config" / "respaldo"


def _leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def _escribir(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def slug(nombre):
    s = re.sub(r"[^\w\- ]", "", nombre, flags=re.UNICODE).strip().replace(" ", "_")
    if not s:
        raise ValueError("El nombre no puede estar vacío")
    return s[:60]


def armar(nombre="Configuración actual", descripcion=""):
    """Paquete con la configuración que está activa ahora."""
    return {
        "formato": FORMATO, "version": 1, "nombre": nombre, "descripcion": descripcion,
        "creado": datetime.now().isoformat(timespec="seconds"),
        "config": _leer(CONFIG),
        "datos": {n: _leer(DATOS / n) for n in ARCHIVOS_DATOS},
    }


def normalizar_cartas(contenido):
    """Pasa el formato viejo ("escala": [3, 3, 4]) al vigente ("copias": 3): el mazo ya no escala."""
    for c in contenido.get("cartas", []):
        if "escala" in c:
            c.setdefault("copias", len(c.pop("escala")))
    return contenido


def validar(paquete):
    if not isinstance(paquete, dict) or paquete.get("formato") != FORMATO:
        raise ValueError("El archivo no es una configuración de Migajeros (falta \"formato\": \"migajeros-config\")")
    cfg = paquete.get("config")
    if not isinstance(cfg, dict) or not all(k in cfg for k in ("simulacion", "base", "variantes")):
        raise ValueError("Falta la sección config (simulacion, base, variantes)")
    datos = paquete.get("datos") or {}
    for nombre, contenido in datos.items():
        if not re.fullmatch(r"[\w\-]+\.json", nombre):
            raise ValueError(f"Nombre de archivo de datos inválido: {nombre}")
        if nombre.startswith("cartas") and not isinstance(contenido.get("cartas"), list):
            raise ValueError(f"{nombre} no tiene la lista de cartas")
        if nombre == "conquistas.json" and not isinstance(contenido.get("conquistas"), list):
            raise ValueError("conquistas.json no tiene la lista de Conquistas")
    return True


def resumen(paquete):
    cfg = paquete.get("config", {})
    datos = paquete.get("datos", {})
    cartas = {n: sum(c.get("copias", len(c.get("escala", []))) for c in d.get("cartas", []))
              for n, d in datos.items() if n in ARCHIVOS_DATOS and n.startswith("cartas")}
    return {
        "nombre": paquete.get("nombre", ""), "descripcion": paquete.get("descripcion", ""), "creado": paquete.get("creado", ""),
        "variantes": list(cfg.get("variantes", {})),
        "cartas": cartas, "conquistas": len(datos.get("conquistas.json", {}).get("conquistas", [])),
    }


def aplicar(paquete):
    """Reemplaza la configuración activa por la del paquete. Antes guarda un respaldo en config/respaldo/."""
    validar(paquete)
    sello = datetime.now().strftime("%Y%m%d-%H%M%S")
    copia = armar("Respaldo automático", "Antes de aplicar " + paquete.get("nombre", ""))
    _escribir(RESPALDO / f"antes-de-aplicar-{sello}.json", copia)
    previos = {"config": CONFIG.read_text(encoding="utf-8"),
               "datos": {p.name: p.read_text(encoding="utf-8") for p in DATOS.glob("*.json")}}
    try:
        _escribir(CONFIG, limpiar_config(paquete["config"]))
        for nombre, contenido in (paquete.get("datos") or {}).items():
            if nombre in ARCHIVOS_DATOS:
                _escribir(DATOS / nombre, normalizar_cartas(contenido) if nombre.startswith("cartas") else contenido)
        # chequeo: que se pueda leer todo
        cargar_config()
        cargar_conquistas()
        cartas = cargar_cartas()
        total = sum(int(c.get("copias", 0)) for c in cartas)
        if total != 72:
            raise ValueError(f"El mazo tiene que tener 72 cartas (tiene {total}). El mazo es fijo en toda escala.")
    except Exception:
        CONFIG.write_text(previos["config"], encoding="utf-8")
        for nombre, txt in previos["datos"].items():
            (DATOS / nombre).write_text(txt, encoding="utf-8")
        raise
    shutil.copy(CONFIG, CONFIG.with_name("variantes.backup.json"))
    return True


# ------------------------------------------------------------------ sets con nombre
def listar_sets():
    salida = []
    for p in sorted(SETS.glob("*.json")):
        try:
            salida.append(dict(resumen(_leer(p)), archivo=p.stem))
        except Exception:  # noqa: BLE001
            continue
    return sorted(salida, key=lambda s: s.get("creado", ""), reverse=True)


def guardar_set(nombre, descripcion=""):
    paquete = armar(nombre, descripcion)
    _escribir(SETS / f"{slug(nombre)}.json", paquete)
    return slug(nombre)


def leer_set(archivo):
    p = SETS / f"{slug(archivo)}.json"
    if not p.exists():
        raise ValueError(f"No existe el set «{archivo}»")
    return _leer(p)


def importar_como_set(paquete, nombre=None):
    validar(paquete)
    paquete = dict(paquete, nombre=nombre or paquete.get("nombre") or "Importado")
    _escribir(SETS / f"{slug(paquete['nombre'])}.json", paquete)
    return slug(paquete["nombre"])


def borrar_set(archivo):
    p = SETS / f"{slug(archivo)}.json"
    if p.exists():
        p.unlink()
