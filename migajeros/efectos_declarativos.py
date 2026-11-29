"""Efectos declarativos (v1.3): una carta nueva se agrega escribiendo su "efecto" en el JSON de cartas.

Un efecto es una lista de operaciones que se aplican en orden. Cada operación es un dict con "op" y parámetros.
"Sujeto" es quien recibe la operación: al nivel de la carta es quien la juega; dentro de "atacar" es el objetivo.

  Operaciones sobre el sujeto
    {"op": "ganar", "n": 1}                 gana n Migajas del Banco (captar atención)
    {"op": "pagar", "n": 1}                 devuelve n Migajas al Banco (no se puede evitar)
    {"op": "perder", "n": 2}                pierde n Migajas al Banco (dentro de un ataque: lo reducen No vi / Fingir)
    {"op": "robar", "n": 1}                 roba n cartas del mazo
    {"op": "invertir", "n": 2, "boca_abajo": true}
                                            mete n cartas de su mano (las que elige) en su Inversión;
                                            boca abajo = "en negación": cuentan para el límite pero no dan renta
    {"op": "invertir_azar", "n": 1}         mete n cartas de su mano al azar en su Inversión
    {"op": "invertir_mazo", "n": 2}         mete las n cartas de arriba del mazo boca abajo en su Inversión
                                            (en negación: cuentan para el límite y para Darse Cuenta, sin renta)
    {"op": "limpiar", "n": 3}               baraja hasta n cartas de su Inversión al mazo (99 = toda)
    {"op": "descartar", "n": 1}             descarta n cartas de su mano al azar
    {"op": "dar_carta", "n": 1}             le da n cartas de su mano (las elige él) a quien jugó la carta
    {"op": "quitar_carta", "n": 1}          quien jugó la carta le saca n cartas al azar de la mano
    {"op": "proteger"}                      nadie puede apuntarle ni darle Migajas hasta su próximo turno
    {"op": "recuperar", "familia": "HISTERIQUEO"}
                                            recupera del Archivo la mejor carta de esa familia
  Operaciones de estructura
    {"op": "atacar", "a": "rival" | "lider" | "rivales", "n": 2, "efecto": [...]}
                                            elige objetivo(s) y les aplica el efecto (se puede cancelar con Excusas)
    {"op": "elegir", "opciones": [[...], [...]]}
                                            quien juega elige una de las listas
    {"op": "dilema", "negarse": [...], "aceptar": [...]}
                                            el SUJETO elige (se usa en «¡Amigo, Date Cuenta!»)

Si una carta necesita algo que no existe, se agrega una operación nueva en OPS (valor + ejecución) o,
para casos muy particulares, un efecto en código en efectos.py / efectos_v1_2.py (ver README, "Cómo agregar una carta").
"""
from .efectos import dano, elegir_para_romper, rivales, sospechoso_salida, valor_limpiar
from .estado import FAMILIAS_RENTA

MANO = {"invertir_azar", "quitar_carta", "dar_carta", "descartar", "invertir"}


# ---------------------------------------------------------------- utilidades
def _n(op, defecto=1):
    return op.get("n", defecto)


def _rentas(P, q):
    m = q.montones()
    return sum(1 for f in FAMILIAS_RENTA if m[f] >= P.umbral)


def es_ataque(ops):
    return any(o["op"] == "atacar" or (o["op"] == "elegir" and any(es_ataque(x) for x in o["opciones"]))
               for o in ops)


def _pierde_total(ops):
    return sum(_n(o) for o in ops if o["op"] == "perder")


def _toca_mano(ops):
    return any(o["op"] in MANO for o in ops)


def _objetivos(P, actor, op):
    a = op.get("a", "rival")
    if a == "lider":
        otros = [q for q in P.jugadores if q is not actor]
        tope = max(q.migajas for q in otros)
        if actor.migajas > tope:
            return []
        return [q for q in otros if q.migajas == tope and not q.contacto_cero]
    return rivales(P, actor)


# ---------------------------------------------------------------- valuación
def costo_crisis(P, q):
    """Lo que le cuesta a q una Crisis de Papelón: la renta que pierde, la multa y las cartas que se van."""
    return 2.0 * _rentas(P, q) + P.r["crisis_multa"] + 0.2 * len(q.inversion)


def valor(P, decisor, ops, sujeto, actor):
    """Valor de aplicar `ops` a `sujeto`, visto por `decisor` (el sujeto mismo o quien atacó)."""
    return sum(valor_op(P, decisor, o, sujeto, actor) for o in ops)


def elegir_rama(P, sujeto, op, actor):
    """El sujeto elige la rama del dilema que más le conviene. Devuelve 'negarse' o 'aceptar'."""
    vn = valor(P, sujeto, op["negarse"], sujeto, actor)
    va = valor(P, sujeto, op["aceptar"], sujeto, actor)
    return "negarse" if vn > va else "aceptar"


