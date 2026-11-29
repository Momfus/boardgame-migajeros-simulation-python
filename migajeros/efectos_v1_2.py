"""Efectos de cartas del reglamento v1.2 (Migajeros_GDD_v1-2.md).

Solo se redefinen las cartas cuyo efecto cambia respecto de v1.1; el resto se hereda de efectos.py.
Principios v1.2:
  * Captar atención (Histeriqueo) da Migajas, siempre desde el Banco. Nadie le "roba" Migajas a otro para sí.
  * Lo que un rival pierde por un ataque va al Banco.
  * Darse Cuenta y las cartas de "no invertir" (Realidad) QUITAN Migajas o cuestan Migajas; nunca le dan
    Migajas a quien las juega.
  * «¡Amigo, Date Cuenta!»: el objetivo elige NEGARSE (conserva o gana algo del Banco, pero se hunde: cartas
    de su mano a su Inversión) o ACEPTAR LA CRÍTICA (pierde Migajas al Banco y limpia algo de su Inversión).
    Las 4 copias de Darse Cuenta son variantes con el mismo título (campo "sub").
Cada carta: (evaluar, ejecutar) con la misma firma que efectos.py.
"""
from .efectos import dano, elegir_para_romper, rivales, sospechoso_salida, top, valor_limpiar
from .estado import FAMILIAS_RENTA

EFECTOS_V12 = {}


def efecto(carta_id):
    def deco(par):
        EFECTOS_V12[carta_id] = par
        return par
    return deco


def _invertir_de_mano(P, q, k, bq=None):
    """q mete k cartas de su mano (las de menor valor para él) en su propia Inversión."""
    bq = bq or P.bots[q.idx]
    cartas = sorted(q.mano, key=lambda c: bq.valor(c, q.mano))[:k]
    for c in cartas:
        q.mano.remove(c)
    if cartas:
        P.meter_inversion(q, cartas)
    return cartas


def _cerca_meta(P, q, extra):
    return q.migajas + extra >= P.r["meta_migajas"]


# ---------------------------------------------------------------- HISTERIQUEO (captar atención)
def ev_ghosting(P, j, bot, carta):
    q = top(P, j, bot, lambda q: q.migajas > 0)
    gana = 1 if P.banco else 0
    if not q and not gana:
        return None
    return gana * bot.vm() + (dano(bot, q, 1) + 0.3 if q else 0), {"obj": q}


def ej_ghosting(P, j, prm):
    q = prm["obj"]
    P.del_banco(j, 1)
    if q:
        mods = P.resolver_ataque(j, q, pierde=1)
        if mods:
            P.robar_migajas(j, q, 1, mods, destino="banco")


efecto("ghosting")((ev_ghosting, ej_ghosting))


def ev_love_bombing(P, j, bot, carta):
    if P.banco < 2:
        return None
    resto = [c for c in j.mano if c is not carta]
    costo = min((bot.valor(c, resto) for c in resto), default=0) * 0.4
    if resto and len(j.inversion) + 1 > P.limite_inv:
        costo += 0.8 * len(j.inversion)
    if bot.en_salida() and resto:
        costo += 3.0
    return 2 * bot.vm() - costo, {}


def ej_love_bombing(P, j, prm):
    P.del_banco(j, 2)
    _invertir_de_mano(P, j, 1)


efecto("love_bombing")((ev_love_bombing, ej_love_bombing))


def ev_breadcrumbing(P, j, bot, carta):
    rs = sorted([q for q in rivales(P, j) if q.migajas > 0], key=lambda q: -bot.amenaza(q))[:2]
    gana = 1 if P.banco else 0
    if not rs and not gana:
        return None
    return gana * bot.vm() + sum(dano(bot, q, 1) for q in rs) + 0.3 * len(rs), {"victimas": rs}


def ej_breadcrumbing(P, j, prm):
    P.del_banco(j, 1)
    for v in prm["victimas"]:
        mods = P.resolver_ataque(j, v, pierde=1)
        if mods:
            P.robar_migajas(j, v, 1, mods, destino="banco")


efecto("breadcrumbing")((ev_breadcrumbing, ej_breadcrumbing))


def ev_celos(P, j, bot, carta):
    q = top(P, j, bot)
    if not q:
        return None
    return 0.8 + dano(bot, q, 2) * 0.7, {"obj": q}


