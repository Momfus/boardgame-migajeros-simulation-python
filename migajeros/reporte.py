"""Genera salida/resultados.csv y salida/reporte.html (gráficas SVG sin dependencias)."""
import csv
import html
from collections import defaultdict
from datetime import datetime

COLORES_J = {3: "#E06A55", 4: "#E8A020", 5: "#7A1C24", 6: "#2E6F5E"}
NOMBRES_CONQ = {
    "reina_visto": "La Reina del Visto", "love_bomber": "El Love Bomber", "casi_algo": "El Casi Algo",
    "adicto_likes": "Adicto/a a los Likes", "ex_vuelve": "El Ex que Vuelve", "vueltero": "El/La Vueltero/a",
    "inalcanzable": "El/La Inalcanzable", "nada_serio": "No Busco Nada Serio",
}


def guardar_csv(filas, ruta):
    if not filas:
        return
    campos = ["variante", "jugadores", "partida"] + [k for k in filas[0] if k not in ("variante", "jugadores", "partida")]
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(filas)


# v1.6: duración estimada en mesa = turnos × segundos por turno (cronometrado a ojo en mesas de prueba: 35–40 s con trato)
SEGUNDOS_POR_TURNO = 38


def resumir(filas):
    g = defaultdict(list)
    for f in filas:
        g[(f["variante"], f["jugadores"])].append(f)
    res = {}
    for k, fs in g.items():
        n = len(fs)
        prom = lambda c: sum(f[c] for f in fs) / n
        res[k] = {
            "partidas": n,
            "rey": 100 * sum(f["tipo"] == "rey" for f in fs) / n,
            "dc": 100 * sum(f["tipo"] == "darse_cuenta" for f in fs) / n,
            "trabada": 100 * sum(f["tipo"] == "trabada" for f in fs) / n,
            "rondas": prom("rondas"), "turnos": prom("turnos"), "caprichos": prom("caprichos"),
            "crisis": prom("crisis"), "rf_accion": prom("rf_accion"), "dc_intervencion": prom("dc_intervencion"),
            "reacciones": prom("reacciones"), "tratos": prom("tratos"),
            # v1.7: contadores de uso de acciones
            "compras_mercado": sum(float(f.get("compras_mercado", 0) or 0) for f in fs) / n,
            "releer": sum(float(f.get("releer", 0) or 0) for f in fs) / n,
            "renovar": sum(float(f.get("renovar", 0) or 0) for f in fs) / n,
            "trueques_descarte": sum(float(f.get("trueques_descarte", 0) or 0) for f in fs) / n,
            "borrador_guardadas": sum(float(f.get("borrador_guardadas", 0) or 0) for f in fs) / n,
            "amigo_libre": sum(float(f.get("amigo_libre", 0) or 0) for f in fs) / n,
            "bono_trato": sum(f.get("bono_trato", 0) for f in fs) / n,
            "pago_lider": sum(f.get("pago_lider", 0) for f in fs) / n,
            "dc_negarse": sum(f.get("dc_negarse", 0) for f in fs) / n,
            "dc_aceptar": sum(f.get("dc_aceptar", 0) for f in fs) / n,
            "promesas": sum(float(f.get("promesas", 0) or 0) for f in fs) / n,
            "promesas_cumplidas": sum(float(f.get("promesas_cumplidas", 0) or 0) for f in fs) / n,
            "promesas_rotas": sum(float(f.get("promesas_rotas", 0) or 0) for f in fs) / n,
            "minutos": prom("turnos") * SEGUNDOS_POR_TURNO / 60,
        }
    return res


