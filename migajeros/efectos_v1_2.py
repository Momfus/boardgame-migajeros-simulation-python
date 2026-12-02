"""Efectos en Python de las cartas del reglamento vigente que no se declaran como datos.

Las cartas con "codigo" en data/cartas_v1_3.json usan estos efectos (Escena de Celos, Capturas al Grupo y
Charla de Bar). Las de efecto declarado en el JSON viven en efectos_declarativos.py, y las que no cambiaron
desde el GDD original (Dar Vuelta la Tortilla, Escena de Control, Mis amigos tenían razón, Necesito tiempo)
en efectos.py. Principios: captar atención da Migajas del Banco; lo que un rival pierde va al Banco;
nadie cobra Migajas de otro jugador.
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


def _cerca_meta(P, q, extra):
    return q.migajas + extra >= P.r["meta_migajas"]


# ---------------------------------------------------------------- HISTERIQUEO (captar atención)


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


# ---------------------------------------------------------------- DARSE CUENTA (4 variantes)
# Cada variante: negarse = (Migajas que gana del Banco, cartas de su mano a su Inversión, cartas que descarta,
#                           cartas que le da a quien juega la carta)
#                aceptar = (Migajas que pierde al Banco, cartas de su Inversión que baraja al mazo,
#                           pierde 1 Migaja extra por carta de Inversión (bool))


# ---------------------------------------------------------------- REALIDAD (no invertir: cuesta Migajas)
def _valor_pagar(bot, n):
    return -n * bot.vm()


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


