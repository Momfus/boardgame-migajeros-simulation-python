"""Mesa interactiva: una partida real con jugadores humanos (desde el tablero) y jugadores IA (bots).

Usa el mismo motor y las mismas reglas que la simulación. La partida corre en un hilo; cuando un humano tiene
que decidir algo, el hilo se detiene y publica una "pregunta" con opciones. El servidor la muestra en el tablero
y, cuando llega la respuesta, la partida sigue. Las decisiones menores (qué carta conservar en una Crisis,
cuál entregar por "No es lo que parece", etc.) las resuelve la IA a favor del humano.
"""
import random
import threading
import time

from .bots import Bot
from .config import cargar_cartas, cargar_config, cargar_conquistas
from .efectos import ATAQUES
from .estado import FAMILIAS_RENTA
from .motor import FinPartida, Partida

NOMBRES_FAMILIA = {"ATENCION": "Atención", "HISTERIQUEO": "Histeriqueo", "EXCUSAS": "Excusa", "REALIDAD": "Realidad"}
REACCIONES = {"ocupado": "Estaba ocupado/a (cancela el efecto)", "fingir_demencia": "Fingir Demencia (no perdés Migajas y robás 1)",
              "no_vi": "No vi el mensaje (perdés hasta 2 menos)", "no_parece": "No es lo que parece (elegís vos la carta)",
              "no_listo": "No estoy listo/a (rechazás y robás 1)"}


class Cancelada(Exception):
    """La mesa se cerró mientras la partida esperaba una respuesta."""


# ------------------------------------------------------------------ textos
def texto_ops(ops):
    partes = []
    for o in ops:
        k, n = o["op"], o.get("n", 1)
        todo = "toda tu" if n >= 99 else f"{n} de tu"
        txt = {
            "ganar": f"ganás {n} 🍞", "pagar": f"pagás {n} 🍞", "perder": f"perdés {n} 🍞", "robar": f"robás {n}",
            "invertir": f"metés {n} carta(s) de tu mano en tu Inversión" + (" boca abajo" if o.get("boca_abajo") else ""),
            "invertir_azar": f"{n} carta(s) al azar de tu mano van a tu Inversión",
            "invertir_mazo": f"las {n} de arriba del mazo van boca abajo a tu Inversión",
            "limpiar": f"barajás {todo} Inversión", "descartar": f"descartás {n} al azar",
            "dar_carta": f"le das {n} carta(s) de tu mano", "quitar_carta": f"te sacan {n} carta(s) al azar",
            "proteger": "nadie te puede apuntar hasta tu turno",
            "recuperar": f"recuperás 1 {NOMBRES_FAMILIA.get(o.get('familia'), o.get('familia'))} del Archivo",
        }.get(k)
        if k == "atacar":
            a = {"rival": "un rival", "lider": "el líder", "rivales": f"hasta {n} rivales"}.get(o.get("a"), "un rival")
            txt = f"{a}: " + texto_ops(o["efecto"])
        elif k == "elegir":
            txt = " o ".join(f"({texto_ops(x)})" for x in o["opciones"])
        elif k == "dilema":
            txt = f"el objetivo elige: negarse ({texto_ops(o['negarse'])}) o aceptar ({texto_ops(o['aceptar'])})"
        partes.append(txt or k)
    return ", ".join(partes)


def texto_requisito(pide):
    partes = []
    for req, n in pide.items():
        nombres = " o ".join(NOMBRES_FAMILIA.get(r, r) for r in req.split("|"))
        partes.append(f"{n} {nombres}")
    return " + ".join(partes)


