# Simulador Migajeros (GDD v1.1 y reglamento v1.2 / v1.3)

Simula miles de partidas con bots para comparar variantes de reglas de 3 a 6 jugadores antes de imprimir.
Simula tres reglamentos: el GDD v1.1 (`v1_1_oficial` y sus variantes), el reglamento v1.2 (`v1_2_oficial`, `v1_2_*`)
y la revisión **v1.3, que es la oficial** (`../Migajeros_GDD_v1-2.md`, variante `v1_3_oficial` y alternativas `v1_3_*`).
Solo necesita Python 3.9+ (viene con la Mac). No hay que instalar nada.

## Paso a paso para levantarlo

1. Requisito: Python 3.9+ (`python3 --version`). No hay paquetes para instalar.
2. `cd ~/boardgame-migajeros-simulation-python`
3. `python3 simular.py --validar` → tiene que decir "Todo OK" (72 cartas en todas las escalas, Migajas conservadas).
4. `python3 simular.py --partidas 50 --variantes v1_3_oficial --abrir` → simulación rápida y reporte.
5. Para usar el tablero: `python3 servidor.py` y dejalo abierto (http://localhost:8765).

## Cómo ejecutarlo

Abrí la Terminal y entrá a la carpeta:

```bash
cd ~/Downloads/Migajeros/Proyecto-claude/simulador-python
```

| Qué querés | Comando |
|---|---|
| Correr todo y abrir el reporte con gráficas | `python3 simular.py --abrir` |
| Prueba rápida (menos partidas) | `python3 simular.py --partidas 50 --abrir` |
| Solo algunas variantes / jugadores | `python3 simular.py --variantes v1_1_oficial,meta_25 --jugadores 4,6` |
| Ver una partida narrada paso a paso | `python3 simular.py --narrar --jugadores 4` |
| Narrar con una Conquista fija y repetible | `python3 simular.py --narrar --conquista casi_algo --semilla 7` |
| Chequear mazos e invariantes (cartas y Migajas) de todas las variantes | `python3 simular.py --validar` |
| Comparar v1.1, v1.2 y v1.3 | `python3 simular.py --variantes v1_1_oficial,v1_2_oficial,v1_3_oficial --abrir` |
| Narrar una partida v1.3 | `python3 simular.py --narrar --variantes v1_3_oficial --jugadores 5` |

Resultados en `salida/`:
- `reporte.html`: gráficas y tabla (se abre con doble clic).
- `resultados.csv`: una fila por partida, para Excel o Google Sheets.

## Cómo probar una regla nueva

1. Abrí `config/variantes.json`.
2. En `"variantes"` agregá una entrada con **solo lo que cambia** respecto de `"base"`. Ejemplo:
   ```json
   "rf_7_en_6j": {
     "_descripcion": "7 Red Flags en 6 jugadores",
     "escalado": {"red_flags": {"6": 7}}
   }
   ```
3. Corré `python3 simular.py --variantes v1_1_oficial,rf_7_en_6j --abrir` y compará.

Parámetros principales de `"base"`: `meta_migajas`, `migajas_iniciales`, `mano_max`, `borrador_max`,
`acciones_por_turno`, `costo_mercado`, `costo_releer_chat`, `inversion_limite`, `renta_umbral`,
`renta_por_monton`, `crisis_multa`, `crisis_solo_por_capricho`, `te_hace_caso_cartas`,
`darse_cuenta` (red flags necesarias, migajas máximas, si el líder puede salir), `escalado`
(copias de Red Flag y Darse Cuenta por cantidad de jugadores), `conquista` (`"aleatoria"` o un id) y `max_rondas`.

Parámetros nuevos (v1.2):
- `version_cartas`: `"v1_1"` (GDD original) o `"v1_2"` (usa `data/cartas_v1_2.json` y `migajeros/efectos_v1_2.py`).
- Cualquier número puede escribirse **por escala**: `"meta_migajas": {"3": 30, "4": 30, "5": 29, "6": 24}`.
- `migajas_por_asiento`: Migajas extra por posición (1.º +0, 2.º +1×, 3.º +2×...). Número, por escala o lista por asiento.
- `bono_trato_socio` / `bono_trato_activo`: Migajas del Banco al cerrar el trato del turno. `bono_trato_cartas_socio`: el socio roba cartas.
- `banco_vacio_corona`: (v1.2) si el Banco se agota, gana el que tiene más Migajas (empate: el que juega más tarde).
- `banco_sin_fondos`: (v1.3) `"lider_paga"` = si el Banco no alcanza para un pago, el faltante lo paga quien tenga más Migajas. Así la partida solo termina por Rey o Darse Cuenta.
- `impuesto_lider`: el líder único devuelve esta cantidad al Banco al empezar su turno (variante `v1_3_corte_lider`).
- `recaida_descuento`: El Ex que Vuelve, un Capricho pagado con una carta de tu Inversión paga esto menos (v1.3: 2).
- `darse_cuenta.migajas_max: 99` = sin tope de Migajas para salir.

`--validar` corre partidas de cada variante y verifica en cada turno que el total de cartas no cambie
(72 en toda escala para v1.2) y que Banco + jugadores = `banco_total`.

En `"simulacion"` se ajusta la cantidad de partidas, la semilla y la mezcla de bots (`poblacion`):
`codicioso` (va por 30 Migajas), `salidor` (va por Darse Cuenta), `agresivo` (ataca al líder),
`adaptativo` (cambia de plan según su mano) y `azar` (línea base).

## Estructura

- `data/cartas.json`, `data/conquistas.json`: las 72 cartas y las 8 Conquistas.
- `migajeros/motor.py`: turno, Caprichos, Inversión, Crisis, reacciones.
- `migajeros/efectos.py`: efecto de cada carta de acción (v1.1).
- `migajeros/efectos_v1_2.py`: efectos que cambian en v1.2 (incluye las 4 versiones de «¡Amigo, Date Cuenta!»).
- `data/cartas_v1_2.json`: cartas v1.2 con texto de regla y frase satírica.
- `data/cartas_v1_3.json` + `migajeros/efectos_declarativos.py`: cartas v1.3 con ícono y efectos declarados en datos.
- `migajeros/bots.py`: cómo deciden, negocian y reaccionan los bots.
- `migajeros/reporte.py`: CSV y reporte HTML.
- `revisiones-migajeros.md`: dudas de reglas, defaults usados y hallazgos.

## Cómo agregar una carta (v1.3)

Las cartas v1.3 están en `data/cartas_v1_3.json`. **La mayoría de las cartas nuevas se agregan solo con datos**:

1. Agregá un objeto a `"cartas"`:
   ```json
   {"id": "visto_a_las_3am", "nombre": "Visto a las 3 AM", "familia": "HISTERIQUEO", "etiquetas": ["DISTANCIA"],
    "escala": [3, 3], "icono": "🌙",
    "regla": "Ganá 1 🍞. Un rival mete 1 carta de su mano al azar en su Inversión.",
    "frase": "Lo vio. A las 3:07. Y no contestó.",
    "efecto": [{"op": "ganar", "n": 1},
               {"op": "atacar", "a": "rival", "efecto": [{"op": "invertir_azar", "n": 1}]}]}
   ```
   - `escala` tiene una entrada por copia (`[3, 3]` = 2 copias). En v1.2+ todas entran en 3–6J.
   - `familia`: `ATENCION`, `HISTERIQUEO`, `EXCUSAS` o `REALIDAD`. Las etiquetas sirven para los Caprichos (`SENAL` = Red Flag).
   - Las cartas de Atención (material de Caprichos) no llevan `efecto`.
2. **Operaciones disponibles** (detalle en `migajeros/efectos_declarativos.py`):
   - Sobre el sujeto: `ganar`, `pagar`, `perder`, `robar`, `invertir` (con `"boca_abajo": true` = en negación), `invertir_azar`, `invertir_mazo`, `limpiar` (99 = toda), `descartar`, `dar_carta`, `quitar_carta`, `proteger` y `recuperar` (con `familia`).
   - De estructura: `atacar` (`"a": "rival" | "lider" | "rivales"`, con `"n"`), `elegir` (`"opciones": [[...], [...]]`, elige quien juega) y `dilema` (`"negarse"` / `"aceptar"`, elige el objetivo).
   - Dentro de `atacar`, el sujeto es el objetivo. Las Excusas lo cancelan solas, y el bot ya sabe valuar todas las operaciones: no hay que tocar `bots.py`.
3. Si la carta es una variante de otra con el mismo título (como las 4 Darse Cuenta), usá el mismo `id` y un `sub` distinto, con su propio `subtitulo`.
4. Si querés que la carta se reserve para la victoria (como Darse Cuenta), agregá `"reservar_para_salida": true`.
5. **Mantené el mazo en 72.** Si sumás una carta, sacá otra de su familia, o creá una expansión aparte. Después corré `python3 simular.py --validar` (chequea cartas, Migajas y que el efecto se pueda ejecutar) y `python3 simular.py --variantes v1_3_oficial` para ver el impacto.

**Casos que piden código:** si la carta hace algo que ninguna operación cubre (por ejemplo, mirar la mano ajena y elegir), tenés dos opciones:
- Agregar una operación nueva a `valor_op` y `ejecutar_op` en `efectos_declarativos.py`. Desde ahí la puede usar cualquier carta futura.
- Escribir un efecto a mano en `efectos_v1_2.py` con `efecto("id")((evaluar, ejecutar))` y marcar la carta con `"codigo": "v1_2"`. Hoy son así Dar Vuelta la Tortilla, Escena de Celos, Capturas al Grupo, Escena de Control, Charla de Bar, Mis amigos tenían razón, Necesito tiempo y las reacciones de Excusas.

**Conquistas nuevas:** se agregan en `data/conquistas.json`. Para que una Manía nueva tenga efecto hay que programarla en `motor.py` (buscá `self.mania`). La dificultad medida se recalcula simulando con la Conquista fija (`--conquista id`) y comparando las Migajas de Caprichos por turno con las bandas del comentario del archivo.

# Proyecto Migajeros (Estructura general)

| Carpeta / archivo | Qué es |
|---|---|
| `imprimibles/` | **Planchas A4 en PDF**: 72 cartas, 8 Conquistas, 6 tarjetas de referencia y fichas de Migajas (`python3 generar_planchas.py`) |
| `simulador-python/` | **Motor de simulación y datos** (Python 3.9+, sin dependencias) |
| `dashboard-angular/` | **Tablero de control y visualización** (Angular 22, Tailwind 4, Chart.js 4) |

## Requisitos (una sola vez)

| Herramienta | Versión | Cómo verificar | Dónde conseguirla |
|---|---|---|---|
| Python | 3.9 o más nuevo | `python3 --version` | Viene con macOS · https://www.python.org/downloads/ |
| Node.js | 22.22+, 24.15+ o 26+ (lo pide Angular 22) | `node -v` | https://nodejs.org (versión LTS) |
| Git | cualquiera | `git --version` | macOS lo instala con `xcode-select --install` |

## Paso a paso: motor de Python (simulador)

1. Abrí la Terminal y entrá a la carpeta del simulador:
   ```bash
   cd ~/simulador-python
   ```
2. Chequeá que el mazo y las reglas estén bien (tiene que decir "Todo OK"):
   ```bash
   python3 simular.py --validar
   ```
3. Corré una simulación rápida y abrí el reporte:
   ```bash
   python3 simular.py --partidas 50 --variantes v1_3_oficial --abrir
   ```
4. (Opcional) Mirá una partida narrada jugada a jugada:
   ```bash
   python3 simular.py --narrar --jugadores 4 --variantes v1_3_oficial
   ```
5. Para usarlo desde el tablero, dejá corriendo el servidor (no se cierra hasta Ctrl+C):
   ```bash
   python3 servidor.py
   ```
   Tiene que mostrar `Servidor de Migajeros en http://localhost:8765`.

No hay que instalar paquetes de Python.

## Paso a paso: tablero de Angular

1. En otra Terminal, entrá a la carpeta del tablero:
   ```bash
   cd ~/dashboard-angular
   ```
2. Instalá las dependencias (solo la primera vez, o después de clonar el repo):
   ```bash
   npm install
   ```
3. Levantá todo con un solo comando (arranca también el servidor de Python y abre el navegador):
   ```bash
   npm start
   ```
   Si ya tenés `python3 servidor.py` corriendo en otra terminal, usá `npm run web` en su lugar.
4. Entrá a http://localhost:4200. En la barra lateral, abajo, tiene que decir **Motor Python conectado** en verde.
5. Para cortar, apretá Ctrl+C en la terminal.

Problemas comunes:
- **"Motor Python desconectado"**: el servidor no está corriendo. Hacé el paso 5 de Python.
- **`Address already in use`**: ya hay un servidor abierto en ese puerto. Cerralo, o usá el que ya está.
- **Error de versión de Node al hacer `npm install`**: actualizá Node a una versión LTS.

## Compartir una configuración

En el tablero, **💾 Configuraciones → Exportar a archivo .json** genera un archivo con todas las reglas, variantes, bots, cartas
y Conquistas. En otra compu, con el programa corriendo: **Configuraciones → Importar archivo** (podés aplicarlo ya o guardarlo como set).
Los sets con nombre se guardan en `simulador-python/sets/` y viajan con el repo de GitHub.


## Cómo se conectan

```
Angular (localhost:4200) ──/api──▶ servidor.py (localhost:8765) ──▶ motor de simulación
        ▲                                   │
        └──────── resumen.json ◀────────────┘   config/variantes.json ◀── lo que editás en el tablero
```

Todo lo que cambiás en el tablero se guarda en `simulador-python/config/variantes.json`
