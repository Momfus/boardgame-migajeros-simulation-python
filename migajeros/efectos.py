"""Efectos de las cartas de acción (GDD v1.1, secciones 3 y 9).

Cada carta tiene (evaluar, ejecutar):
  evaluar(P, j, bot, carta) -> (ganancia_estimada, params) o None si no conviene/no se puede.
  ejecutar(P, j, params)    -> True si la carta queda en juego (no va al Archivo).
"""

EFECTOS = {}


def efecto(carta_id):
    def deco(par):
        EFECTOS[carta_id] = par
        return par
    return deco


# ---------------------------------------------------------------- helpers
def rivales(P, j):
    return [q for q in P.jugadores if q is not j and not q.contacto_cero]


def top(P, j, bot, filtro=lambda q: True):
    rs = [q for q in rivales(P, j) if filtro(q)]
    return max(rs, key=lambda q: (bot.amenaza(q), P.rng.random())) if rs else None


def dano(bot, q, n):
    """Valor de hacerle perder n Migajas a q (más valioso cuanto más cerca está de ganar)."""
    return 0.08 * bot.amenaza(q) * n


def sospechoso_salida(P, q):
    dc = P.r["darse_cuenta"]
    return len(q.inversion) <= dc["inversion_max"] and q.migajas <= dc["migajas_max"] and len(q.cartas_propias()) >= 4


def valor_limpiar(bot, k):
    """Valor para el bot de sacar k cartas de su propia Inversión."""
    if k == 0:
        return 0
    if bot.en_salida():
        return 2.0 * k
    j = bot.j
    return 0.4 * k if len(j.inversion) >= bot.p.limite_inv - 1 else -0.3 * k


def elegir_para_romper(P, q, k):
    """Elige hasta k cartas de la Inversión de q priorizando romper montones con renta."""
    m = q.montones()
    orden = sorted(q.inversion, key=lambda c: -m.get(c.familia, 0))
    return orden[:k]


# ---------------------------------------------------------------- HISTERIQUEO
def ev_ghosting(P, j, bot, carta):
    q = top(P, j, bot, lambda q: q.migajas > 0)
    if not q:
        return None
    n = min(2, q.migajas)
    return n * bot.vm() + dano(bot, q, n), {"obj": q}


def ej_ghosting(P, j, prm):
    q = prm["obj"]
    mods = P.resolver_ataque(j, q, pierde=2)
    if mods:
        P.robar_migajas(j, q, 2, mods)


efecto("ghosting")((ev_ghosting, ej_ghosting))


def ev_love_bombing(P, j, bot, carta):
    if P.banco < 2:
        return None
    rs = rivales(P, j)
    receptor = min(rs, key=lambda q: bot.amenaza(q)) if rs else None
    return bot.vm() * 1 + 0.2, {"receptor": receptor}


def ej_love_bombing(P, j, prm):
    P.del_banco(j, 2, chequear=False)
    if prm["receptor"]:
        P.transferir(j, prm["receptor"], 1)
    else:
        P.al_banco(j, 1)
    P.chequear(j)


efecto("love_bombing")((ev_love_bombing, ej_love_bombing))


def ev_tortilla(P, j, bot, carta):
    q = top(P, j, bot, lambda q: len(q.mano) > 0)
    if not q:
        return None
    propias = [c for c in j.mano if c is not carta]
    mejor = max(bot.valor(c, propias) for c in q.mano)
    peor = min((bot.valor(c, propias) for c in propias), default=0)
    return mejor - peor + 0.05 * bot.amenaza(q), {"obj": q}


def ej_tortilla(P, j, prm):
    q = prm["obj"]
    mods = P.resolver_ataque(j, q, toca_mano=True)
    if mods is None:
        return
    bot = P.bots[j.idx]
    c = P.tomar_de_mano(q, mods, quien_elige=bot)
    if j.mano:
        dar = bot.peor_carta()
        j.mano.remove(dar)
        q.mano.append(dar)
    if c:
        j.mano.append(c)


efecto("tortilla")((ev_tortilla, ej_tortilla))