# ------------------------------------------------------------------ jugador humano
class BotHumano(Bot):
    humano = True

    def __init__(self, partida, jugador, params, mesa):
        super().__init__(partida, jugador, params)
        self.mesa = mesa

    def preguntar(self, tipo, texto, opciones, extra=None):
        return self.mesa.preguntar(self.j, tipo, texto, opciones, extra)

    def cumplir_promesa(self, acreedor, k):
        r = self.preguntar("promesa", f"💌 Le prometiste {k} 🍞 a {acreedor.nombre}. ¿Cumplís?",
                           [{"id": "si", "texto": f"Cumplo: le doy {k} 🍞"}, {"id": "no", "texto": "«Después hablamos» (no cumplo)"}])
        return r == "si"

    # --- turno
    def negociar(self):
        P, j = self.p, self.j
        for _ in range(3):
            otros = [{"idx": q.idx, "nombre": q.nombre, "migajas": q.migajas,
                      "cartas": [self.mesa.carta(c) for c in q.mano]} for q in P.jugadores if q is not j and q.mano]
            puede_trueque = P.r.get("trueque_descarte", True) and bool(P.archivo) and len(j.mano) >= 2
            r = self.preguntar("trato", "Paso 2 · ¿Querés proponer un trato?", [], {
                "otros": otros, "mis_cartas": [self.mesa.carta(c) for c in j.mano], "mis_migajas": j.migajas,
                "trueque": self.mesa.carta(P.archivo[-1]) if puede_trueque else None})
            if not r or r.get("accion") == "pasar":
                return
            if r.get("accion") == "trueque" and puede_trueque:
                self.mesa.trueque_descarte(j, r.get("descartar") or [])
                return
            if r.get("accion") == "proponer" and self.mesa.proponer_trato(j, r):
                return

    def accion(self):
        P, j = self.p, self.j
        ops, fns = [], []

        def agregar(texto, fn, detalle="", grupo=""):
            ops.append({"id": str(len(ops)), "texto": texto, "detalle": detalle, "grupo": grupo})
            fns.append(fn)

        if P.puede_darse_cuenta(j):
            agregar("💡 ¡Darse Cuenta! Ganás la partida", lambda: P.ganar_darse_cuenta(j), grupo="Ganar")
        vistos = set()
        for ci, cap, combo in P.opciones_capricho(j):
            clave = (ci, tuple(sorted(c.id + c.sub for c in combo)))
            if clave in vistos:
                continue
            vistos.add(clave)
            pago = P.pago_capricho(j, cap)
            en_inv = [c for c in combo if c in j.inversion]
            if P.mania == "recaida" and en_inv:
                pago = max(0, pago - P.r.get("recaida_descuento", 0))
            agregar(f"Capricho {ci + 1} → +{pago} 🍞", lambda ci=ci, combo=combo: P.cumplir_capricho(j, ci, combo) or "capricho",
                    "Entregás: " + ", ".join(c.nombre + (" (de tu Inversión)" if c in en_inv else "") for c in combo), "Caprichos")
        vistos = set()
        for carta in list(j.mano):
            if (carta.id, carta.sub) in vistos or carta.id not in P.efectos:
                continue
            vistos.add((carta.id, carta.sub))
            d = P.defs.get((carta.id, carta.sub), {})
            if "efecto" in d:  # declarativa: el objetivo se elige al resolver
                if carta.id == "darse_cuenta" and P.r.get("amigo_sin_accion") and not P.amigo_libre_usado:
                    def libre(c=carta):  # v1.7: un «¡Date Cuenta!» por turno no gasta acción
                        P.amigo_libre_usado = True
                        P.stats["amigo_libre"] += 1
                        P.jugar_carta(j, c, {})
                        return "amigo_libre"
                    agregar(f"Jugar {self.mesa.titulo(carta)} (no gasta acción)", libre, d.get("regla", ""), "Cartas")
                    continue
                agregar(f"Jugar {self.mesa.titulo(carta)}", lambda c=carta: P.jugar_carta(j, c, {}), d.get("regla", ""), "Cartas")
                continue
            res = P.efectos[carta.id][0](P, j, self, carta)
            if not res:
                continue
            _, params = res
            if params.get("obj") is not None:
                for q in P.jugadores:
                    if q is j or q.contacto_cero:
                        continue
                    pr = dict(params, obj=q)
                    agregar(f"Jugar {self.mesa.titulo(carta)} sobre {q.nombre}", lambda c=carta, pr=pr: P.jugar_carta(j, c, pr),
                            d.get("regla", ""), "Cartas")
            else:
                agregar(f"Jugar {self.mesa.titulo(carta)}", lambda c=carta, pr=params: P.jugar_carta(j, c, pr), d.get("regla", ""), "Cartas")
        if j.migajas >= P.costo_mercado:
            for c in P.mercado:
                agregar(f"Comprar {self.mesa.titulo(c)} (−{P.costo_mercado} 🍞)", lambda c=c: self.comprar(c), grupo="Mercado")
        if P.r.get("releer_chat", True) and j.migajas >= P.r["costo_releer_chat"]:
            vistos = set()
            for c in reversed(P.archivo):
                if (c.id, c.sub) not in vistos:
                    vistos.add((c.id, c.sub))
                    agregar(f"Releer el Chat: {self.mesa.titulo(c)} (−{P.r['costo_releer_chat']} 🍞)", lambda c=c: self.releer(c), grupo="Archivo")
        for c in j.mano:
            agregar(f"Renovar: descartar {self.mesa.titulo(c)} y robar 1", lambda c=c: self.renovar(c), grupo="Renovar")
        agregar("Terminar mis acciones", lambda: False, grupo="Fin")
        r = self.preguntar("accion", f"Paso 3 · Elegí una acción ({self.mesa.acciones_usadas + 1}/{P.r['acciones_por_turno']})", ops)
        i = int(r) if r is not None and str(r).isdigit() and int(r) < len(fns) else len(fns) - 1
        hecho = fns[i]()
        if hecho is False:
            return False
        if hecho == "amigo_libre":
            return hecho
        self.mesa.acciones_usadas += 1
        return hecho or True

    def cerrar_turno(self):
        P, j = self.p, self.j
        if j.mano and P.r["borrador_max"] > 0:
            ops = [{"id": str(c.uid), "texto": self.mesa.titulo(c)} for c in j.mano] + [{"id": "no", "texto": "No guardar nada"}]
            r = self.preguntar("borrador", "Paso 4 · ¿Qué carta guardás boca abajo en tu Borrador?", ops)
            c = next((x for x in j.mano if str(x.uid) == str(r)), None)
            if c:
                j.mano.remove(c)
                j.borrador = c
        while len(j.mano) > P.r["mano_max"]:
            ops = [{"id": str(c.uid), "texto": self.mesa.titulo(c)} for c in j.mano]
            r = self.preguntar("descarte", f"Te pasaste del límite de mano ({P.r['mano_max']}). Descartá 1 carta.", ops)
            c = next((x for x in j.mano if str(x.uid) == str(r)), None) or self.peor_carta()
            P.descartar(j, c)

    # --- decisiones dentro de un efecto
    def quiere_reaccionar(self, severidad, carta_id=None):
        P = self.p
        actor = self.mesa.turno_de
        carta = P.carta_en_juego
        que = f"{actor.nombre if actor else 'Alguien'} te juega {self.mesa.titulo(carta)}" if carta else "Te afecta un efecto"
        r = self.preguntar("reaccion", f"⚡ {que}. ¿Reaccionás con {REACCIONES.get(carta_id, carta_id)}?",
                           [{"id": "si", "texto": "Sí, reacciono"}, {"id": "no", "texto": "No"}])
        return r == "si"

    def elegir_dilema(self, op, actor):
        carta = self.p.carta_en_juego
        r = self.preguntar("dilema", f"💡 {actor.nombre} te juega {self.mesa.titulo(carta) if carta else '«¡Date Cuenta!»'}. ¿Qué hacés?", [
            {"id": "negarse", "texto": "Negarse («esta vez va a cambiar»)", "detalle": texto_ops(op["negarse"])},
            {"id": "aceptar", "texto": "Aceptar la crítica («tenías razón»)", "detalle": texto_ops(op["aceptar"])}])
        return "aceptar" if r == "aceptar" else "negarse"

    def elegir_objetivos(self, objs, n, efecto):
        elegidos = []
        restantes = list(objs)
        while restantes and len(elegidos) < n:
            ops = [{"id": str(q.idx), "texto": f"{q.nombre} ({q.migajas} 🍞)"} for q in restantes]
            if elegidos:
                ops.append({"id": "listo", "texto": "Listo"})
            r = self.preguntar("objetivo", f"Elegí a quién apuntar ({texto_ops(efecto)})", ops)
            q = next((x for x in restantes if str(x.idx) == str(r)), None)
            if not q:
                break
            elegidos.append(q)
            restantes.remove(q)
        return elegidos or objs[:1]

    def elegir_opcion(self, opciones):
        ops = [{"id": str(i), "texto": texto_ops(o)} for i, o in enumerate(opciones)]
        r = self.preguntar("opcion", "La carta te deja elegir:", ops)
        return int(r) if r is not None and str(r).isdigit() and int(r) < len(opciones) else 0


