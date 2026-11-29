"""Armado del mazo común escalado según la cantidad de jugadores."""
from dataclasses import dataclass, field
import random


@dataclass(frozen=True)
class Carta:
    uid: int
    id: str
    nombre: str
    familia: str
    etiquetas: tuple = field(default_factory=tuple)
    sub: str = ""  # v1.2: variante de una carta con el mismo título (ej. las 4 Darse Cuenta)

    @property
    def es_red_flag(self):
        return "SENAL" in self.etiquetas

    def cumple(self, requisito):
        """requisito: familia ('ATENCION') o etiqueta(s) ('ELOGIO|PUBLICO')."""
        opciones = requisito.split("|")
        return self.familia in opciones or any(e in opciones for e in self.etiquetas)


def armar_mazo(cartas_def, jugadores, escalado=None):
    """escalado (opcional): {"red_flags": {"3": 5, ...}, "darse_cuenta": {...}} fija cuántas copias entran.
    Se toman primero las copias de menor icono (3+, luego 4+, 5+, 6), como en la caja."""
    escalado = escalado or {}
    grupos = {"red_flags": lambda c: "SENAL" in c["etiquetas"], "darse_cuenta": lambda c: c["id"] == "darse_cuenta"}
    elegidas = []  # (minimo, orden, def)
    for orden, c in enumerate(cartas_def):
        for minimo in c["escala"]:
            elegidas.append((minimo, orden, c))
    mazo_def = []
    for nombre, es in grupos.items():
        copias = sorted([e for e in elegidas if es(e[2])], key=lambda e: (e[0], e[1]))
        tope = escalado.get(nombre, {}).get(str(jugadores))
        if tope is None:
            mazo_def += [e for e in copias if e[0] <= jugadores]
        else:
            mazo_def += copias[:tope]
    mazo_def += [e for e in elegidas if e[0] <= jugadores and not any(es(e[2]) for es in grupos.values())]
    mazo_def.sort(key=lambda e: e[1])
    return [Carta(uid, c["id"], c["nombre"], c["familia"], tuple(c["etiquetas"]), c.get("sub", ""))
            for uid, (_, _, c) in enumerate(mazo_def)]


def barajar(mazo, rng: random.Random):
    rng.shuffle(mazo)
    return mazo
