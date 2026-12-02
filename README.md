# Simulador Migajeros (reglamento v1.7)

Simula miles de partidas con bots para comparar variantes de reglas de 3 a 6 jugadores antes de imprimir.
Usa **solo las reglas vigentes**: el reglamento v1.7 (`../reglas/Migajeros_GDD.md`, revisión 1.7, variante `v1_7_oficial`).
El modo introductorio «Amor Fugaz» es la variante `v1_7_amor_fugaz` (con El Casi Algo fija: `v1_7_af_casi_algo`).
El mazo es **fijo: 72 cartas comunes + 8 Conquistas en toda escala**. El balance entre 3 y 6 jugadores se hace solo con
parámetros (meta de cada Conquista, Red Flags para salir, tope de Migajas, Migajas por asiento, etc.), nunca agregando o sacando cartas.
Solo necesita Python 3.9+ (viene con la Mac). No hay que instalar nada.

## Paso a paso para levantarlo

1. Requisito: Python 3.9+ (`python3 --version`). No hay paquetes para instalar.
2. `cd ~/Documents/Proyectos/Migajeros/Proyecto-claude/simulador-python`
3. `python3 simular.py --validar` → tiene que decir "Todo OK" (72 cartas, 9 Red Flags y 4 Darse Cuenta en todas las escalas, Migajas conservadas).
4. `python3 simular.py --partidas 50 --variantes v1_7_oficial --abrir` → simulación rápida y reporte.
5. Para usar el tablero: `python3 servidor.py` y dejalo abierto (http://localhost:8765).

## Cómo ejecutarlo

Abrí la Terminal y entrá a la carpeta:

```bash
cd ~/Documents/Proyectos/Migajeros/Proyecto-claude/simulador-python
```

| Qué querés | Comando |
|---|---|
| Correr todo y abrir el reporte con gráficas | `python3 simular.py --abrir` |
| Prueba rápida (menos partidas) | `python3 simular.py --partidas 50 --abrir` |
| Solo algunas variantes / jugadores | `python3 simular.py --variantes v1_7_oficial,v1_7_amor_fugaz --jugadores 4,6` |
| Ver una partida narrada paso a paso | `python3 simular.py --narrar --jugadores 4` |
| Narrar con una Conquista fija y repetible | `python3 simular.py --narrar --conquista casi_algo --semilla 7` |
| Chequear el mazo e invariantes (cartas y Migajas) de todas las variantes | `python3 simular.py --validar` |

Resultados en `salida/`:
- `reporte.html`: gráficas y tabla (se abre con doble clic).
- `resultados.csv`: una fila por partida, para Excel o Google Sheets.
- `resumen.json`: promedios por variante y escala (lo lee el tablero). Desde v1.7 suma `amigo_libre`. Desde v1.6 cada escala trae `minutos`
  (duración estimada: turnos × 38 s), `promesas`, `promesas_cumplidas` y `promesas_rotas`.

## Cómo probar un ajuste de parámetros

1. Abrí `config/variantes.json` (o usá el tablero).
2. En `"variantes"` agregá una entrada con **solo lo que cambia** respecto de `"base"`. Ejemplo:
   ```json
   "tope_9": {
     "_descripcion": "Tope de Migajas 9 en 5 jugadores",
     "darse_cuenta": {"migajas_max": {"5": 9}}
   }
   ```
3. Corré `python3 simular.py --variantes v1_7_oficial,tope_9 --abrir` y compará.

Parámetros de `"base"` (los valores de la tabla de la sección 3 del GDD 1.7):
- Victoria: la meta del Rey está **impresa en cada Conquista** (`meta_en_conquista: true` usa `conquista.meta_por_escala`
  de `data/conquistas.json`; con `false` se usa `meta_migajas`). `darse_cuenta`: `red_flags_necesarias` (3 en todas las escalas),
  `migajas_max` (8 / 10 / 8 / 8; 99 = sin tope) e `inversion_max` (0). Siempre: el líder no puede salir.
- Migajas: `migajas_iniciales` (3) y `migajas_por_asiento` (3J: [0,2,5] → 3 · 5 · 8; 4J +2; 5J [0,1,2,3,5]; 6J +1), `banco_total` (120),
  `bono_trato_socio` (+1). Si el Banco no alcanza para un pago, el faltante lo paga el líder.
- Turno: `acciones_por_turno` (2), `capricho_max_por_turno` (1), `mano_max` (5), `mercado_cartas` (3), `costo_mercado` (2),
  `costo_releer_chat` (3), `releer_chat` (`true`). Desde v1.7: `borrador_max` 0 (el Borrador pasa a la variante opcional «Chat privado»),
  `trueque_descarte` `false` (sale del juego) y `amigo_sin_accion` `true` («¡Amigo, Date Cuenta!» no gasta acción, una vez por turno;
  el resumen cuenta cuántas veces se usa: `amigo_libre`).
- Kit: `kit_marcadas` (lista de ids de las cartas con la marca ✦: el kit inicial sale de ahí). Con `null`, cualquier carta de la familia (como en v1.6).
- Inversión y Crisis: `inversion_limite` (5), `renta_umbral` (3; la renta es +1 en total), `crisis_conserva` (1), `crisis_multa` (1)
  y `crisis_multa_al_banco` (`true`). Las cartas de Realidad que entran a la Inversión van boca abajo.
- Tratos: `promesas` (`true`; de 0 a 5 Migajas para después). `negociacion_quien_me_da_bola` (desde v1.7, por escala: solo en 5 y 6 jugadores;
  cada uno hace una sola oferta). `bono_trato_sin_lider` (variante `v1_7_bono_sin_lider`).
- Conquistas: `manias` (`true`), `modificador_meta_conquista` (`false` desde v1.7: la meta ya viene en la carta),
  `recaida_descuento` (2), `conquista` (`"aleatoria"` o un id) y `max_rondas`.
- Variantes 1.7: `v1_7_oficial`, `v1_7_amor_fugaz`, `v1_7_af_casi_algo`, `v1_7_chat_privado` (con Borrador), `v1_7_sin_promesas`,
  `v1_7_bola_todos` («¿Quién me da bola?» en todas las escalas), `v1_7_bono_sin_lider`. Para comparar: `v1_6_anterior` y `v1_6_amor_fugaz_anterior`.
- Ritmo, probados y **descartados** en v1.6 (quedan en `false`): `robo_al_cierre` y `kit_al_azar`.
- «Amor Fugaz» (`v1_7_amor_fugaz`): meta 22 en todas las escalas, `red_flags_necesarias` 2 (3 en 5–6J), `migajas_max` 99, `manias: false`,
  `meta_en_conquista: false`, `releer_chat: false` y trato normal (`negociacion_quien_me_da_bola: false`).
- Cualquier número puede escribirse **por escala**: `"migajas_max": {"3": 8, "4": 10, "5": 8, "6": 8}`.

Ya no existen (son de reglamentos viejos o variantes descartadas, y si aparecen en un archivo se ignoran): `escalado`,
`version_cartas`, `banco_vacio_corona`, `banco_sin_fondos`, `impuesto_lider`, `bono_trato_activo`, `bono_trato_cartas_socio`,
`renta_por_monton`, `crisis_solo_por_capricho`, `capricho_gasta_accion`, `te_hace_caso_cartas` y `darse_cuenta.prohibido_lider`.

`--validar` chequea el mazo fijo y corre partidas de cada variante verificando en cada turno que el total de cartas no cambie
y que Banco + jugadores = `banco_total`.

En `"simulacion"` se ajusta la cantidad de partidas, la semilla y la mezcla de bots (`poblacion`):
`codicioso` (va por la corona), `salidor` (va por Darse Cuenta), `agresivo` (ataca al líder),
`adaptativo` (cambia de plan según su mano) y `azar` (línea base). Cada perfil (`perfiles`) tiene, desde v1.5, `honestidad`
(probabilidad de cumplir una promesa) y `credulidad` (cuánto le cree a las promesas ajenas).

## Estructura

- `data/cartas_v1_3.json`, `data/conquistas.json`: las 72 cartas (con `copias`) y las 8 Conquistas.
- `migajeros/mazo.py`: arma el mazo fijo de 72.
- `migajeros/motor.py`: turno, Caprichos, Inversión, Crisis, reacciones.
- `migajeros/efectos_declarativos.py`: efectos declarados en el JSON (la mayoría de las cartas).
- `migajeros/efectos_v1_2.py` y `migajeros/efectos.py`: efectos escritos en Python para las cartas con `"codigo"` y helpers.
- `migajeros/bots.py`: cómo deciden, negocian y reaccionan los bots.
- `migajeros/reporte.py`: CSV y reporte HTML.
- `revisiones-migajeros.md`: historial de dudas de reglas, defaults usados y hallazgos.

## Cómo agregar una carta (v1.7)

Las cartas (iguales desde v1.3; la v1.7 solo suma la marca de kit ✦ en 18 cartas) están en `data/cartas_v1_3.json`. **La mayoría de las cartas nuevas se agregan solo con datos**:

1. Agregá un objeto a `"cartas"`:
   ```json
   {"id": "visto_a_las_3am", "nombre": "Visto a las 3 AM", "familia": "HISTERIQUEO", "etiquetas": ["DISTANCIA"],
    "copias": 2, "icono": "🌙",
    "regla": "Ganá 1 🍞. Un rival mete 1 carta de su mano al azar en su Inversión.",
    "frase": "Lo vio. A las 3:07. Y no contestó.",
    "efecto": [{"op": "ganar", "n": 1},
               {"op": "atacar", "a": "rival", "efecto": [{"op": "invertir_azar", "n": 1}]}]}
   ```
   - `copias`: cuántas hay en la caja. Todas entran en 3, 4, 5 y 6 jugadores (no hay escalado de mazo).
   - `familia`: `ATENCION`, `HISTERIQUEO`, `EXCUSAS` o `REALIDAD`. Las etiquetas sirven para los Caprichos (`SENAL` = Red Flag).
   - Las cartas de Atención (material de Caprichos) no llevan `efecto`.
2. **Operaciones disponibles** (detalle en `migajeros/efectos_declarativos.py`):
   - Sobre el sujeto: `ganar`, `pagar`, `perder`, `robar`, `invertir` (con `"boca_abajo": true` = en negación), `invertir_azar`, `invertir_mazo`, `limpiar` (99 = toda), `descartar`, `dar_carta`, `quitar_carta`, `proteger` y `recuperar` (con `familia`).
   - De estructura: `atacar` (`"a": "rival" | "lider" | "rivales"`, con `"n"`), `elegir` (`"opciones": [[...], [...]]`, elige quien juega) y `dilema` (`"negarse"` / `"aceptar"`, elige el objetivo).
   - Dentro de `atacar`, el sujeto es el objetivo. Las Excusas lo cancelan solas, y el bot ya sabe valuar todas las operaciones: no hay que tocar `bots.py`.
3. Si la carta es una variante de otra con el mismo título (como las 4 Darse Cuenta), usá el mismo `id` y un `sub` distinto, con su propio `subtitulo`.
4. Si querés que la carta se reserve para la victoria (como Darse Cuenta), agregá `"reservar_para_salida": true`.
5. **Mantené el mazo en 72.** Si sumás una carta, sacá otra de su familia, o creá una expansión aparte. Después corré `python3 simular.py --validar` (chequea cartas, Migajas y que el efecto se pueda ejecutar) y `python3 simular.py --variantes v1_7_oficial` para ver el impacto.

**Casos que piden código:** si la carta hace algo que ninguna operación cubre (por ejemplo, mirar la mano ajena y elegir), tenés dos opciones:
- Agregar una operación nueva a `valor_op` y `ejecutar_op` en `efectos_declarativos.py`. Desde ahí la puede usar cualquier carta futura.
- Escribir un efecto a mano en `efectos_v1_2.py` con `efecto("id")((evaluar, ejecutar))` y marcar la carta con `"codigo": "v1_2"`. Hoy son así Dar Vuelta la Tortilla, Escena de Celos, Capturas al Grupo, Escena de Control, Charla de Bar, Mis amigos tenían razón, Necesito tiempo y las reacciones de Excusas.

**Conquistas nuevas:** se agregan en `data/conquistas.json` con su `meta_por_escala` (3 · 4 · 5 · 6). Para que una Manía nueva tenga efecto hay que programarla en `motor.py` (buscá `self.mania`). La dificultad medida se recalcula simulando con la Conquista fija (`--conquista id`) y comparando las Migajas de Caprichos por turno con las bandas del comentario del archivo.

> La estructura general del proyecto, los requisitos y cómo levantar el tablero están en `../README.md`.