class PartidaMesa(Partida):
    def __init__(self, mesa, *a, **k):
        self.mesa = mesa
        super().__init__(*a, **k)

    def turno(self, j):
        self.mesa.turno_de = j
        self.mesa.acciones_usadas = 0
        super().turno(j)
        if not self.bots[j.idx].humano and self.mesa.pausa_ia and self.ganador is None:
            self.mesa.preguntar(None, "continuar", f"{j.nombre} terminó su turno.",
                                [{"id": "ok", "texto": "Siguiente turno ▶"}])


# ------------------------------------------------------------------ la mesa
class Mesa:
    def __init__(self, variante="v1_6_oficial", jugadores=None, conquista=None, semilla=None, pausa_ia=True, sortear=False):
        sim, variantes = cargar_config()
        if variante not in variantes:
            raise ValueError(f"Variante desconocida: {variante}")
        jugadores = jugadores or []
        if not 3 <= len(jugadores) <= 6:
            raise ValueError("La mesa necesita entre 3 y 6 jugadores")
        self.semilla = semilla if semilla not in (None, "") else int(time.time())
        rng = random.Random(self.semilla)
        if sortear:
            rng.shuffle(jugadores)
        reglas = dict(variantes[variante])
        if conquista:
            reglas["conquista"] = conquista
        conqs = cargar_conquistas()
        elegida = reglas.get("conquista", "aleatoria")
        conq = rng.choice(conqs) if elegida in (None, "", "aleatoria") else next(c for c in conqs if c["id"] == elegida)
        params = dict(sim["perfiles"])
        params["humano"] = dict(sim["perfiles"].get("adaptativo", {}), modo="adaptativo")
        perfiles = [("humano" if x.get("tipo") == "humano" else (x.get("perfil") or "adaptativo")) for x in jugadores]
        cartas = cargar_cartas()

        self.variante = variante
        self.pausa_ia = pausa_ia
        self.lineas = []
        self.pendiente = None
        self.respuesta = None
        self.evento = threading.Event()
        self.lock = threading.RLock()
        self.cerrada = False
        self.error = None
        self.turno_de = None
        self.acciones_usadas = 0
        self.contador = 0

        self.P = PartidaMesa(self, reglas, cartas, conq, perfiles, params, rng, narrar=True)
        self.P.lineas = self.lineas
        for jug, datos in zip(self.P.jugadores, jugadores):
            jug.alias = (datos.get("nombre") or "").strip() or f"Jugador {jug.idx + 1}"
            if perfiles[jug.idx] != "humano":
                jug.alias += f" 🤖"
            if perfiles[jug.idx] == "humano":
                self.P.bots[jug.idx] = BotHumano(self.P, jug, params["humano"], self)
        self.hilo = threading.Thread(target=self._correr, daemon=True)
        self.hilo.start()

    # --- hilo de la partida
    def _correr(self):
        with self.lock:
            try:
                self.P.jugar()
            except Cancelada:
                pass
            except FinPartida:
                pass
            except Exception as e:  # noqa: BLE001
                import traceback
                traceback.print_exc()
                self.error = f"{type(e).__name__}: {e}"
            self.pendiente = None

    def preguntar(self, jugador, tipo, texto, opciones, extra=None):
        if self.cerrada:
            raise Cancelada
        self.contador += 1
        self.pendiente = {"id": self.contador, "jugador": jugador.idx if jugador is not None else None,
                          "nombre": jugador.nombre if jugador is not None else None,
                          "tipo": tipo, "texto": texto, "opciones": opciones, "extra": extra or {}}
        self.respuesta = None
        self.evento.clear()
        self.lock.release()  # deja leer el estado mientras espera
        try:
            while not self.evento.wait(0.5):
                if self.cerrada:
                    raise Cancelada
        finally:
            self.lock.acquire()
        if self.cerrada:
            raise Cancelada
        self.pendiente = None
        return self.respuesta

    def responder(self, id_pregunta, respuesta):
        if not self.pendiente or self.pendiente["id"] != id_pregunta:
            return False
        self.respuesta = respuesta
        self.evento.set()
        return True

    def cerrar(self):
        self.cerrada = True
        self.evento.set()

    # --- acciones de trato
    def proponer_trato(self, j, r):
        P = self.P
        q = next((x for x in P.jugadores if x.idx == r.get("socio") and x is not j), None)
        if not q:
            return False
        pedida = next((c for c in q.mano if str(c.uid) == str(r.get("pide"))), None)
        dada = next((c for c in j.mano if str(c.uid) == str(r.get("da"))), None)
        k = max(0, min(int(r.get("migajas") or 0), j.migajas))
        # v1.5: promesa de Migajas para después (nada obliga a cumplirla)
        prom = max(0, min(int(r.get("promesa") or 0), 5)) if P.r.get("promesas", True) else 0
        if not pedida or (not dada and not k and not prom):
            P.log(f"🤝 {j.nombre}: la propuesta está incompleta (pedí una carta y ofrecé una carta, Migajas o una promesa)")
            return False
        partes = [x for x in ((dada.nombre if dada else ""), (f"{k} 🍞" if k else ""), (f"la promesa de {prom} 🍞 🤞" if prom else "")) if x]
        oferta = " + ".join(partes)
        bq = P.bots[q.idx]
        if bq.humano:
            acepta = self.preguntar(q, "aceptar_trato", f"🤝 {j.nombre} te ofrece {oferta} por tu {pedida.nombre}. ¿Aceptás?",
                                    [{"id": "si", "texto": "Acepto"}, {"id": "no", "texto": "No, gracias"}]) == "si"
        else:
            bono = P.bono_para(q)
            recibe = ((bq.valor(dada, q.mano) if dada else 0) + k * max(bq.vm(), 0.3) + bono * max(bq.vm(), 0) + 0.3
                      + prom * P.confianza(j) * bq.prm.get("credulidad", 1.0) * max(bq.vm(), 0.3))
            acepta = recibe >= bq.valor(pedida, q.mano) and not (
                j.migajas >= P.r["meta_migajas"] - 8 and bq.amenaza(j) >= max(bq.amenaza(x) for x in P.jugadores if x is not q))
        if not acepta:
            P.log(f"🤝 {q.nombre} rechaza el trato de {j.nombre} ({oferta} por {pedida.nombre})")
            return False
        q.mano.remove(pedida)
        j.mano.append(pedida)
        if dada:
            j.mano.remove(dada)
            q.mano.append(dada)
        if k:
            P.transferir(j, q, k)
        if prom:
            P.promesas.append((j, q, prom))
            P.stats["promesas"] += 1
        P.stats["tratos"] += 1
        P.log(f"🤝 Trato: {j.nombre} recibe {pedida.nombre} de {q.nombre} a cambio de {oferta}")
        bono_s = P.bono_para(q)
        if bono_s:  # Bono de Trato: el socio cobra del Banco
            P.stats["bono_trato"] += P.del_banco(q, bono_s)
        if P.mania == "peaje_validacion" and any(e in ("PUBLICO", "ELOGIO") for c in (pedida, dada) if c for e in c.etiquetas):
            P.del_banco(j, 1)
            P.del_banco(q, 1)
        if P.mania == "cotizacion_alta" and dada:
            P.robar(j)
        return True

    def trueque_descarte(self, j, uids):
        P = self.P
        top = P.archivo.pop()
        elegidas = [c for c in j.mano if str(c.uid) in {str(u) for u in uids}][:2]
        while len(elegidas) < 2:
            elegidas.append(next(c for c in j.mano if c not in elegidas))
        for c in elegidas:
            P.descartar(j, c)
        j.mano.append(top)
        P.stats["trueques_descarte"] += 1
        P.log(f"{j.nombre} hace Trueque de Descarte: toma {top.nombre}")

    # --- estado para el tablero
    def titulo(self, c):
        if c is None:
            return ""
        d = self.P.defs.get((c.id, c.sub), {})
        sub = d.get("subtitulo") or ""
        return f"{d.get('icono', '')} {c.nombre}{(' ' + sub) if sub else ''}".strip()

    def carta(self, c):
        d = self.P.defs.get((c.id, c.sub), {})
        return {"uid": c.uid, "id": c.id, "nombre": c.nombre, "sub": d.get("subtitulo", ""), "familia": c.familia,
                "icono": d.get("icono", ""), "etiquetas": list(c.etiquetas), "regla": d.get("regla", ""),
                "frase": d.get("frase", ""), "red_flag": c.es_red_flag}

    def estado(self, ver_todo=False, ver_turno=False):
        """ver_turno: el jugador humano del turno pidió ver sus cartas (en cualquier momento del turno)."""
        with self.lock:
            P = self.P
            pend = self.pendiente
            mira = pend["jugador"] if pend else None
            humanos = {j.idx for j in P.jugadores if P.bots[j.idx].humano}
            if mira is None and self.turno_de is not None and self.turno_de.idx in humanos:
                mira = self.turno_de.idx
            turno_idx = self.turno_de.idx if self.turno_de is not None and self.turno_de.idx in humanos else None
            jugadores = []
            lider = max(j.migajas for j in P.jugadores)
            for j in P.jugadores:
                visible = (ver_todo or j.idx == mira or (len(humanos) == 1 and j.idx in humanos)
                           or (ver_turno and j.idx == turno_idx))
                m = j.montones()
                jugadores.append({
                    "idx": j.idx, "nombre": j.nombre, "humano": j.idx in humanos, "perfil": j.perfil,
                    "migajas": j.migajas, "lider": j.migajas == lider, "turno": self.turno_de is j,
                    "mano_n": len(j.mano), "mano": [self.carta(c) for c in j.mano] if visible else None,
                    "borrador": (self.carta(j.borrador) if visible else True) if j.borrador else None,
                    "inversion": [dict(self.carta(c), boca_abajo=c.uid in j.boca_abajo) for c in j.inversion],
                    "renta": [f for f in FAMILIAS_RENTA if m[f] >= P.umbral],
                    "red_flags": j.red_flags() if visible else None,
                    "protegido": j.contacto_cero, "necesito_tiempo": bool(j.necesito_tiempo),
                    "puede_salir": P.puede_darse_cuenta(j) if visible and j.tiene("darse_cuenta") else False,
                })
            conq = P.conq
            dc = P.r["darse_cuenta"]
            return {
                "variante": self.variante, "semilla": self.semilla, "ronda": P.ronda,
                "conquista": {"nombre": conq["nombre"], "mania": conq.get("mania", ""),
                              "dificultad": conq.get("dificultad_medida", conq.get("dificultad")),
                              "caprichos": [{"n": i + 1, "pide": texto_requisito(c["pide"]), "paga": c["paga"],
                                             "distintas": bool(c.get("distintas") or c.get("distintas_en")),
                                             "incluye": c.get("incluye_etiqueta")} for i, c in enumerate(conq["caprichos"])]},
                "reglas": {"meta": P.r["meta_migajas"], "rf_salir": dc["red_flags_necesarias"], "migajas_salir": dc["migajas_max"],
                           "limite_inversion": P.limite_inv, "mano_max": P.r["mano_max"], "costo_mercado": P.costo_mercado,
                           "costo_releer": P.r["costo_releer_chat"], "acciones": P.r["acciones_por_turno"]},
                "banco": P.banco, "mazo": len(P.mazo), "archivo_n": len(P.archivo),
                "archivo_top": self.carta(P.archivo[-1]) if P.archivo else None,
                "mercado": [self.carta(c) for c in P.mercado],
                "jugadores": jugadores, "mira": mira,
                "pendiente": pend, "log": self.lineas[-250:],
                "terminada": P.ganador is not None or P.tipo == "trabada" or not self.hilo.is_alive(),
                "ganador": P.ganador.nombre if P.ganador else None, "tipo_victoria": P.tipo, "error": self.error,
            }