def ej_celos(P, j, prm):
    q = prm["obj"]
    mods = P.resolver_ataque(j, q, pierde=2, toca_mano=True)
    if mods is None:
        return
    bq, bot = P.bots[q.idx], P.bots[j.idx]
    costo_pagar = min(2, q.migajas) * bq.vm()
    costo_mostrar = max((bq.valor(c, q.mano) for c in q.mano), default=0) - 1
    if q.migajas >= 1 and (costo_pagar <= costo_mostrar or not q.mano):
        P.robar_migajas(j, q, 2, mods, destino="banco")
        P.log(f"   {q.nombre} pierde 2 Migajas al Banco")
    elif q.mano:
        c = P.tomar_de_mano(q, mods, quien_elige=bot)
        if j.mano:
            dar = bot.peor_carta()
            j.mano.remove(dar)
            q.mano.append(dar)
        j.mano.append(c)


efecto("celos")((ev_celos, ej_celos))


def ev_capturas(P, j, bot, carta):
    rs = sorted(rivales(P, j), key=lambda q: -bot.amenaza(q))[:2]
    if len(rs) < 2:
        return None
    perdedor = max(rs, key=lambda q: q.migajas)
    return bot.vm() + dano(bot, perdedor, 2) + 0.2, {"a": rs[0], "b": rs[1]}


def ej_capturas(P, j, prm):
    a, b = prm["a"], prm["b"]
    P.del_banco(j, 1)
    ma = P.resolver_ataque(j, a, pierde=2 if a.migajas >= b.migajas else 0, toca_mano=True)
    mb = P.resolver_ataque(j, b, pierde=2 if b.migajas > a.migajas else 0, toca_mano=True)
    perdedor, mods = (a, ma) if a.migajas >= b.migajas else (b, mb)
    if mods:
        P.robar_migajas(j, perdedor, 2, mods, destino="banco")
    if ma and mb:
        de_a = [P.tomar_de_mano(a, ma) for _ in range(2)]
        de_b = [P.tomar_de_mano(b, mb) for _ in range(2)]
        a.mano += [c for c in de_b if c]
        b.mano += [c for c in de_a if c]


efecto("capturas")((ev_capturas, ej_capturas))


def ev_volvi_ex(P, j, bot, carta):
    hist = [c for c in P.archivo if c.familia == "HISTERIQUEO"]
    if not hist and not P.banco:
        return None
    mejor = max(hist, key=lambda c: bot.valor(c, j.mano)) if hist else None
    return (bot.valor(mejor, j.mano) * 0.7 if mejor else 0) + bot.vm(), {"carta": mejor}


def ej_volvi_ex(P, j, prm):
    c = prm["carta"]
    if c and c in P.archivo:
        P.archivo.remove(c)
        j.mano.append(c)
    P.del_banco(j, 1)


efecto("volvi_ex")((ev_volvi_ex, ej_volvi_ex))


def ev_rf_fantasma(P, j, bot, carta):
    q = top(P, j, bot)
    if not q:
        return None
    n = min(2, q.migajas)
    bonus = 2.0 if sospechoso_salida(P, q) else 0.5
    return dano(bot, q, n) * 1.3 + bonus, {"obj": q}


def ej_rf_fantasma(P, j, prm):
    q = prm["obj"]
    mods = P.resolver_ataque(j, q, pierde=2, toca_mano=True)
    if mods is None:
        return
    P.robar_migajas(j, q, 2, mods, destino="banco")
    c = P.tomar_de_mano(q, mods)
    if c:
        P.meter_inversion(q, [c])


efecto("rf_fantasma")((ev_rf_fantasma, ej_rf_fantasma))


# ---------------------------------------------------------------- DARSE CUENTA (4 variantes)
# Cada variante: negarse = (Migajas que gana del Banco, cartas de su mano a su Inversión, cartas que descarta,
#                           cartas que le da a quien juega la carta)
#                aceptar = (Migajas que pierde al Banco, cartas de su Inversión que baraja al mazo,
#                           pierde 1 Migaja extra por carta de Inversión (bool))
DC_VARIANTES = {
    "usando":   {"negarse": (1, 2, 0, 0), "aceptar": (3, 2, False)},
    "visto":    {"negarse": (0, 1, 1, 0), "aceptar": (2, 1, False)},
    "capturas": {"negarse": (0, 1, 0, 1), "aceptar": (2, 0, False)},
    "grupo":    {"negarse": (2, 3, 0, 0), "aceptar": (3, 99, False)},
}
DC_NOMBRES = {"usando": "«¡Amigo, te está usando!»", "visto": "«¡Amigo, te clavó el visto!»",
              "capturas": "«¡Amigo, mirá las capturas!»", "grupo": "«¡Amigo, el grupo opina!»"}