def valor_op(P, decisor, o, s, actor):
    bot = P.bots[decisor.idx]
    propio = decisor is s
    k = o["op"]
    n = _n(o)
    if k == "atacar":
        objs = _objetivos(P, actor, o)
        vals = sorted((valor(P, actor, o["efecto"], q, actor) for q in objs), reverse=True)
        if o.get("a") == "rivales":
            return sum(v for v in vals[:n] if v > 0)
        return vals[0] if vals else 0
    if k == "elegir":
        return max(valor(P, decisor, x, s, actor) for x in o["opciones"])
    if k == "dilema":
        rama = elegir_rama(P, s, o, actor)
        return valor(P, decisor, o[rama], s, actor)
    vm = bot.vm()
    mano = s.mano
    vals_mano = sorted(P.bots[s.idx].valor(c, mano) for c in mano)
    prom = sum(vals_mano) / len(vals_mano) if vals_mano else 0
    if propio:
        if k == "ganar":
            g = min(n, P.banco)
            return g * vm + (100 if g and s.migajas + g >= P.r["meta_migajas"] else 0)
        if k in ("pagar", "perder"):
            return -min(n, s.migajas) * vm
        if k == "robar":
            return 1.0 * n
        if k in ("invertir", "invertir_azar"):
            c = min(n, len(mano))
            base = sum(vals_mano[:c]) if k == "invertir" else prom * c
            v = -0.6 * base
            if bot.en_salida():
                v -= 4.0 * c
            else:
                v += (-0.4 if o.get("boca_abajo") else 0.4) * c
            if c and len(s.inversion) + c > P.limite_inv:
                v -= costo_crisis(P, s)
            return v
        if k == "invertir_mazo":
            v = (-4.0 if bot.en_salida() else -0.5) * n
            if len(s.inversion) + n > P.limite_inv:
                v -= costo_crisis(P, s)
            return v
        if k == "limpiar":
            c = min(n, len(s.inversion))
            if decisor is actor and s is actor:
                return valor_limpiar(bot, c) + 0.5 * min(c, len(s.boca_abajo))
            return (2.0 * c if bot.en_salida() else -1.5 * _rentas(P, s) * (1 if c else 0) + 0.3 * min(c, len(s.boca_abajo)))
        if k == "descartar":
            return -0.6 * prom * min(n, len(mano))
        if k in ("dar_carta", "quitar_carta"):
            c = min(n, len(mano))
            return -(sum(vals_mano[:c]) if k == "dar_carta" else prom * c)
        if k == "proteger":
            return 1.8 if s.migajas >= P.lider() else 0.3
        if k == "recuperar":
            cand = [c for c in P.archivo if c.familia == o.get("familia")]
            return 0.7 * max((bot.valor(c, s.mano) for c in cand), default=0)
        return 0
    # visto por quien ataca a s
    if k in ("perder", "pagar"):
        p = min(n, s.migajas)
        if sospechoso_salida(P, s):
            return -0.3 * p  # bajarle Migajas a quien busca salir lo acerca al tope: lo ayuda
        return dano(bot, s, p) + (0.3 if p else 0)
    if k == "ganar":
        return -0.08 * bot.amenaza(s) * n - (100 if s.migajas + n >= P.r["meta_migajas"] else 0)
    if k in ("invertir", "invertir_azar", "invertir_mazo"):
        c = n if k == "invertir_mazo" else min(n, len(s.mano))
        v = 0.5 * c + (2.0 if c and sospechoso_salida(P, s) else 0)
        if c and len(s.inversion) + c > P.limite_inv:
            v += 0.5
        return v
    if k == "limpiar":
        c = min(n, len(s.inversion))
        if not c:
            return 0
        return 2.0 * _rentas(P, s) + 0.1 * bot.amenaza(s) - (1.0 * c if sospechoso_salida(P, s) else 0)
    if k == "robar":
        return -0.5 * n
    if k == "descartar":
        return 0.4 * min(n, len(s.mano))
    if k in ("dar_carta", "quitar_carta"):
        return 1.0 * min(n, len(s.mano))
    if k == "proteger":
        return -0.5
    return 0


# ---------------------------------------------------------------- ejecución
def ejecutar(P, ops, sujeto, actor, mods=None):
    mods = mods or {"reduccion": 0, "elige": False}
    for o in ops:
        ejecutar_op(P, o, sujeto, actor, mods)


def _invertir(P, q, cartas, boca_abajo):
    for c in cartas:
        q.mano.remove(c)
        if boca_abajo:
            q.boca_abajo.add(c.uid)
    if cartas:
        P.meter_inversion(q, cartas)


