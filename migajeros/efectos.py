"""Helpers de efectos y efectos en Python de las cartas que no cambiaron desde el GDD original
(Dar Vuelta la Tortilla, Escena de Control, Mis amigos tenían razón y Necesito tiempo).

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


# ---------------------------------------------------------------- RED FLAGS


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
