"""Resumen en JSON de una corrida (lo consume el dashboard Angular)."""
import json
from collections import defaultdict
from datetime import datetime

from .reporte import resumir


def construir(filas, variantes, params):
    R = resumir(filas)
    escalas = [dict(variante=v, jugadores=n, **vals) for (v, n), vals in sorted(R.items(), key=lambda x: (list(variantes).index(x[0][0]), x[0][1]))]
    perfiles, conquistas, asientos = [], [], []
    por_vn = defaultdict(list)
    for f in filas:
        por_vn[(f["variante"], f["jugadores"])].append(f)
    for (v, n), fs in por_vn.items():
        apar, gan = defaultdict(int), defaultdict(int)
        for f in fs:
            for p in f["perfiles"].split("|"):
                apar[p] += 1
            if f["ganador_perfil"]:
                gan[f["ganador_perfil"]] += 1
        for p in apar:
            perfiles.append(dict(variante=v, jugadores=n, perfil=p, asientos=apar[p], victorias=gan[p],
                                 pct=100 * gan[p] / apar[p]))
        for a in range(1, n + 1):
            asientos.append(dict(variante=v, jugadores=n, asiento=a,
                                 pct=100 * sum(f["ganador_posicion"] == a for f in fs) / len(fs)))
        por_c = defaultdict(list)
        for f in fs:
            por_c[f["conquista"]].append(f)
        for c, cs in por_c.items():
            conquistas.append(dict(variante=v, jugadores=n, conquista=c, partidas=len(cs),
                                   dc=100 * sum(f["tipo"] == "darse_cuenta" for f in cs) / len(cs),
                                   rey=100 * sum(f["tipo"] == "rey" for f in cs) / len(cs),
                                   rondas=sum(f["rondas"] for f in cs) / len(cs)))
    return {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "parametros": params,
        "total_partidas": len(filas),
        "variantes": {v: r.get("_descripcion", "") for v, r in variantes.items()},
        "escalas": escalas,
        "perfiles": perfiles,
        "conquistas": conquistas,
        "asientos": asientos,
    }


def guardar(resumen, ruta):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=1)