def ejecutar_op(P, o, s, actor, mods):
    k = o["op"]
    n = _n(o)
    bs = P.bots[s.idx]
    if k == "atacar":
        objs = _objetivos(P, actor, o)
        con_valor = sorted(objs, key=lambda q: (-valor(P, actor, o["efecto"], q, actor), q.idx))
        elegidos = con_valor[:n] if o.get("a") == "rivales" else con_valor[:1]
        if o.get("a") == "rivales":
            elegidos = [q for q in elegidos if valor(P, actor, o["efecto"], q, actor) > 0] or elegidos[:1]
        if P.bots[actor.idx].humano and len(objs) > 1 and o.get("a") != "lider":
            elegidos = P.bots[actor.idx].elegir_objetivos(objs, n if o.get("a") == "rivales" else 1, o["efecto"])
        for q in elegidos:
            m = P.resolver_ataque(actor, q, pierde=_pierde_total(o["efecto"]), toca_mano=_toca_mano(o["efecto"]))
            if m is not None:
                ejecutar(P, o["efecto"], q, actor, m)
    elif k == "elegir":
        mejor = max(range(len(o["opciones"])), key=lambda i: valor(P, actor, o["opciones"][i], s, actor))
        if P.bots[actor.idx].humano:
            mejor = P.bots[actor.idx].elegir_opcion(o["opciones"])
        ejecutar(P, o["opciones"][mejor], s, actor, mods)
    elif k == "dilema":
        rama = bs.elegir_dilema(o, actor) if bs.humano else elegir_rama(P, s, o, actor)
        P.stats["dc_" + rama] += 1
        if P.carta_en_juego is not None and P.carta_en_juego.sub:
            P.stats[f"dil_{P.carta_en_juego.sub}_{rama}"] += 1
        P.log(f"   {s.nombre} elige {rama.upper()}")
        ejecutar(P, o[rama], s, actor, mods)
    elif k == "ganar":
        P.del_banco(s, n)
    elif k == "pagar":
        P.al_banco(s, n)
    elif k == "perder":
        red = mods["reduccion"] if s is not actor else 0
        P.al_banco(s, max(0, min(n, s.migajas) - red))
    elif k == "robar":
        P.robar(s, n)
    elif k == "invertir":
        cartas = sorted(s.mano, key=lambda c: bs.valor(c, s.mano))[:n]
        _invertir(P, s, cartas, o.get("boca_abajo"))
    elif k == "invertir_azar":
        cartas = [c for c in (P.tomar_de_mano(s, mods) for _ in range(min(n, len(s.mano)))) if c]
        s.mano.extend(cartas)  # tomar_de_mano las sacó; _invertir las vuelve a sacar
        _invertir(P, s, cartas, o.get("boca_abajo"))
    elif k == "invertir_mazo":
        cartas = [c for c in (P.robar_mazo() for _ in range(n)) if c]
        s.mano.extend(cartas)
        _invertir(P, s, cartas, True)
    elif k == "limpiar":
        c = min(n, len(s.inversion))
        if not c:
            return
        if s is actor:  # elige él: primero las de negación y las que no rompen montones
            m = s.montones()
            orden = sorted(s.inversion, key=lambda x: (x.uid not in s.boca_abajo, m.get(x.familia, 0)))
            elegidas = s.inversion[:c] if bs.en_salida() else orden[:c]
        else:
            elegidas = elegir_para_romper(P, s, c)
        P.barajar_de_inversion(s, elegidas)
    elif k == "descartar":
        for _ in range(min(n, len(s.mano))):
            P.descartar(s, P.rng.choice(s.mano))
    elif k == "dar_carta":
        for _ in range(min(n, len(s.mano))):
            c = min(s.mano, key=lambda x: bs.valor(x, s.mano))
            s.mano.remove(c)
            actor.mano.append(c)
    elif k == "quitar_carta":
        for _ in range(n):
            c = P.tomar_de_mano(s, mods)
            if c:
                actor.mano.append(c)
    elif k == "proteger":
        s.contacto_cero = True
    elif k == "recuperar":
        cand = [c for c in P.archivo if c.familia == o.get("familia")]
        if cand:
            c = max(cand, key=lambda x: bs.valor(x, s.mano))
            P.archivo.remove(c)
            s.mano.append(c)
    else:
        raise ValueError(f"Operación de efecto desconocida: {k}")


# ---------------------------------------------------------------- adaptador al formato (evaluar, ejecutar)
def par_declarativo(P):
    """Devuelve (evaluar, ejecutar) que leen el efecto de la definición JSON de la carta."""
    def ev(P_, j, bot, carta):
        d = P_.defs[(carta.id, carta.sub)]
        if d.get("reservar_para_salida") and bot.en_salida() and sum(
                c.id == carta.id for c in j.cartas_propias()) <= 1:
            return None
        return valor(P_, j, d["efecto"], j, j) + d.get("bono_eval", 0), {}

    def ej(P_, j, prm):
        d = P_.defs[(P_.carta_en_juego.id, P_.carta_en_juego.sub)]
        ejecutar(P_, d["efecto"], j, j)

    return ev, ej