def ev_breadcrumbing(P, j, bot, carta):
    rs = sorted([q for q in rivales(P, j) if q.migajas > 0], key=lambda q: -bot.amenaza(q))[:2]
    if not rs:
        return None
    terceros = [q for q in rivales(P, j) if q not in rs]
    tercero = min(terceros, key=lambda q: bot.amenaza(q)) if terceros else None
    neto = len(rs) - 1
    return neto * bot.vm() + sum(dano(bot, q, 1) for q in rs) + 0.1, {"victimas": rs, "tercero": tercero}


def ej_breadcrumbing(P, j, prm):
    robadas = 0
    for v in prm["victimas"]:
        P.carta_en_juego = P.carta_en_juego
        mods = P.resolver_ataque(j, v, pierde=1)
        if mods:
            robadas += P.robar_migajas(j, v, 1, mods)
    if robadas:
        if prm["tercero"]:
            P.transferir(j, prm["tercero"], 1)
        else:
            P.al_banco(j, 1)


efecto("breadcrumbing")((ev_breadcrumbing, ej_breadcrumbing))


def ev_celos(P, j, bot, carta):
    q = top(P, j, bot)
    if not q:
        return None
    return 1.2 + dano(bot, q, 2) * 0.5, {"obj": q}


def ej_celos(P, j, prm):
    q = prm["obj"]
    mods = P.resolver_ataque(j, q, pierde=2, toca_mano=True)
    if mods is None:
        return
    bq, bot = P.bots[q.idx], P.bots[j.idx]
    costo_pagar = 2 * bq.vm()
    costo_mostrar = max((bq.valor(c, q.mano) for c in q.mano), default=0) - 1
    if q.migajas >= 2 and costo_pagar <= costo_mostrar:
        P.transferir(q, j, 2)
        P.log(f"   {q.nombre} paga 2 Migajas")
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
    if perdedor.migajas == 0:
        return None
    return bot.vm() + dano(bot, perdedor, 2) + 0.2, {"a": rs[0], "b": rs[1]}


def ej_capturas(P, j, prm):
    a, b = prm["a"], prm["b"]
    ma = P.resolver_ataque(j, a, pierde=2 if a.migajas >= b.migajas else 0, toca_mano=True)
    mb = P.resolver_ataque(j, b, pierde=2 if b.migajas > a.migajas else 0, toca_mano=True)
    perdedor, mods = (a, ma) if a.migajas >= b.migajas else (b, mb)
    if mods:
        n = max(0, min(2, perdedor.migajas) - mods["reduccion"])
        if n:
            P.transferir(perdedor, j, 1)
        if n > 1:
            P.al_banco(perdedor, 1)
    if ma and mb:
        de_a = [P.tomar_de_mano(a, ma) for _ in range(2)]
        de_b = [P.tomar_de_mano(b, mb) for _ in range(2)]
        a.mano += [c for c in de_b if c]
        b.mano += [c for c in de_a if c]


efecto("capturas")((ev_capturas, ej_capturas))


def ev_volvi_ex(P, j, bot, carta):
    hist = [c for c in P.archivo if c.familia == "HISTERIQUEO"]
    if not hist:
        return None
    mejor = max(hist, key=lambda c: bot.valor(c, j.mano))
    return bot.valor(mejor, j.mano) - abs(bot.vm()) - 0.5, {"carta": mejor}


def ej_volvi_ex(P, j, prm):
    c = prm["carta"]
    if c in P.archivo:
        P.archivo.remove(c)
        j.mano.append(c)
    otros = [q for q in P.jugadores if q is not j]
    lider = max(otros, key=lambda q: (q.migajas, P.rng.random()))
    if j.migajas >= lider.migajas or lider.contacto_cero:
        P.al_banco(j, 1)
    else:
        P.transferir(j, lider, 1)


efecto("volvi_ex")((ev_volvi_ex, ej_volvi_ex))


