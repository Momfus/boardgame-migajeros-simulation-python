"""Estado de cada jugador en la mesa."""
from dataclasses import dataclass, field

FAMILIAS_RENTA = ("ATENCION", "HISTERIQUEO", "EXCUSAS")


@dataclass
class Jugador:
    idx: int
    perfil: str
    mano: list = field(default_factory=list)
    borrador: object = None
    inversion: list = field(default_factory=list)
    migajas: int = 0
    contacto_cero: bool = False
    necesito_tiempo: object = None  # carta "Necesito tiempo" activa frente al jugador
    boca_abajo: set = field(default_factory=set)  # v1.3: uids de cartas de la Inversión "en negación" (sin renta)

    alias: str = ""  # nombre elegido en la mesa interactiva

    @property
    def nombre(self):
        return self.alias or f"J{self.idx + 1}({self.perfil})"

    def cartas_propias(self):
        return self.mano + ([self.borrador] if self.borrador else [])

    def red_flags(self):
        return sum(c.es_red_flag for c in self.cartas_propias())

    def tiene(self, carta_id):
        return next((c for c in self.mano if c.id == carta_id), None)

    def montones(self):
        """Cuenta de renta por montón. 'Subir a Mejores Amigos' cuenta doble. Realidad va a OTRAS (sin renta)."""
        m = {"ATENCION": 0, "HISTERIQUEO": 0, "EXCUSAS": 0, "OTRAS": 0}
        for c in self.inversion:
            if c.uid in self.boca_abajo:  # v1.3: cartas en negación cuentan para el límite pero no dan renta
                m["OTRAS"] += 1
                continue
            k = c.familia if c.familia in m else "OTRAS"
            m[k] += 2 if c.id == "mejores_amigos" else 1
        return m
