"""Armado del mazo común: siempre las 72 cartas completas (reglamento v1.4, mazo fijo en toda escala)."""
from dataclasses import dataclass, field
import random

CARTAS_MAZO = 72
RED_FLAGS_MAZO = 9
DARSE_CUENTA_MAZO = 4


@dataclass(frozen=True)
class Carta:
    uid: int
    id: str
    nombre: str
    familia: str
    etiquetas: tuple = field(default_factory=tuple)
    sub: str = ""  # variante de una carta con el mismo título (ej. las 4 Darse Cuenta)

    @property
    def es_red_flag(self):
        return "SENAL" in self.etiquetas

    def cumple(self, requisito):
        """requisito: familia ('ATENCION') o etiqueta(s) ('ELOGIO|PUBLICO')."""
        opciones = requisito.split("|")
        return self.familia in opciones or any(e in opciones for e in self.etiquetas)


def armar_mazo(cartas_def):
    """Una Carta por cada copia de cada definición ("copias"). No depende de la cantidad de jugadores."""
    mazo, uid = [], 0
    for c in cartas_def:
        for _ in range(int(c.get("copias", 1))):
            mazo.append(Carta(uid, c["id"], c["nombre"], c["familia"], tuple(c["etiquetas"]), c.get("sub", "")))
            uid += 1
    return mazo


def barajar(mazo, rng: random.Random):
    rng.shuffle(mazo)
    return mazo