# ------------------------------------------------------------------ SVG
def barras(categorias, series, titulo, unidad="%", ref=None, ymax=None, alto=300):
    """series: [(nombre, color, [valores por categoría])]"""
    ancho = max(640, 70 + len(categorias) * (26 * len(series) + 28))
    izq, arr, abajo = 50, 20, 58
    h = alto - arr - abajo
    tope = ymax or max([v for _, _, vs in series for v in vs] + [ref or 0, 1]) * 1.15
    grupo = (ancho - izq - 10) / max(1, len(categorias))
    bw = min(24, (grupo - 14) / max(1, len(series)))
    y = lambda v: arr + h - h * v / tope
    s = [f'<svg viewBox="0 0 {ancho} {alto}" class="graf" role="img" aria-label="{html.escape(titulo)}">']
    for i in range(5):
        v = tope * i / 4
        s.append(f'<line x1="{izq}" x2="{ancho - 10}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grilla"/>')
        s.append(f'<text x="{izq - 6}" y="{y(v) + 4:.1f}" text-anchor="end" class="eje">{v:.0f}{unidad}</text>')
    for ci, cat in enumerate(categorias):
        x0 = izq + ci * grupo + (grupo - bw * len(series)) / 2
        for si, (nombre, color, vs) in enumerate(series):
            v = vs[ci]
            x = x0 + si * bw
            s.append(f'<rect x="{x:.1f}" y="{y(v):.1f}" width="{bw - 2:.1f}" height="{max(0, arr + h - y(v)):.1f}" '
                     f'fill="{color}" rx="2"><title>{html.escape(str(cat))} · {html.escape(nombre)}: {v:.1f}{unidad}</title></rect>')
        s.append(f'<text x="{izq + ci * grupo + grupo / 2:.1f}" y="{arr + h + 16}" text-anchor="middle" class="cat">{html.escape(str(cat))}</text>')
    if ref is not None:
        s.append(f'<line x1="{izq}" x2="{ancho - 10}" y1="{y(ref):.1f}" y2="{y(ref):.1f}" class="ref"/>')
        s.append(f'<text x="{izq + 6}" y="{y(ref) - 5:.1f}" text-anchor="start" class="reftxt">objetivo {ref:.0f}{unidad}</text>')
    lx = izq
    for nombre, color, _ in series:
        s.append(f'<rect x="{lx}" y="{alto - 18}" width="12" height="12" fill="{color}" rx="2"/>'
                 f'<text x="{lx + 16}" y="{alto - 8}" class="ley">{html.escape(nombre)}</text>')
        lx += 22 + 7.5 * len(nombre)
    s.append("</svg>")
    return f'<figure><figcaption>{html.escape(titulo)}</figcaption>{"".join(s)}</figure>'