def _dc_def(P, carta):
    return DC_VARIANTES.get(carta.sub or "usando", DC_VARIANTES["usando"])


def perdida_aceptar(q, d):
    pierde, _, por_inv = d["aceptar"]
    if por_inv:
        pierde = min(4, len(q.inversion))
    return min(pierde, q.migajas)


def costos_reaccion(P, q, d):
    """Costo subjetivo (para el bot de q) de negarse y de aceptar. Menor = preferido."""
    bq = P.bots[q.idx]
    vm = bq.vm()
    sal = bq.en_salida()
    gana, a_inv, descarta, da = d["negarse"]
    gana = min(gana, P.banco)
    if _cerca_meta(P, q, gana) and gana:
        return -1e6, 0  # negarse lo corona: siempre se niega
    peores = sorted((bq.valor(c, q.mano) for c in q.mano))
    k = min(len(peores), a_inv + descarta + da)
    c_neg = sum(peores[:k]) * 0.6 - gana * vm
    if a_inv:
        nuevas = min(a_inv, len(q.mano))
        c_neg += (4.0 * nuevas if sal else -0.4 * nuevas)  # quien busca salir odia invertir; el Rey cobra renta
        if len(q.inversion) + nuevas > P.limite_inv:
            c_neg += 1.0 * len(q.inversion) + P.r["crisis_multa"]
    pierde = perdida_aceptar(q, d)
    _, baraja, _ = d["aceptar"]
    k2 = min(baraja, len(q.inversion))
    m = q.montones()
    rentas = sum(1 for f in FAMILIAS_RENTA if m[f] >= P.umbral)
    c_acep = pierde * vm + (-2.0 * k2 if sal else (1.5 * rentas * (1 if k2 else 0) + 0.2 * k2))
    return c_neg, c_acep


def ev_darse_cuenta(P, j, bot, carta):
    """Modo B «¡Amigo, Date Cuenta!» v1.2 (el Modo A se evalúa aparte en el bot)."""
    if bot.en_salida() and sum(c.id == "darse_cuenta" for c in j.cartas_propias()) <= 1:
        return None
    d = _dc_def(P, carta)
    mejor = None
    for q in rivales(P, j):
        gana = d["negarse"][0]
        if gana and _cerca_meta(P, q, gana):
            continue  # no le regalo la corona
        c_neg, c_acep = costos_reaccion(P, q, d)
        if c_acep <= c_neg:
            impacto = dano(bot, q, perdida_aceptar(q, d)) + 0.4 * min(d["aceptar"][1], len(q.inversion)) * (
                1 if bot.amenaza(q) > 5 else 0)
        else:
            impacto = 0.5 * d["negarse"][1] + (0.7 if d["negarse"][3] else 0) - 0.08 * bot.amenaza(q) * d["negarse"][0]
            if sospechoso_salida(P, q):
                impacto += 2.0  # lo ensucio: le meto cartas en la Inversión
        s = impacto + 0.6
        if not mejor or s > mejor[0]:
            mejor = (s, q)
    if not mejor:
        return None
    return mejor[0], {"obj": mejor[1]}


def ej_darse_cuenta(P, j, prm):
    q = prm["obj"]
    carta = P.carta_en_juego
    mods = P.resolver_ataque(j, q)
    if mods is None:
        return
    d = _dc_def(P, carta)
    bq = P.bots[q.idx]
    c_neg, c_acep = costos_reaccion(P, q, d)
    if c_neg < c_acep:
        gana, a_inv, descarta, da = d["negarse"]
        P.stats["dc_negarse"] += 1
        P.log(f"   {q.nombre} se niega ({DC_NOMBRES.get(carta.sub, '')}): gana {gana}, invierte {a_inv}")
        if da and q.mano:
            c = min(q.mano, key=lambda x: bq.valor(x, q.mano))  # elige el objetivo qué carta da
            q.mano.remove(c)
            j.mano.append(c)
        for _ in range(descarta):
            if q.mano:
                P.descartar(q, P.rng.choice(q.mano))
        if gana:
            P.del_banco(q, gana, chequear=False)
        _invertir_de_mano(P, q, a_inv, bq)
        P.chequear(q)
    else:
        P.stats["dc_aceptar"] += 1
        pierde = perdida_aceptar(q, d)
        _, baraja, _ = d["aceptar"]
        n = P.al_banco(q, max(0, pierde - mods["reduccion"]))
        k = min(baraja, len(q.inversion))
        if k:
            P.barajar_de_inversion(q, q.inversion[:k] if bq.en_salida() else elegir_para_romper(P, q, k)[::-1])
        P.log(f"   {q.nombre} acepta la crítica ({DC_NOMBRES.get(carta.sub, '')}): pierde {n}, baraja {k}")


