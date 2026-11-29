"""Motor de partida de Migajeros (GDD v1.1 y reglamento v1.2).

Turno (GDD 4.2): 1) renta y robo, 2) negociación bilateral, 3) dos acciones, 4) cierre con límite de mano.
Las decisiones de reglas ambiguas siguen los defaults de revisiones-migajeros.md y config/variantes.json.
"""
from collections import Counter
from itertools import combinations, permutations

from .bots import Bot
from .config import resolver_por_jugadores
from .efectos import EFECTOS
from .efectos_declarativos import es_ataque, par_declarativo
from .efectos_v1_2 import EFECTOS_V12
from .estado import FAMILIAS_RENTA, Jugador
from .mazo import armar_mazo


class FinPartida(Exception):
    pass


def _expandir(pide):
    slots = []
    for req, cant in pide.items():
        slots += [req] * cant
    return slots


class Partida:
    def __init__(self, reglas, cartas_def, conquista, perfiles, params_perfiles, rng, narrar=False):
        self.n = len(perfiles)
        # v1.2: los parámetros {"3":..,"4":..,"5":..,"6":..} se resuelven para esta escala
        self.r = resolver_por_jugadores(reglas, self.n)
        self.version = self.r.get("version_cartas", "v1_1")
        self.defs = {(c["id"], c.get("sub", "")): c for c in cartas_def}
        self.efectos = self._armar_efectos()
        self.verificar = self.r.get("_verificar", False)
        self.conq = conquista
        self.mania = conquista["mania"]
        self.rng = rng
        self.narrar = narrar
        self.lineas = []
        self.mazo = armar_mazo(cartas_def, self.n, reglas.get("escalado"))
        self.total_cartas = len(self.mazo)
        self.archivo, self.mercado = [], []
        self.banco = self.r["banco_total"]
        self.jugadores = [Jugador(i, p) for i, p in enumerate(perfiles)]
        self.bots = [Bot(self, j, params_perfiles[j.perfil]) for j in self.jugadores]
        self.ganador = None
        self.tipo = None
        self.stats = Counter()
        self.ronda = 0
        self.capricho_usado = 0
        self.carta_en_juego = None
        self._cache_pago = {}
        # Manías que cambian parámetros globales
        self.limite_inv = 3 if self.mania == "fobia_compromiso" else self.r["inversion_limite"]
        self.umbral = 2 if self.mania == "montana_rusa" else self.r["renta_umbral"]
        self.costo_mercado = 3 if self.mania == "cotizacion_alta" else self.r["costo_mercado"]

    def _armar_efectos(self):
        """v1_1: efectos.py · v1_2: + efectos_v1_2.py · v1_3 en adelante: los que declara el JSON ("efecto")
        y, para cartas con "codigo", el efecto en Python de esa versión ("v1_1" o "v1_2")."""
        if self.version == "v1_1":
            return EFECTOS
        efectos = {**EFECTOS, **EFECTOS_V12}
        if self.version == "v1_2":
            return efectos
        self._ataques = set()
        for (cid, _), d in self.defs.items():
            if "efecto" in d:
                efectos[cid] = par_declarativo(self)
                if es_ataque(d["efecto"]):
                    self._ataques.add(cid)
            elif d.get("codigo") == "v1_1" and cid in EFECTOS:
                efectos[cid] = EFECTOS[cid]
        return efectos

    def es_ataque(self, carta):
        from .efectos import ATAQUES
        if self.version in ("v1_1", "v1_2"):
            return carta.id in ATAQUES
        d = self.defs.get((carta.id, carta.sub), {})
        return carta.id in self._ataques or d.get("ataque", carta.id in ATAQUES and "efecto" not in d)

    # ------------------------------------------------------------------ utilidades
    def log(self, msg):
        if self.narrar:
            self.lineas.append(f"[R{self.ronda}] {msg}")

    def chequear(self, j):
        if self.ganador is None and j.migajas >= self.r["meta_migajas"]:
            self.ganador, self.tipo = j, "rey"
            self.log(f"👑 {j.nombre} llega a {j.migajas} Migajas: ¡Rey de los Migajeros!")
            raise FinPartida

    def del_banco(self, j, n, chequear=True):
        pedido = n
        n = max(0, min(n, self.banco))
        self.banco -= n
        j.migajas += n
        if pedido > n and self.ronda > 0 and self.r.get("banco_sin_fondos") == "lider_paga":
            # v1.3: la Conquista le saca atención al favorito: el faltante lo paga quien tenga más Migajas
            otros = [q for q in self.jugadores if q is not j and q.migajas > 0]
            if otros:
                lider = max(otros, key=lambda q: (q.migajas, -q.idx))
                extra = self.transferir(lider, j, pedido - n, chequear=False)
                self.stats["pago_lider"] += extra
                n += extra
                self.log(f"   🏦 Banco sin fondos: {lider.nombre} le paga {extra} a {j.nombre}")
        if chequear:
            self.chequear(j)
        if n and self.banco == 0 and self.ronda > 0:
            self.banco_vacio()
        return n

    def banco_vacio(self):
        """v1.2 (banco_vacio_corona): si el Banco se queda sin Migajas, la Conquista se aburre y se corona
        quien tenga más Migajas; en empate, el que está más tarde en el orden de turno."""
        if not self.r.get("banco_vacio_corona") or self.ganador is not None:
            return
        g = max(self.jugadores, key=lambda q: (q.migajas, q.idx))
        self.ganador, self.tipo = g, "rey"
        self.stats["rey_banco_vacio"] += 1
        self.log(f"🏦 El Banco se vació: {g.nombre} se corona con {g.migajas} Migajas")
        raise FinPartida

    def al_banco(self, j, n):
        n = max(0, min(n, j.migajas))
        j.migajas -= n
        self.banco += n
        return n

    def transferir(self, de, a, n, chequear=True):
        n = max(0, min(n, de.migajas))
        de.migajas -= n
        a.migajas += n
        if chequear:
            self.chequear(a)
        return n

    def robar_mazo(self):
        if not self.mazo:
            if not self.archivo:
                return None
            self.mazo, self.archivo = self.archivo, []
            self.rng.shuffle(self.mazo)
            self.stats["rebarajes"] += 1
        return self.mazo.pop()

    def robar(self, j, n=1):
        for _ in range(n):
            c = self.robar_mazo()
            if c:
                j.mano.append(c)

    def barajar_al_mazo(self, cartas):
        for c in cartas:
            self.mazo.insert(self.rng.randrange(len(self.mazo) + 1), c)
            for j in self.jugadores:
                j.boca_abajo.discard(c.uid)

    def descartar(self, j, c):
        j.mano.remove(c)
        self.archivo.append(c)

    def lider(self):
        return max(j.migajas for j in self.jugadores)

    def derecha(self, j):
        return self.jugadores[(j.idx - 1) % self.n]

    # ------------------------------------------------------------------ preparación
    def migajas_de_salida(self, idx):
        """Migajas iniciales del asiento idx (0 = primer jugador). v1.2: base + migajas_por_asiento × posición."""
        base = self.r["migajas_iniciales"]
        if isinstance(base, list):  # tabla explícita de Migajas iniciales por asiento (la edita el tablero)
            return base[idx] if idx < len(base) else base[-1]
        extra = self.r.get("migajas_por_asiento", 0)
        if isinstance(extra, list):  # lista explícita por asiento, ej. [0, 1, 2, 2, 3, 3]
            extra = extra[idx] if idx < len(extra) else extra[-1]
        else:
            extra = extra * idx
        return self.r["migajas_iniciales"] + extra

    def invariantes(self):
        """Chequea que no se pierdan cartas ni Migajas (lo usa simular.py --validar)."""
        cartas = len(self.mazo) + len(self.archivo) + len(self.mercado)
        for j in self.jugadores:
            cartas += len(j.mano) + len(j.inversion) + (1 if j.borrador else 0) + (1 if j.necesito_tiempo else 0)
        migajas = self.banco + sum(j.migajas for j in self.jugadores)
        uids = [c.uid for c in self.mazo + self.archivo + self.mercado] + [
            c.uid for j in self.jugadores for c in j.mano + j.inversion + [x for x in (j.borrador, j.necesito_tiempo) if x]]
        assert cartas == self.total_cartas, f"cartas: {cartas} != {self.total_cartas} (ronda {self.ronda})"
        assert len(set(uids)) == len(uids), "carta duplicada"
        assert migajas == self.r["banco_total"], f"migajas: {migajas} != {self.r['banco_total']}"
        assert all(j.migajas >= 0 for j in self.jugadores) and self.banco >= 0, "Migajas negativas"

    def preparar(self):
        self.rng.shuffle(self.mazo)
        for j in self.jugadores:
            for fam in FAMILIAS_RENTA:
                c = next(c for c in self.mazo if c.familia == fam and not c.es_red_flag)
                self.mazo.remove(c)
                j.mano.append(c)
            self.del_banco(j, self.migajas_de_salida(j.idx), chequear=False)
        self.mercado = [c for c in (self.robar_mazo() for _ in range(self.r["mercado_cartas"])) if c]
        self.log(f"Conquista: {self.conq['nombre']} · mazo {len(self.mazo) + 3 * self.n} cartas · "
                 f"jugadores: {', '.join(j.nombre for j in self.jugadores)}")

    # ------------------------------------------------------------------ partida
    def jugar(self):
        self.preparar()
        try:
            while self.ronda < self.r["max_rondas"]:
                self.ronda += 1
                for j in self.jugadores:
                    self.turno(j)
                    self.stats["turnos"] += 1
                    if self.verificar:
                        self.invariantes()
            self.tipo = "trabada"
            self.log("⏱️ Se alcanzó el límite de rondas: partida trabada.")
        except FinPartida:
            self.stats["turnos"] += 1
            if self.verificar:
                if self.carta_en_juego and self.carta_en_juego not in self.archivo and not any(
                        self.carta_en_juego in (j.necesito_tiempo,) for j in self.jugadores):
                    self.archivo.append(self.carta_en_juego)  # la partida terminó a mitad del efecto
                self.invariantes()
        return self.resultado()

    def resultado(self):
        g = self.ganador
        res = {
            "conquista": self.conq["id"],
            "tipo": self.tipo,
            "ganador_perfil": g.perfil if g else "",
            "ganador_posicion": g.idx + 1 if g else 0,
            "ganador_migajas": g.migajas if g else 0,
            "rondas": self.ronda,
            "turnos": self.stats["turnos"],
            "perfiles": "|".join(j.perfil for j in self.jugadores),
        }
        for k in ("caprichos", "crisis", "rf_accion", "dc_intervencion", "reacciones", "tratos",
                  "trueques_descarte", "compras_mercado", "rebarajes", "renta", "dc_negarse", "dc_aceptar",
                  "bono_trato", "rey_banco_vacio", "pago_lider", "impuesto_lider", "migajas_capricho"):
            res[k] = self.stats[k]
        return res

    def turno(self, j):
        bot = self.bots[j.idx]
        self.capricho_usado = 0
        j.contacto_cero = False
        if j.necesito_tiempo:  # expira sin usarse
            self.archivo.append(j.necesito_tiempo)
            j.necesito_tiempo = None
        if j.borrador:
            j.mano.append(j.borrador)
            j.borrador = None
        j.boca_abajo &= {c.uid for c in j.inversion}
        imp = self.r.get("impuesto_lider", 0)
        if imp and j.migajas > max(q.migajas for q in self.jugadores if q is not j):
            # v1.3: "la Conquista se aburre del favorito": el líder único devuelve Migajas al Banco
            self.stats["impuesto_lider"] += self.al_banco(j, imp)
        # Paso 1: renta y robo
        m = j.montones()
        llenos = [k for k in FAMILIAS_RENTA if m[k] >= self.umbral]
        if llenos:
            cobro = len(llenos) if self.r["renta_por_monton"] else 1
            self.stats["renta"] += self.del_banco(j, cobro)
            self.log(f"{j.nombre} cobra {cobro} de renta ({', '.join(llenos)})")
        self.robar(j)
        # Paso 2: negociación
        bot.negociar()
        # Paso 3: acciones
        usadas = 0
        while usadas < self.r["acciones_por_turno"]:
            hecho = bot.accion()
            if not hecho:
                break
            if hecho == "capricho" and not self.r.get("capricho_gasta_accion", True):
                continue  # cumplir el Capricho no consume acción (limitado por capricho_max_por_turno)
            usadas += 1
        # Paso 4: cierre
        bot.cerrar_turno()

    # ------------------------------------------------------------------ caprichos
    def _combo_valido(self, cap, combo):
        slots = _expandir(cap["pide"])
        if len(combo) != len(slots):
            return False
        if cap.get("distintas") and len({c.id for c in combo}) < len(combo):
            return False
        fam = cap.get("distintas_en")
        if fam:
            ids = [c.id for c in combo if c.familia == fam]
            if len(set(ids)) < len(ids):
                return False
        inc = cap.get("incluye_etiqueta")
        if inc and not any(e in c.etiquetas for c in combo for e in inc):
            return False
        return any(all(c.cumple(s) for c, s in zip(perm, slots)) for perm in permutations(combo))

    def combos_capricho(self, cap, cartas):
        k = sum(cap["pide"].values())
        validas = [c for c in cartas if c.familia != "REALIDAD"]
        for combo in combinations(validas, k):
            if self._combo_valido(cap, combo):
                yield combo

    def mejor_pago(self, cartas):
        """Máximo pago de un Capricho que se puede cumplir con estas cartas (usado por los bots para valuar)."""
        clave = tuple(sorted(c.uid for c in cartas))
        if clave not in self._cache_pago:
            mejor = 0
            for cap in self.conq["caprichos"]:
                if cap["paga"] > mejor and next(self.combos_capricho(cap, cartas), None):
                    mejor = cap["paga"]
            self._cache_pago[clave] = mejor
        return self._cache_pago[clave]

    def pago_capricho(self, j, cap):
        pago = cap["paga"]
        if self.mania == "desinteres_selectivo":
            maxinv = max(len(p.inversion) for p in self.jugadores)
            if maxinv > 0 and len(j.inversion) == maxinv:
                pago -= 1
        return pago

    def opciones_capricho(self, j):
        if self.capricho_usado >= self.r["capricho_max_por_turno"]:
            return []
        pool = list(j.mano)
        extra = [c for c in j.inversion if c.familia in FAMILIAS_RENTA] if self.mania == "recaida" else []
        ops = []
        for ci, cap in enumerate(self.conq["caprichos"]):
            for combo in self.combos_capricho(cap, pool + extra):
                if sum(c in extra for c in combo) <= 1:
                    ops.append((ci, cap, combo))
        return ops

    def cumplir_capricho(self, j, ci, combo):
        cap = self.conq["caprichos"][ci]
        pago = self.pago_capricho(j, cap)
        if self.mania == "recaida" and any(c in j.inversion for c in combo):
            pago = max(0, pago - self.r.get("recaida_descuento", 0))  # v1.3: la recaída paga menos
        self.capricho_usado += 1
        self.stats["caprichos"] += 1
        self.stats["migajas_capricho"] += pago
        for c in combo:
            if c in j.inversion:  # Manía Recaída
                j.inversion.remove(c)
                self.barajar_al_mazo([c])
            else:
                j.mano.remove(c)
                if c.es_red_flag:
                    self.barajar_al_mazo([c])
                else:
                    j.inversion.append(c)
        self.log(f"{j.nombre} cumple Capricho {ci + 1} con [{', '.join(c.nombre for c in combo)}] y cobra {pago}")
        self.del_banco(j, pago)
        if any(c.id == "regalo_minimo" for c in combo) and len(j.mano) < 3:
            self.robar(j)
        if len(j.inversion) > self.limite_inv:
            self.crisis(j)
        if self.mania == "idas_y_vueltas" and any(c.familia == "EXCUSAS" for c in combo) and j.inversion:
            c = self.bots[j.idx].peor_de_inversion()
            j.inversion.remove(c)
            self.barajar_al_mazo([c])
            self.robar(j)

    def crisis(self, j):
        self.stats["crisis"] += 1
        conservar = self.bots[j.idx].elegir_conservar(self.r.get("crisis_conserva", 1))
        resto = [c for c in j.inversion if c not in conservar]
        j.inversion = conservar
        self.barajar_al_mazo(resto)
        multa = self.transferir(j, self.derecha(j), self.r["crisis_multa"])
        if self.mania == "montana_rusa":
            self.al_banco(j, 3)
        self.log(f"💥 Crisis de Papelón de {j.nombre}: vuelven {len(resto)} cartas al mazo, paga {multa} de multa")

    def meter_inversion(self, q, cartas):
        q.inversion.extend(cartas)
        if not self.r["crisis_solo_por_capricho"] and len(q.inversion) > self.limite_inv:
            self.crisis(q)

    def barajar_de_inversion(self, q, cartas):
        for c in cartas:
            q.inversion.remove(c)
        self.barajar_al_mazo(cartas)

    # ------------------------------------------------------------------ Darse Cuenta (victoria)
    def puede_darse_cuenta(self, j):
        dc = self.r["darse_cuenta"]
        if not j.tiene("darse_cuenta"):
            return False
        rf = dc["red_flags_necesarias"]
        rf = rf.get(str(self.n), 3) if isinstance(rf, dict) else rf
        if j.red_flags() < rf or j.migajas > dc["migajas_max"]:
            return False
        if len(j.inversion) > dc["inversion_max"]:
            return False
        otros = max(p.migajas for p in self.jugadores if p is not j)
        if dc["prohibido_lider"] and j.migajas >= otros:
            return False
        return True

    def ganar_darse_cuenta(self, j):
        self.ganador, self.tipo = j, "darse_cuenta"
        self.log(f"🚪 {j.nombre} juega Darse Cuenta con {j.red_flags()} Red Flags y {j.migajas} Migajas: ¡se fue y ganó!")
        raise FinPartida

    # ------------------------------------------------------------------ cartas de acción y reacciones
    def jugar_carta(self, j, carta, params):
        j.mano.remove(carta)
        self.carta_en_juego = carta
        if carta.es_red_flag:
            self.stats["rf_accion"] += 1
        if carta.id == "darse_cuenta":
            self.stats["dc_intervencion"] += 1
        self.log(f"{j.nombre} juega {carta.nombre}" + (f" sobre {params['obj'].nombre}" if params.get("obj") else ""))
        retener = self.efectos[carta.id][1](self, j, params)
        if not retener:
            self.archivo.append(carta)
        self.carta_en_juego = None

    def _usar_reaccion(self, q, carta_id):
        c = q.tiene(carta_id)
        if c:
            self.descartar(q, c)
            self.stats["reacciones"] += 1
            self.log(f"   ⚡ {q.nombre} reacciona con {c.nombre}")
        return c

    def resolver_ataque(self, actor, obj, pierde=0, toca_mano=False):
        """Devuelve None si el efecto se cancela; si no, un dict de modificadores."""
        carta = self.carta_en_juego
        if obj.necesito_tiempo:
            self.archivo.append(obj.necesito_tiempo)
            obj.necesito_tiempo = None
            self.stats["reacciones"] += 1
            self.log(f"   ⏳ {obj.nombre} tenía 'Necesito tiempo': se cancela")
            return None
        bot = self.bots[obj.idx]
        cancelable = carta.familia == "HISTERIQUEO" or carta.id == "darse_cuenta"
        sev = 3 if (carta.es_red_flag or carta.id == "darse_cuenta") else (2 if pierde >= 2 or toca_mano else 1)
        if cancelable and obj.tiene("ocupado") and bot.quiere_reaccionar(sev, "ocupado"):
            self._usar_reaccion(obj, "ocupado")
            return None
        mods = {"reduccion": 0, "elige": False}
        if pierde and obj.migajas > 0:
            if obj.tiene("fingir_demencia") and bot.quiere_reaccionar(sev, "fingir_demencia"):
                self._usar_reaccion(obj, "fingir_demencia")
                self.robar(obj)
                mods["reduccion"] = 99
            elif obj.tiene("no_vi") and bot.quiere_reaccionar(sev, "no_vi"):
                self._usar_reaccion(obj, "no_vi")
                mods["reduccion"] = 2
        if toca_mano and obj.mano and obj.tiene("no_parece") and bot.quiere_reaccionar(sev, "no_parece"):
            self._usar_reaccion(obj, "no_parece")
            mods["elige"] = True
        if self.mania == "premio_consuelo" and carta.familia == "HISTERIQUEO":
            if obj.inversion and bot.en_salida():
                self.barajar_de_inversion(obj, [bot.peor_de_inversion()])
            else:
                self.robar(obj)
        return mods

    def robar_migajas(self, actor, obj, n, mods, destino="actor"):
        n = max(0, min(n, obj.migajas) - mods["reduccion"])
        if destino == "actor":
            return self.transferir(obj, actor, n)
        return self.al_banco(obj, n)

    def tomar_de_mano(self, obj, mods, quien_elige=None):
        """Saca una carta de la mano de obj: al azar, la que elige el atacante, o la peor si obj reacciona."""
        if not obj.mano:
            return None
        if mods.get("elige"):
            c = self.bots[obj.idx].peor_carta()
        elif quien_elige is not None:
            c = max(obj.mano, key=lambda x: quien_elige.valor(x, quien_elige.j.mano))
        else:
            c = self.rng.choice(obj.mano)
        obj.mano.remove(c)
        return c

    def rechaza_inversion(self, q):
        """'No estoy listo/a': rechaza cartas que otro le pasa a su Inversión y roba 1."""
        if q.tiene("no_listo") and self.bots[q.idx].quiere_reaccionar(2, "no_listo"):
            self._usar_reaccion(q, "no_listo")
            self.robar(q)
            return True
        return False