# ---------------------------------------------------------------- RED FLAGS
def ev_rf_fantasma(P, j, bot, carta):
    q = top(P, j, bot)
    if not q:
        return None
    n = min(2, q.migajas)
    bonus = 2.0 if sospechoso_salida(P, q) else 0.5
    return n * bot.vm() + dano(bot, q, n) + bonus, {"obj": q}


def ej_rf_fantasma(P, j, prm):
    q = prm["obj"]
    mods = P.resolver_ataque(j, q, pierde=2, toca_mano=True)
    if mods is None:
        return
    P.robar_migajas(j, q, 2, mods)
    c = P.tomar_de_mano(q, mods)
    if c:
        P.meter_inversion(q, [c])


efecto("rf_fantasma")((ev_rf_fantasma, ej_rf_fantasma))


def ev_rf_doble(P, j, bot, carta):
    def peso(q):
        m = q.montones()
        return sum(1 for k in ("ATENCION", "HISTERIQUEO", "EXCUSAS") if m[k] >= P.umbral) * 2 + 0.3 * len(q.inversion)
    q = max(rivales(P, j), key=lambda q: (peso(q) + 0.1 * bot.amenaza(q), P.rng.random()), default=None)
    if not q or (not q.inversion and not q.mano):
        return None
    return peso(q) + (1.0 if q.mano else 0), {"obj": q}


def ej_rf_doble(P, j, prm):
    q = prm["obj"]
    mods = P.resolver_ataque(j, q, toca_mano=True)
    if mods is None:
        return
    P.barajar_de_inversion(q, elegir_para_romper(P, q, 2))
    c = P.tomar_de_mano(q, mods)
    if c:
        j.mano.append(c)


efecto("rf_doble")((ev_rf_doble, ej_rf_doble))


def _lider_para(P, j):
    otros = [q for q in P.jugadores if q is not j]
    tope = max(q.migajas for q in otros)
    if j.migajas > tope:
        return None  # el líder sos vos
    cand = [q for q in otros if q.migajas == tope and not q.contacto_cero]
    return P.rng.choice(cand) if cand else None


def ev_rf_control(P, j, bot, carta):
    q = _lider_para(P, j)
    if not q:
        return None
    extra = (2.0 if bot.en_salida() else 0.6) if j.inversion else 0
    return dano(bot, q, 2) + extra + 0.3, {"obj": q}


def ej_rf_control(P, j, prm):
    q = prm["obj"]
    mods = P.resolver_ataque(j, q, pierde=2)
    if mods:
        P.robar_migajas(j, q, 2, mods, destino="banco")
    if j.inversion:
        c = P.bots[j.idx].peor_de_inversion()
        j.inversion.remove(c)
        if mods and not P.rechaza_inversion(q):
            P.meter_inversion(q, [c])
        else:
            P.barajar_al_mazo([c])


efecto("rf_control")((ev_rf_control, ej_rf_control))


# ---------------------------------------------------------------- REALIDAD
def ev_darse_cuenta(P, j, bot, carta):
    """Modo B «¡Amigo, Date Cuenta!» (el Modo A se evalúa aparte en el bot)."""
    if bot.en_salida() and sum(c.id == "darse_cuenta" for c in j.mano) <= 1:
        return None
    q = top(P, j, bot)
    if not q:
        return None
    return 1.8 + dano(bot, q, 3), {"obj": q}


def ej_darse_cuenta(P, j, prm):
    q = prm["obj"]
    mods = P.resolver_ataque(j, q)
    if mods is None:
        return
    bq = P.bots[q.idx]
    opcion = bq.elegir_reaccion_amigo(j)
    if opcion == 1:  # Se enoja
        P.al_banco(q, 3)
        c = P.tomar_de_mano(q, mods)
        if c:
            j.mano.append(c)
    elif opcion == 2:  # Te ignora
        cartas = sorted(q.mano, key=lambda c: bq.valor(c, q.mano))[:2]
        for c in cartas:
            q.mano.remove(c)
        P.meter_inversion(q, cartas)
    else:  # Te hace caso
        k = min(P.r["te_hace_caso_cartas"], len(q.inversion))
        P.barajar_de_inversion(q, q.inversion[:k] if bq.en_salida() else elegir_para_romper(P, q, k)[::-1])
        P.transferir(q, j, 2)
    P.log(f"   {q.nombre} elige la reacción {['', 'Se enoja', 'Te ignora', 'Te hace caso'][opcion]}")