efecto("darse_cuenta")((ev_darse_cuenta, ej_darse_cuenta))


# ---------------------------------------------------------------- REALIDAD (no invertir: cuesta Migajas)
def _valor_pagar(bot, n):
    return -n * bot.vm()


def ev_terapia(P, j, bot, carta):
    k = min(3, len(j.inversion))
    propio = valor_limpiar(bot, k) + _valor_pagar(bot, min(1, j.migajas))

    def rotura(q):
        m = q.montones()
        return (sum(1 for f in FAMILIAS_RENTA if m[f] >= P.umbral) * 2.0 + 0.1 * bot.amenaza(q)
                + (dano(bot, q, 1) if q.migajas else 0))
    q = max((q for q in rivales(P, j) if q.inversion), key=rotura, default=None)
    ajeno = rotura(q) if q else -99
    if propio >= ajeno:
        return propio + 1.2, {"obj": None}
    return ajeno + 1.2, {"obj": q}


def ej_terapia(P, j, prm):
    q = prm["obj"]
    if q is None:
        k = min(3, len(j.inversion))
        P.barajar_de_inversion(j, j.inversion[:k])
        P.al_banco(j, 1)
    else:
        mods = P.resolver_ataque(j, q, pierde=1)
        if mods is not None:
            P.barajar_de_inversion(q, elegir_para_romper(P, q, 3))
            P.robar_migajas(j, q, 1, mods, destino="banco")
    P.robar(j)


efecto("terapia")((ev_terapia, ej_terapia))


def ev_charla_bar(P, j, bot, carta):
    k = min(2, len(j.inversion))
    opcion_b = 1.2 + valor_limpiar(bot, k) + _valor_pagar(bot, min(1, j.migajas))
    sos = [q for q in rivales(P, j) if sospechoso_salida(P, q)]
    if sos and j.inversion:
        q = max(sos, key=lambda q: bot.amenaza(q))
        opcion_a = 2.5 + (2.0 * k if bot.en_salida() else 0.3 * k)
        if opcion_a > opcion_b:
            return opcion_a, {"obj": q}
    return opcion_b, {"obj": None}


def ej_charla_bar(P, j, prm):
    q = prm["obj"]
    k = min(2, len(j.inversion))
    if q is None:
        P.barajar_de_inversion(j, j.inversion[:k])
        P.al_banco(j, 1)  # pagás la ronda
        P.robar(j)
        return
    if P.resolver_ataque(j, q) is None or P.rechaza_inversion(q):
        return
    mias = j.inversion[:k]
    suyas = q.inversion[:k]
    for c in mias:
        j.inversion.remove(c)
    for c in suyas:
        q.inversion.remove(c)
    j.inversion += suyas
    P.meter_inversion(q, mias)


efecto("charla_bar")((ev_charla_bar, ej_charla_bar))


def ev_contacto_cero(P, j, bot, carta):
    k = min(2, len(j.inversion))
    soy_lider = j.migajas >= P.lider()
    return valor_limpiar(bot, k) + _valor_pagar(bot, min(1, j.migajas)) + (1.8 if soy_lider else 0.3), {}


def ej_contacto_cero(P, j, prm):
    P.barajar_de_inversion(j, j.inversion[:2])
    P.al_banco(j, 1)
    j.contacto_cero = True


efecto("contacto_cero")((ev_contacto_cero, ej_contacto_cero))


def ev_amor_propio(P, j, bot, carta):
    k = min(3, len(j.inversion))
    return 1.6 + valor_limpiar(bot, k) + _valor_pagar(bot, min(2, j.migajas)), {}


def ej_amor_propio(P, j, prm):
    P.barajar_de_inversion(j, j.inversion[:3])
    P.al_banco(j, 2)
    P.robar(j, 2)


efecto("amor_propio")((ev_amor_propio, ej_amor_propio))