def generar_html(filas, variantes, jugadores, ruta, objetivo_dc=30):
    R = resumir(filas)
    nombres = list(variantes)
    base = "v1_6_oficial" if "v1_6_oficial" in nombres else nombres[0]
    js = sorted(jugadores)
    ser = lambda clave: [(f"{n} jugadores", COLORES_J[n], [R[(v, n)][clave] for v in nombres]) for n in js]

    partes = []
    # KPIs de la variante base
    fb = [f for f in filas if f["variante"] == base]
    total = len(fb)
    kpi = lambda t, v: f'<div class="kpi"><div class="kv">{v}</div><div class="kt">{t}</div></div>'
    partes.append('<div class="kpis">' + "".join([
        kpi("partidas simuladas en total", f"{len(filas):,}".replace(",", ".")),
        kpi(f"ganan por Darse Cuenta ({base})", f"{100 * sum(f['tipo'] == 'darse_cuenta' for f in fb) / total:.0f}%"),
        kpi(f"rondas promedio ({base})", f"{sum(f['rondas'] for f in fb) / total:.1f}"),
        kpi(f"partidas trabadas ({base})", f"{100 * sum(f['tipo'] == 'trabada' for f in fb) / total:.1f}%"),
    ]) + "</div>")

    partes.append("<h2>1. ¿Cómo se gana según la variante?</h2>"
                  f"<p>La línea punteada marca el objetivo de diseño del GDD (~{objetivo_dc}% de victorias por Darse Cuenta en todas las escalas). "
                  "Si las barras de un mismo grupo tienen alturas muy distintas, esa variante no escala bien entre 3 y 6 jugadores.</p>")
    partes.append(barras(nombres, ser("dc"), "% de victorias por Darse Cuenta", ref=objetivo_dc))
    partes.append(barras(nombres, ser("rey"), "% de victorias por Rey de los Migajeros (meta según la variante)"))

    partes.append("<h2>2. Duración</h2><p>Una ronda es una vuelta completa a la mesa.</p>")
    partes.append(barras(nombres, ser("rondas"), "Rondas promedio por partida", unidad=""))

    # Tabla
    cols = [("partidas", "Partidas", "{:.0f}"), ("rey", "% Rey", "{:.1f}"), ("dc", "% Darse Cuenta", "{:.1f}"),
            ("trabada", "% Trabada", "{:.1f}"), ("rondas", "Rondas", "{:.1f}"), ("turnos", "Turnos", "{:.1f}"),
            ("caprichos", "Caprichos", "{:.1f}"), ("crisis", "Crisis", "{:.2f}"), ("rf_accion", "Red Flags como acción", "{:.1f}"),
            ("dc_intervencion", "«¡Amigo, Date Cuenta!»", "{:.1f}"), ("reacciones", "Reacciones", "{:.1f}"), ("tratos", "Tratos", "{:.1f}"),
            ("bono_trato", "Bono de Trato", "{:.2f}"), ("pago_lider", "Paga el líder", "{:.2f}"), ("dc_negarse", "Se niega", "{:.2f}"), ("dc_aceptar", "Acepta", "{:.2f}"),
            ("compras_mercado", "Mercado", "{:.1f}"), ("releer", "Releer el Chat", "{:.2f}"), ("renovar", "Renovar", "{:.1f}"),
            ("trueques_descarte", "Trueque de Descarte", "{:.2f}"), ("borrador_guardadas", "Borrador (guardadas)", "{:.1f}"), ("amigo_libre", "«¡Amigo!» sin acción", "{:.2f}")]
    t = ["<h2>3. Tabla completa (promedios por partida)</h2><div class='tabla'><table><tr><th>Variante</th><th>J</th>"
         + "".join(f"<th>{c[1]}</th>" for c in cols) + "</tr>"]
    for v in nombres:
        for n in js:
            r = R[(v, n)]
            alerta = ' class="lejos"' if abs(r["dc"] - objetivo_dc) > 10 else ""
            t.append(f"<tr><td>{html.escape(v)}</td><td>{n}</td>" + "".join(
                f"<td{alerta if c[0] == 'dc' else ''}>{c[2].format(r[c[0]])}</td>" for c in cols) + "</tr>")
    t.append("</table></div><p class='nota'>En rojo: % Darse Cuenta a más de 10 puntos del objetivo.</p>")
    partes.append("".join(t))

    # Perfiles
    apar, gan = defaultdict(lambda: defaultdict(int)), defaultdict(lambda: defaultdict(int))
    for f in fb:
        for p in f["perfiles"].split("|"):
            apar[f["jugadores"]][p] += 1
        if f["ganador_perfil"]:
            gan[f["jugadores"]][f["ganador_perfil"]] += 1
    perfiles = sorted({p for n in apar for p in apar[n]})
    ser_p = [(f"{n} jugadores", COLORES_J[n], [100 * gan[n][p] / apar[n][p] if apar[n][p] else 0 for p in perfiles]) for n in js]
    partes.append(f"<h2>4. Perfiles de jugador ({html.escape(base)})</h2><p>% de las veces que un asiento con ese perfil ganó. "
                  "La línea marca lo que ganaría un jugador promedio (1 / cantidad de jugadores, en 4J = 25%).</p>")
    partes.append(barras(perfiles, ser_p, "% de victorias por perfil de bot", ref=100 / 4))

    # Conquistas
    conqs = sorted({f["conquista"] for f in fb})
    por_c = defaultdict(list)
    for f in fb:
        por_c[f["conquista"]].append(f)
    partes.append(f"<h2>5. Conquistas ({html.escape(base)}, todas las escalas)</h2>")
    partes.append(barras([NOMBRES_CONQ.get(c, c) for c in conqs], [
        ("Darse Cuenta", "#2E6F5E", [100 * sum(f["tipo"] == "darse_cuenta" for f in por_c[c]) / len(por_c[c]) for c in conqs]),
        ("Rey", "#E8A020", [100 * sum(f["tipo"] == "rey" for f in por_c[c]) / len(por_c[c]) for c in conqs]),
    ], "% de victorias por tipo según la Conquista", ref=objetivo_dc))
    partes.append(barras([NOMBRES_CONQ.get(c, c) for c in conqs], [
        ("Rondas", "#7A1C24", [sum(f["rondas"] for f in por_c[c]) / len(por_c[c]) for c in conqs])],
        "Rondas promedio según la Conquista", unidad=""))

    # Posición
    asientos = list(range(1, max(js) + 1))
    for vb in [base]:
        fv = [f for f in filas if f["variante"] == vb]
        partes.append(f"<h2>6. Ventaja por orden de turno ({html.escape(vb)})</h2><p>Si el J1 gana mucho más que el resto, "
                      "la compensación de Migajas por asiento no alcanza.</p>")
        ser_s = []
        for n in js:
            fs = [f for f in fv if f["jugadores"] == n]
            ser_s.append((f"{n} jugadores", COLORES_J[n],
                          [100 * sum(f["ganador_posicion"] == a for f in fs) / len(fs) if a <= n and fs else 0 for a in asientos]))
        partes.append(barras([f"J{a}" for a in asientos], ser_s, f"% de victorias según el asiento ({vb})"))

    # Reglas de cada variante
    cambios = ["<h2>7. Qué cambia cada variante</h2><ul>"]
    for v, reglas in variantes.items():
        cambios.append(f"<li><b>{html.escape(v)}</b>: {html.escape(reglas.get('_descripcion', ''))}</li>")
    cambios.append("</ul>")
    partes.append("".join(cambios))

    doc = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Migajeros · Reporte de simulación</title><style>