efecto("darse_cuenta")((ev_darse_cuenta, ej_darse_cuenta))


def ev_terapia(P, j, bot, carta):
    k = min(3, len(j.inversion))
    propio = valor_limpiar(bot, k)
    def rotura(q):
        m = q.montones()
        return sum(1 for f in ("ATENCION", "HISTERIQUEO", "EXCUSAS") if m[f] >= P.umbral) * 2.0 + 0.1 * bot.amenaza(q)
    q = max(rivales(P, j), key=rotura, default=None)
    ajeno = rotura(q) if q and q.inversion else 0
    if propio >= ajeno:
        return propio + 1.2, {"obj": None}
    return ajeno + 1.2, {"obj": q}


def ej_terapia(P, j, prm):
    q = prm["obj"]
    if q is None:
        k = min(3, len(j.inversion))
        P.barajar_de_inversion(j, j.inversion[:k])
    else:
        if P.resolver_ataque(j, q) is not None:
            P.barajar_de_inversion(q, elegir_para_romper(P, q, 3))
    P.robar(j)


efecto("terapia")((ev_terapia, ej_terapia))


def ev_charla_bar(P, j, bot, carta):
    k = min(2, len(j.inversion))
    opcion_b = 1.2 + valor_limpiar(bot, k)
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
    return valor_limpiar(bot, k) + (1.5 if soy_lider else 0.3), {}


def ej_contacto_cero(P, j, prm):
    P.barajar_de_inversion(j, j.inversion[:2])
    j.contacto_cero = True


efecto("contacto_cero")((ev_contacto_cero, ej_contacto_cero))


def ev_amor_propio(P, j, bot, carta):
    aten = [c for c in j.mano if c.familia == "ATENCION"]
    op1 = (2 * bot.vm() - 0.5 * min(bot.valor(c, j.mano) for c in aten)) if aten and P.banco >= 2 else -99
    k = min(2, len(j.inversion))
    op2 = 1.2 + valor_limpiar(bot, k)
    if op1 >= op2:
        return op1, {"op": 1, "carta": min(aten, key=lambda c: bot.valor(c, j.mano))}
    return op2, {"op": 2}


def ej_amor_propio(P, j, prm):
    if prm["op"] == 1:
        P.descartar(j, prm["carta"])
        P.del_banco(j, 2)
    else:
        P.barajar_de_inversion(j, j.inversion[:2])
        P.robar(j)


efecto("amor_propio")((ev_amor_propio, ej_amor_propio))


def ev_amigos_razon(P, j, bot, carta):
    return (1.6, {}) if P.mazo else None


def ej_amigos_razon(P, j, prm):
    bot = P.bots[j.idx]
    vistas = [P.mazo.pop() for _ in range(min(4, len(P.mazo)))]
    mejor = max(vistas, key=lambda c: bot.valor(c, j.mano))
    vistas.remove(mejor)
    j.mano.append(mejor)
    P.mazo[0:0] = vistas  # al fondo


efecto("amigos_razon")((ev_amigos_razon, ej_amigos_razon))


# ---------------------------------------------------------------- EXCUSAS jugables en tu turno
def ev_necesito_tiempo(P, j, bot, carta):
    if j.necesito_tiempo:
        return None
    soy_amenaza = all(bot.amenaza(j) >= bot.amenaza(q) for q in P.jugadores)
    return (1.4 if soy_amenaza else 0.2), {}


def ej_necesito_tiempo(P, j, prm):
    j.necesito_tiempo = P.carta_en_juego
    return True  # queda frente al jugador


efecto("necesito_tiempo")((ev_necesito_tiempo, ej_necesito_tiempo))

ATAQUES = {"ghosting", "tortilla", "breadcrumbing", "celos", "capturas", "rf_fantasma", "rf_doble",
           "rf_control", "darse_cuenta"}
