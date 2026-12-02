"""Simulador de Migajeros (reglamento v1.4: mazo fijo de 72 cartas + 8 Conquistas en toda escala).

Uso rápido:
  python3 simular.py                       # todas las variantes, 3 a 6 jugadores, genera el reporte
  python3 simular.py --partidas 100        # menos partidas (más rápido)
  python3 simular.py --variantes v1_6_oficial --jugadores 4,6
  python3 simular.py --narrar --jugadores 4             # cuenta una partida jugada paso a paso
  python3 simular.py --narrar --conquista casi_algo --semilla 7
  python3 simular.py --validar             # chequea el mazo e invariantes (cartas y Migajas) de cada variante
  python3 simular.py --abrir               # abre el reporte en el navegador al terminar
"""
import argparse
import sys
import time
import webbrowser

from migajeros.config import RAIZ, cargar_cartas, cargar_config, cargar_conquistas
from migajeros.mazo import CARTAS_MAZO, DARSE_CUENTA_MAZO, RED_FLAGS_MAZO, armar_mazo


def validar(partidas_chequeo=10):
    """Chequea que el mazo sea el fijo (72 cartas, 9 Red Flags, 4 Darse Cuenta distintas) y corre partidas de cada
    variante verificando invariantes en cada turno: total de cartas constante y Migajas conservadas."""
    from migajeros.simulador import una_partida
    sim, variantes = cargar_config()
    print(f"Conquistas: {len(cargar_conquistas())} | Variantes: {len(variantes)}\n")
    mazo = armar_mazo(cargar_cartas())
    rf = sum(c.es_red_flag for c in mazo)
    dc = sum(c.id == "darse_cuenta" for c in mazo)
    subs = len({c.sub for c in mazo if c.id == "darse_cuenta"})
    ok_total = (len(mazo), rf, dc, subs) == (CARTAS_MAZO, RED_FLAGS_MAZO, DARSE_CUENTA_MAZO, 4) and len(cargar_conquistas()) == 8
    print(f"1) Mazo fijo (igual en 3, 4, 5 y 6 jugadores): {len(mazo)} cartas · {rf} Red Flags · {dc} Darse Cuenta "
          f"({subs} versiones) · {'OK' if ok_total else 'NO (se esperaban 72 · 9 · 4)'}")
    print(f"\n2) Invariantes por variante ({partidas_chequeo} partidas por escala, chequeo en cada turno)")
    for nombre, reglas in variantes.items():
        filas = []
        for n in (3, 4, 5, 6):
            ok, err = True, ""
            try:
                for k in range(partidas_chequeo):
                    una_partida(dict(reglas, _verificar=True), sim, n, f"validar-{nombre}-{n}-{k}")
            except Exception as e:  # invariantes rotos o efecto mal declarado en el JSON
                ok, err = False, f" ({e})"
            ok_total &= ok
            filas.append(f"{n}J:{'ok' if ok else 'NO' + err}")
        print(f"  {nombre:<22} " + " · ".join(filas))
    print("\nTodo OK" if ok_total else "\nHAY ERRORES")
    return ok_total


def lista(txt, tipo=str):
    return [tipo(x.strip()) for x in txt.split(",") if x.strip()] if txt else None


def main():
    ap = argparse.ArgumentParser(description="Simulador de Migajeros (reglamento v1.7)")
    ap.add_argument("--partidas", type=int, help="partidas por variante y por cantidad de jugadores")
    ap.add_argument("--variantes", help="nombres separados por coma (ver config/variantes.json)")
    ap.add_argument("--jugadores", help="ej: 3,4,5,6")
    ap.add_argument("--semilla", type=int, help="misma semilla = mismos resultados")
    ap.add_argument("--procesos", type=int, help="núcleos a usar (0 = todos)")
    ap.add_argument("--narrar", action="store_true", help="narra una sola partida")
    ap.add_argument("--conquista", help="fija la Conquista (ej: reina_visto, casi_algo)")
    ap.add_argument("--validar", action="store_true")
    ap.add_argument("--abrir", action="store_true", help="abre el reporte HTML al terminar")
    a = ap.parse_args()

    if a.validar:
        sys.exit(0 if validar() else 1)

    if a.narrar:
        from migajeros.simulador import una_partida
        sim, variantes = cargar_config()
        nombre = (lista(a.variantes) or ["v1_6_oficial"])[0]
        n = (lista(a.jugadores, int) or [4])[0]
        semilla = a.semilla if a.semilla is not None else int(time.time())
        res, lineas = una_partida(variantes[nombre], sim, n, semilla, narrar=True, conquista_id=a.conquista)
        print("\n".join(lineas))
        print(f"\nResultado: {res['tipo']} · ganador J{res['ganador_posicion']} ({res['ganador_perfil']}) · "
              f"{res['rondas']} rondas · semilla {semilla}")
        return

    from migajeros.reporte import generar_html, guardar_csv, resumir
    from migajeros.simulador import correr

    inicio = time.time()

    def progreso(i, total):
        print(f"\r  simulando... {100 * i // total:3d}%", end="", flush=True)

    filas, sim, variantes = correr(lista(a.variantes), lista(a.jugadores, int), a.partidas, a.semilla,
                                   a.procesos, progreso)
    print(f"\r  {len(filas)} partidas en {time.time() - inicio:.0f} s          \n")
    salida = RAIZ / "salida"
    salida.mkdir(exist_ok=True)
    guardar_csv(filas, salida / "resultados.csv")
    jugadores = sorted({f["jugadores"] for f in filas})
    generar_html(filas, variantes, jugadores, salida / "reporte.html")
    from migajeros.resumen import construir, guardar
    guardar(construir(filas, variantes, {"jugadores": jugadores, "partidas": a.partidas or sim["partidas_por_escala"],
                                         "semilla": sim["semilla"] if a.semilla is None else a.semilla}),
            salida / "resumen.json")

    R = resumir(filas)
    print(f"{'Variante':<18}{'J':>3}{'% Rey':>8}{'% DC':>7}{'% Trab':>8}{'Rondas':>8}{'Crisis':>8}")
    for v in variantes:
        for n in jugadores:
            r = R[(v, n)]
            print(f"{v:<18}{n:>3}{r['rey']:>8.1f}{r['dc']:>7.1f}{r['trabada']:>8.1f}{r['rondas']:>8.1f}{r['crisis']:>8.2f}")
    print(f"\nReporte: {salida / 'reporte.html'}\nDatos:   {salida / 'resultados.csv'}")
    if a.abrir:
        webbrowser.open((salida / "reporte.html").as_uri())


if __name__ == "__main__":
    main()