:root{{--bg:#FAF3E8;--tx:#232323;--su:#fff;--bo:#e6d9c6;--mu:#6b6258}}
@media (prefers-color-scheme:dark){{:root{{--bg:#1d1a18;--tx:#f3ece2;--su:#2a2522;--bo:#3d3531;--mu:#b5aa9c}}}}
body{{margin:0;font:15px/1.5 system-ui,-apple-system,sans-serif;background:var(--bg);color:var(--tx)}}
main{{max-width:1100px;margin:0 auto;padding:24px}}
header{{border-bottom:3px solid #7A1C24;margin-bottom:16px}} h1{{margin:0;color:#7A1C24}} @media (prefers-color-scheme:dark){{h1{{color:#E06A55}}}}
h2{{margin-top:36px;font-size:1.2em}} p{{color:var(--mu);max-width:75ch}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}}
.kpi{{background:var(--su);border:1px solid var(--bo);border-radius:10px;padding:14px}} .kv{{font-size:1.9em;font-weight:700;font-variant-numeric:tabular-nums}} .kt{{color:var(--mu);font-size:.9em}}
figure{{margin:12px 0;background:var(--su);border:1px solid var(--bo);border-radius:10px;padding:12px;overflow-x:auto}}
figcaption{{font-weight:600;margin-bottom:6px}} .graf{{width:100%;min-width:560px;height:auto}}
.grilla{{stroke:var(--bo)}} .eje,.cat,.ley{{fill:var(--mu);font-size:12px}} .cat{{fill:var(--tx)}}
.ref{{stroke:var(--tx);stroke-dasharray:5 4;stroke-width:1.5}} .reftxt{{fill:var(--tx);font-size:12px}}
.tabla{{overflow-x:auto}} table{{border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums;background:var(--su)}}
th,td{{border:1px solid var(--bo);padding:5px 8px;text-align:right}} th{{text-align:center}} td:first-child{{text-align:left}}
.lejos{{color:#B82025;font-weight:700}} .nota{{font-size:.85em}}
</style></head><body><main><header><h1>Migajeros · Reporte de simulación</h1>
<p>Reglamento v1.3 (mazo fijo de 72 + 8 Conquistas) · {datetime.now().strftime('%d/%m/%Y %H:%M')} · Variantes: {html.escape(', '.join(nombres))} · Jugadores: {', '.join(map(str, js))}</p></header>
{''.join(partes)}
<p class="nota">Los bots son una aproximación: sirven para comparar variantes entre sí, no para predecir exactamente una mesa real. Supuestos de reglas en revisiones-migajeros.md.</p>
</main></body></html>"""
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(doc)
