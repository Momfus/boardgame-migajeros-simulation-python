"""Bots: valúan cartas, eligen acciones, negocian y reaccionan.

Perfiles (parámetros en config/variantes.json → "perfiles"):
  codicioso  · va por las 30 Migajas.
  salidor    · junta Red Flags y busca Darse Cuenta.
  agresivo   · ataca mucho al líder.
  adaptativo · empieza por Migajas y cambia a salida si junta Red Flags.
  azar       · elige cualquier acción legal (línea base).
"""
from .estado import FAMILIAS_RENTA

BASE = {"ATENCION": 2.0, "HISTERIQUEO": 1.5, "EXCUSAS": 1.5, "REALIDAD": 1.0}


class Bot:
    def __init__(self, partida, jugador, params):
        self.p = partida
        self.j = jugador
        self.prm = params
        self.modo = params.get("modo", "rey")

    # ------------------------------------------------------------ valuación
    def en_salida(self):
        j, dc = self.j, self.p.r["darse_cuenta"]
        if self.modo == "salida":
            return j.migajas <= dc["migajas_max"] + 4
        if self.modo == "adaptativo":
            tiene_dc = any(c.id == "darse_cuenta" for c in j.cartas_propias())
            rf = j.red_flags()
            return j.migajas <= dc["migajas_max"] + 1 and (rf >= 2 or (rf >= 1 and tiene_dc))
        return False

    def vm(self):
        """Valor subjetivo de 1 Migaja."""
        if self.en_salida():
            return -0.5 if self.j.migajas >= self.p.r["darse_cuenta"]["migajas_max"] else 0.3
        return 1.0

    def valor(self, c, cartas=None):
        v = BASE[c.familia]
        if c.familia == "EXCUSAS" and c.id != "necesito_tiempo":
            v += 0.5
        sal = self.en_salida()
        if c.es_red_flag:
            v += 3.5 if sal else (1.0 if self.modo in ("adaptativo", "salida") else 0.0)
        if c.id == "darse_cuenta":
            v += 4.0 if sal else (1.0 if self.modo in ("adaptativo", "salida") else 0.3)
        if cartas is not None and not sal:
            v += 0.5 * self.aporte_capricho(c, cartas)
        return v

    def aporte_capricho(self, c, cartas):
        P = self.p
        if c in cartas:
            resto = [x for x in cartas if x is not c]
            return P.mejor_pago(cartas) - P.mejor_pago(resto)
        return P.mejor_pago(cartas + [c]) - P.mejor_pago(cartas)

    def amenaza(self, q):
        r = self.p.r
        a = 10 * q.migajas / r["meta_migajas"]
        dc = r["darse_cuenta"]
        if len(q.inversion) <= dc["inversion_max"] and q.migajas <= dc["migajas_max"] and len(q.cartas_propias()) >= 4:
            a += 2
        return a

    def peor_carta(self):
        return min(self.j.mano, key=lambda c: self.valor(c, self.j.mano))

    def peor_de_inversion(self):
        m = self.j.montones()
        return min(self.j.inversion, key=lambda c: m.get(c.familia, 0))

    def elegir_conservar(self, cuantas=1):
        m = self.j.montones()
        orden = sorted(self.j.inversion, key=lambda c: (m.get(c.familia, 0), c.id == "mejores_amigos"), reverse=True)
        return orden[:max(0, cuantas)]

    humano = False  # la mesa interactiva (mesa.py) usa una subclase con humano = True

    def quiere_reaccionar(self, severidad, carta_id=None):
        return severidad >= 2 and self.p.rng.random() < self.prm.get("prob_reaccion", 0.7)

    def elegir_reaccion_amigo(self, actor):
        """Reacción a «¡Amigo, Date Cuenta!»: 1 Se enoja, 2 Te ignora, 3 Te hace caso."""
        j, P = self.j, self.p
        vm = self.vm()
        prom = sum(self.valor(c, j.mano) for c in j.mano) / len(j.mano) if j.mano else 0
        c1 = min(3, j.migajas) * vm + prom
        peores = sorted((self.valor(c, j.mano) for c in j.mano))[:2]
        c2 = sum(peores) + (4.0 * len(peores) if self.en_salida() else 0)
        if len(j.inversion) + len(peores) > P.limite_inv:
            c2 += 1.0 * len(j.inversion)
        k = min(P.r["te_hace_caso_cartas"], len(j.inversion))
        m = j.montones()
        rentas = sum(1 for f in FAMILIAS_RENTA if m[f] >= P.umbral)
        c3 = min(2, j.migajas) * vm + (-2.0 * k if self.en_salida() else 1.5 * rentas + 0.2 * k)
        costos = {1: c1, 2: c2, 3: c3}
        return min(costos, key=costos.get)

    # ------------------------------------------------------------ acciones del turno
    def candidatos(self):
        from .efectos import ATAQUES
        P, j = self.p, self.j
        EFECTOS = P.efectos
        cands = []
        if P.puede_darse_cuenta(j):
            cands.append((1e6, lambda: P.ganar_darse_cuenta(j)))
        # Capricho
        mejor = None
        for ci, cap, combo in P.opciones_capricho(j):
            s = self.puntuar_capricho(cap, combo)
            if mejor is None or s > mejor[0]:
                mejor = (s, ci, combo)
        if mejor:
            cands.append((mejor[0], lambda m=mejor: P.cumplir_capricho(j, m[1], m[2]) or "capricho"))
        # Cartas de acción
        vistos = set()
        for carta in list(j.mano):
            if carta.id in vistos or carta.id not in EFECTOS:
                continue
            vistos.add(carta.id)
            res = EFECTOS[carta.id][0](P, j, self, carta)
            if not res:
                continue
            gan, params = res
            peso = self.prm.get("peso_ataque", 1.0) if P.es_ataque(carta) else 1.0
            s = gan * peso - 0.5 * self.valor(carta, j.mano)
            cands.append((s, lambda c=carta, pr=params: P.jugar_carta(j, c, pr)))
        # Mercado
        costo = P.costo_mercado
        if P.mercado and j.migajas >= costo:
            c = max(P.mercado, key=lambda x: self.valor(x, j.mano))
            s = self.valor(c, j.mano) - costo * self.vm() - 0.3
            cands.append((s, lambda c=c: self.comprar(c)))
        # Releer el Chat
        if P.archivo and j.migajas >= P.r["costo_releer_chat"]:
            c = max(P.archivo, key=lambda x: self.valor(x, j.mano))
            s = self.valor(c, j.mano) - P.r["costo_releer_chat"] * self.vm() - 0.3
            cands.append((s, lambda c=c: self.releer(c)))
        # Renovar mano
        if j.mano:
            peor = self.peor_carta()
            s = 1.5 - self.valor(peor, j.mano) - 0.1
            cands.append((s, lambda c=peor: self.renovar(c)))
        return cands

    def puntuar_capricho(self, cap, combo):
        P, j = self.p, self.j
        pago = P.pago_capricho(j, cap)
        if P.mania == "recaida" and any(c in j.inversion for c in combo):
            pago = max(0, pago - P.r.get("recaida_descuento", 0))
        if j.migajas + pago >= P.r["meta_migajas"]:
            return 1e5
        s = pago * self.vm() * self.prm.get("peso_capricho", 1.0)
        s -= 0.5 * sum(self.valor(c) for c in combo)
        nuevos = [c for c in combo if not c.es_red_flag and c not in j.inversion]
        total = len(j.inversion) - sum(c in j.inversion for c in combo) + len(nuevos)
        if total > P.limite_inv:
            s -= 1.0 * len(j.inversion)
        else:
            antes = j.montones()
            for f in FAMILIAS_RENTA:
                suma = sum((2 if c.id == "mejores_amigos" else 1) for c in nuevos if c.familia == f)
                if antes[f] < P.umbral <= antes[f] + suma:
                    s += 2.0
        if self.en_salida():
            s -= 2.5 * len(nuevos)
        return s

    def accion(self):
        cands = self.candidatos()
        if not cands:
            return False
        if self.modo == "azar":
            cands = [c for c in cands if c[0] > -50]
            if not cands or self.p.rng.random() < 0.15:
                return False
            _, fn = self.p.rng.choice(cands)
        else:
            s, fn = max(cands, key=lambda x: x[0])
            if s <= 0:
                return False
        return fn() or True

    def comprar(self, c):
        P, j = self.p, self.j
        P.al_banco(j, P.costo_mercado)
        P.mercado.remove(c)
        j.mano.append(c)
        P.stats["compras_mercado"] += 1
        nueva = P.robar_mazo()
        if nueva:
            P.mercado.append(nueva)
        P.log(f"{j.nombre} compra {c.nombre} del Mercado")

    def releer(self, c):
        P, j = self.p, self.j
        P.al_banco(j, P.r["costo_releer_chat"])
        P.archivo.remove(c)
        j.mano.append(c)
        P.log(f"{j.nombre} relee el Chat y recupera {c.nombre}")

    def renovar(self, c):
        self.p.descartar(self.j, c)
        self.p.robar(self.j)

    # ------------------------------------------------------------ negociación
    def negociar(self):
        P, j = self.p, self.j
        mejor = None  # (ganancia, otro, carta_pedida, oferta_carta, oferta_migajas)
        bono_a = P.r.get("bono_trato_activo", 0) if P.banco else 0
        bono_s = P.r.get("bono_trato_socio", 0) if P.banco else 0
        bono_c = P.r.get("bono_trato_cartas_socio", 0) if P.mazo or P.archivo else 0
        for q in P.jugadores:
            if q is j or not q.mano:
                continue
            bq = P.bots[q.idx]
            bono_q = bono_s if (q.migajas < j.migajas or not P.r.get("bono_trato_solo_si_menos")) else 0
            if bono_q and q.migajas + bono_q >= P.r["meta_migajas"]:
                continue  # el bono coronaría al socio: el activo no le ofrece trato
            extra_q = bono_q * max(bq.vm(), 0.0) + 1.2 * bono_c  # el bono endulza el trato para el socio
            extra_j = bono_a * max(self.vm(), 0.0)
            # q no ayuda a quien está por ganar
            if j.migajas >= P.r["meta_migajas"] - 8 and bq.amenaza(j) >= max(bq.amenaza(x) for x in P.jugadores if x is not q):
                continue
            from .efectos import sospechoso_salida
            desconfia = sospechoso_salida(P, j) and P.rng.random() < bq.prm.get("desconfianza", 0.7)
            for pedida in q.mano:
                if desconfia and (pedida.es_red_flag or pedida.id == "darse_cuenta"):
                    continue  # no le paso Red Flags a quien parece estar por irse
                gano = self.valor(pedida, j.mano)
                pierde_q = bq.valor(pedida, q.mano)
                for ofrecida in j.mano:
                    doy = self.valor(ofrecida, j.mano)
                    recibe_q = bq.valor(ofrecida, q.mano)
                    if recibe_q + 0.3 + extra_q >= pierde_q and gano - doy + extra_j > 0.6:
                        g = gano - doy + extra_j
                        if not mejor or g > mejor[0]:
                            mejor = (g, q, pedida, ofrecida, 0, bono_q)
                vm_q = max(bq.vm(), 0.3)
                k = max(1, round((pierde_q - extra_q) / vm_q))
                if k <= 2 and j.migajas >= k:
                    g = gano - k * max(self.vm(), 0.2) + extra_j
                    if g > 0.6 and (not mejor or g > mejor[0]):
                        mejor = (g, q, pedida, None, k, bono_q)
        if mejor:
            _, q, pedida, ofrecida, k, bono_q = mejor
            if P.bots[q.idx].humano:  # mesa interactiva: el humano decide si acepta
                oferta = (ofrecida.nombre if ofrecida else "") + (f"{k} 🍞" if k else "")
                r = P.bots[q.idx].preguntar("aceptar_trato", f"🤝 {j.nombre} te ofrece {oferta} por tu {pedida.nombre}. ¿Aceptás?",
                                            [{"id": "si", "texto": "Acepto"}, {"id": "no", "texto": "No, gracias"}])
                if r != "si":
                    P.log(f"🤝 {q.nombre} rechaza el trato de {j.nombre}")
                    return
            q.mano.remove(pedida)
            j.mano.append(pedida)
            cambiadas = 1
            if ofrecida:
                j.mano.remove(ofrecida)
                q.mano.append(ofrecida)
                cambiadas = 2
            if k:
                P.transferir(j, q, k)
            P.stats["tratos"] += 1
            P.log(f"🤝 Trato: {j.nombre} recibe {pedida.nombre} de {q.nombre} a cambio de "
                  f"{ofrecida.nombre if ofrecida else str(k) + ' Migaja(s)'}")
            if bono_c:  # v1.2: Bono de Trato en cartas (el socio roba del mazo)
                P.robar(q, bono_c)
            if bono_q or bono_a:  # v1.2: Bono de Trato del Banco
                P.stats["bono_trato"] += P.del_banco(q, bono_q) + P.del_banco(j, bono_a)
            if P.mania == "peaje_validacion" and any(
                    e in ("PUBLICO", "ELOGIO") for c in (pedida, ofrecida) if c for e in c.etiquetas):
                P.del_banco(j, 1)
                P.del_banco(q, 1)
            if P.mania == "cotizacion_alta" and cambiadas >= 2:
                P.robar(j)
            return
        # Trueque de Descarte: 2 cartas al Archivo por la carta superior del Archivo
        if P.archivo and len(j.mano) >= 2:
            top = P.archivo[-1]
            peores = sorted(j.mano, key=lambda c: self.valor(c, j.mano))[:2]
            if self.valor(top, j.mano) > sum(self.valor(c, j.mano) for c in peores):
                P.archivo.pop()
                for c in peores:
                    P.descartar(j, c)
                j.mano.append(top)
                P.stats["trueques_descarte"] += 1

    # ------------------------------------------------------------ cierre
    def cerrar_turno(self):
        P, j = self.p, self.j
        if j.mano and P.r["borrador_max"] > 0:
            guardar = max(j.mano, key=lambda c: (c.es_red_flag or c.id == "darse_cuenta", self.valor(c, j.mano)))
            j.mano.remove(guardar)
            j.borrador = guardar
        while len(j.mano) > P.r["mano_max"]:
            P.descartar(j, self.peor_carta())
