# Revisiones Migajeros (sobre GDD v1.1)

El GDD original (`../historico/arte-v1-0/Migajeros_Paquete_Prompts_Google_Flow.md`) no se modifica. Acá se anotan dudas y el default que usa el simulador hasta que se decida. Cada default está en `config/variantes.json` cuando es un parámetro.

| # | Duda | Default del simulador | Estado |
|---|------|-----------------------|--------|
| 1 | ¿Cumplir un Capricho gasta 1 acción? ¿Se puede repetir el mismo Capricho? | Gasta 1 acción; repetible en turnos distintos (`capricho_gasta_accion`) | Pendiente |
| 2 | "Atención distintas": ¿título o etiqueta distinta? | Título distinto | Pendiente |
| 3 | Renta: ¿+1 total o +1 por montón con 3? | +1 total (`renta_por_monton: false`) | Pendiente |
| 4 | ¿La Crisis se dispara también por efectos (Actitud Fantasma, Te Ignora, Escena de Control)? | Solo al pagar Caprichos (`crisis_solo_por_capricho`) | Pendiente |
| 5 | Carta de Realidad metida en la Inversión: ¿a qué montón? | Montón aparte "Realidad" (cuenta para el límite, no da renta) | Pendiente |
| 6 | "Te Ignora": la opción de intercambiar mano con Inversión está en 3.2 pero no en la carta (9.4) | Vale solo el texto de la carta | Pendiente |
| 7 | "Te Hace Caso": "hasta 3" (3.2) vs "3" (carta) | 3 o todas si tiene menos, como dice la carta (`te_hace_caso_cartas`). Con "hasta 3" el jugador podría barajar 0 y la opción se vuelve "pagá 2" | Pendiente |
| 8 | Excusas como reacción: ¿gratis fuera de turno? ¿Excusa contra Excusa? | Gratis, sin contra-respuesta | Pendiente |
| 9 | ¿Cuándo se chequean las 30 Migajas? ¿Banco vacío? | Apenas se alcanzan; banco de 120, si se vacía no se cobra | Pendiente |
| 10 | Mazo agotado | Se baraja el Archivo del Chat como nuevo mazo | Pendiente |
| 11 | Mercado: ¿se repone al comprar? ¿Qué es "Renovar Mercado"? | Se repone del mazo; Renovar = descartar 1 del Mercado y reponer | Pendiente |
| 12 | Negociación: ¿qué se intercambia y quién? | Solo el jugador activo, cartas de mano y Migajas, sin promesas | Pendiente |
| 13 | Kit inicial: ¿al azar o elegido? | Al azar por familia, sacado del mazo antes de barajar | Pendiente |
| 14 | Sentido de juego (multa "a tu derecha") | Horario; derecha = jugador anterior | Pendiente |
| 15 | Empates en "más Migajas" / "más Inversión" | Afecta a todos los empatados (Reina del Visto) o elige el atacante (cartas) | Pendiente |
| 16 | Perfiles de jugador de la sección 7 (v1.0 / revisado / nuevo) no definidos | Bots propios: codicioso, salidor, agresivo, azar | Pendiente |
| 17 | Sin límite de turnos | Corte a 60 rondas = partida trabada (`max_rondas`) | Pendiente |
| 18 | Borrador del Chat: ¿se puede usar la carta guardada? | Vuelve a la mano al inicio de tu turno; al cierre guardás 1 (protegida de robos) | Pendiente |
| 19 | Trueque de Descarte: ¿la "carta superior" es la de antes o después de descartar? | La de antes de descartar | Pendiente |
| 20 | Escena de Control si el líder sos vos | El bot no la juega; si hay empate elige a otro de los empatados | Pendiente |
| 21 | Excusas en el Borrador | No sirven como reacción (solo las de la mano) | Pendiente |

## Hallazgos de la simulación (bots, 300 partidas por escala)

- Con las reglas v1.1 tal cual, Darse Cuenta **no** queda en ~30% en todas las escalas: da ~20% en 3J, ~36% en 4J, ~56% en 5J y ~81% en 6J. En mesas grandes hay más Red Flags circulando, es fácil "no ser líder" y el líder recibe ataques de 5 rivales.
- Las variantes que más corrigen 6J: `salida_4rf_5_6j` (4 Red Flags en 5J y 6J → 41% y 61%) y `menos_rf_5_6j` (6 Red Flags en 5J y 6J → 51% y 60%). Ninguna llega sola al 30%; combinarlas es el próximo paso a probar.
- `meta_25` acorta las partidas (8 rondas en 6J) pero no corrige el desbalance.
- Estos números dependen de cómo juegan los bots: sirven para comparar variantes entre sí, y conviene confirmarlos en mesa real.
- `combo_5_6j` (las dos juntas) deja Darse Cuenta en ~20% en 5J y ~29% en 6J, pero en 6J sube a ~13% de partidas trabadas y 21 rondas: se pasa de largo. Un punto medio (por ejemplo 7 Red Flags en 6J) es candidato a probar.

## Reglamento v1.2 (`Migajeros_GDD_v1-2.md`, variante `v1_2_oficial`)

Decisiones tomadas con el autor y validadas con simulación (bots). El GDD v1.1 queda intacto; v1.1 se sigue simulando con `v1_1_oficial`.

| # | Decisión v1.2 | Parámetro / código |
|---|---------------|--------------------|
| 22 | Mazo fijo: 72 cartas (9 RF, 4 DC) en todas las escalas | `escalado` = 9/4 en 3–6J |
| 23 | Cartas y efectos v1.2 (captar atención da Migajas del Banco; ataques y Realidad mandan Migajas al Banco; nadie cobra Migajas de otro jugador) | `version_cartas: "v1_2"` → `data/cartas_v1_2.json` + `migajeros/efectos_v1_2.py` |
| 24 | Parámetros por escala: cualquier número puede ser `{"3":..,"4":..,"5":..,"6":..}` | `config.resolver_por_jugadores` (excepto `escalado`) |
| 25 | Meta del Rey 30/30/29/24; RF para salir 3/4/4/3; tope de Migajas para salir 10/sin tope/sin tope/8 (99 = sin tope) | `meta_migajas`, `darse_cuenta.*` |
| 26 | Migajas iniciales: 3 + asiento × (2 en 3–4J, 1 en 5–6J) | `migajas_por_asiento` (número, por escala o lista) |
| 27 | «¡Date Cuenta!»: el objetivo elige Negarse / Aceptar; 4 versiones (`sub`: usando, visto, capturas, grupo) | `efectos_v1_2.DC_VARIANTES` |
| 28 | Bono de Trato: el socio cobra +1 del Banco al cerrar el trato del turno | `bono_trato_socio` (también `bono_trato_activo`, `bono_trato_cartas_socio`) |
| 29 | Crisis también por efectos (la 6.ª carta entra por Love Bombing, Negarse, Actitud Fantasma...) | `crisis_solo_por_capricho: false` |
| 30 | Banco vacío: se corona quien tenga más Migajas (empate: el que juega más tarde) | `banco_vacio_corona: true` |
| 31 | Negociación: solo con el activo, de su interés, sin triangular. El bot ya negociaba solo como activo; no ofrece trato si el bono coronaría al socio | `bots.negociar` |
| 32 | El objetivo de «¡Date Cuenta!» decide con una estimación de costo (Migajas × valor subjetivo + cartas perdidas + riesgo de Crisis + si busca salir) | `efectos_v1_2.costos_reaccion` |

### Hallazgos v1.2

- **Resultado final (3000 partidas por escala):** DC 33,3 / 28,5 / 28,7 / 32,8% en 3/4/5/6J; trabadas ≤0,1%; rondas 9,4 / 9,7 / 8,9 / 5,7 (≈27 / 36 / 44 / 34 turnos en total). Victorias por asiento con rango de 5,5 / 4,2 / 5,6 / 2,3 puntos (v1.1: 11,7 / 8,4 / 10,3 / 14,0 con 300 partidas).
- **El mazo fijo solo no balancea** (`v1_2_meta_30`: DC 38–51% y el Banco vacío en 1/3 de las partidas de 6J). La tabla por escala es imprescindible.
- **El Banco (120 Migajas) limita las mesas grandes.** Con meta 28–30 en 6J el Banco se agota antes de que alguien llegue (7% de partidas trabadas sin la regla de Banco vacío). Por eso baja la meta en 6J y existe la regla de Banco vacío, que hoy termina el 8–9% de las partidas de 5–6J.
- **Bono de Trato:** duplica los tratos (3J: 6,2 → 13,4 por partida; 4J: 11,5 → 20,0) y le saca peso a la salida (sin bono el DC sube a 40–50%). La versión en cartas (el socio roba 1) acelera mucho y le da al J1 hasta 45% en 3J: descartada.
- **Equidad por asiento:** la regla base del autor (+1 por asiento) alcanza en 5–6J (rango ≤4,3 pts) pero no en 3–4J (J1 37,8% en 3J). +2 por asiento empareja 3–4J pero sobrecompensa en 5–6J. Queda +2 / +1.
- **Dilema Negarse/Aceptar:** los bots se niegan ~2 veces de cada 3 (por partida: 0,7–0,9 negativas contra 0,3–0,5 aceptaciones). Quien va por la corona prefiere hundirse antes que pagar. Conviene validar en mesa si el «Negarse» de *te está usando* y *todos lo ven menos vos* (que dan Migajas) no es demasiado tentador.
- **6J es corta en rondas (≈5,7)**, pero en turnos totales queda parecida a 3J/4J. Está alineada con la regla de oro (las mesas grandes no se estiran). Si en mesa se siente corta, `v1_2_6j_largo` (meta 26, 4 RF sin tope) da 6,9 rondas con DC 23%.
- **Limitaciones del modelo:** los bots no hacen promesas ni alianzas, no farolean y negocian 1 carta por 1 carta o por 1–2 Migajas. La triangulación no se modela (está prohibida, así que no hace falta). Las ilustraciones y la legibilidad no se pueden simular.

## Revisión 1.3 (`v1_3_oficial`, documentada en `Migajeros_GDD_v1-2.md`)

| # | Decisión v1.3 | Parámetro / código |
|---|---------------|--------------------|
| 33 | La partida termina solo por Rey o Darse Cuenta. Si el Banco no alcanza para un pago, el faltante lo paga el jugador con más Migajas (si sos vos, el siguiente) | `banco_sin_fondos: "lider_paga"`, `banco_vacio_corona: false` |
| 34 | Negación: las cartas que entran por negarse a un «¡Date Cuenta!» van boca abajo (sin renta, cuentan para el límite y para Darse Cuenta) | `Jugador.boca_abajo`, ops `invertir` con `boca_abajo` e `invertir_mazo` |
| 35 | Las 4 Darse Cuenta se recalibraron (tabla 6.2 del GDD) | `data/cartas_v1_3.json` |
| 36 | Recaída (El Ex que Vuelve) paga 2 menos si usás una carta de tu Inversión | `recaida_descuento: 2` |
| 37 | 5J: Migajas por asiento 0,1,2,3,5 (el 5.º arranca con 8) | `migajas_por_asiento: {"5": [0,1,2,3,5]}` |
| 38 | Efectos declarativos: 13 cartas con efecto (incluidas las 4 Darse Cuenta) se describen con operaciones en el JSON; con las 11 de Atención (solo datos), 24 de 36 definiciones no tienen código. El bot las valúa en forma genérica | `migajeros/efectos_declarativos.py` |
| 39 | Dificultad de las Conquistas = bandas de Migajas de Caprichos por turno (simulación con Conquista fija) | `data/conquistas.json` → `dificultad_medida`, `medicion` |
| 40 | Corte al líder (impuesto por turno) disponible pero no adoptado: suma una regla y el objetivo ya se cumple | `impuesto_lider`, variante `v1_3_corte_lider` |

### Hallazgos v1.3 (3000 partidas por escala)

- **DC 32,8 / 29,7 / 31,4 / 31,1%** en 3/4/5/6J; rondas 9,8 / 10,1 / 9,1 / 6,0; trabadas ≤0,2%; rango entre asientos 1,1 / 3,3 / 3,6 / 2,3 pts.
- **Banco:** el pago del líder casi no se usa (≈0,4–0,8 Migajas por partida en 5–6J), pero garantiza que nunca falte con qué pagar. Sin el final por Banco vacío no aparecen trabadas.
- **«¡Date Cuenta!»:** con la negación boca abajo, los objetivos se niegan el 39% de las veces (v1.2: 66%). Por versión: te está usando 27%, te clavó el visto 29%, mirá las capturas 35% y todos lo ven menos vos 54%. Quien tiene la Inversión casi llena acepta (negarse le dispara la Crisis); quien va por la corona con lugar libre se niega. Los atacantes eligen objetivos que van a aceptar, y eso baja la tasa de las versiones chicas.
- **Bot:** se corrigió una heurística. Bajarle Migajas a quien busca salir ahora cuenta como ayudarlo, no como dañarlo.
- **Conquistas:** la dificultad medida contradice la impresa. Love Bomber (2 → 5) y Reina del Visto (2 → 4) son las más duras; Inalcanzable (5 → 3) y Casi Algo (4 → 2) son de las más fáciles. El Ex que Vuelve era muy fácil (92% Rey en ~5 rondas) y con Recaída −2 queda en 78% Rey y 7,7 rondas: sigue siendo la más fácil y es la que usa el manual.
- **Pendiente para mesa real:** el DC por Conquista va de 17% (Inalcanzable) a 52% (Nada Serio). El 30/70 se cumple en promedio. Si se quiere parejo por Conquista, el próximo paso sería un ajuste por Manía.

## Limpieza: solo reglas vigentes (29/11/2026)

El simulador, el tablero y los imprimibles quedaron alineados solo con el reglamento v1.3 (`Migajeros_GDD_v1-2.md`, revisión 1.3).
Las secciones anteriores de este archivo son historial: mencionan variantes y parámetros que ya no existen.

- **Mazo fijo:** se eliminó el escalado de mazo (`escalado` en `config/variantes.json`, iconos 3+/4+/5+/6 en `data/cartas.json` y el
  campo `escala` de las cartas, reemplazado por `copias`). El mazo es siempre 72 cartas + 8 Conquistas.
- **Una sola versión de cartas:** se borraron `data/cartas.json` (v1.1) y `data/cartas_v1_2.json`, el parámetro `version_cartas` y los
  efectos v1.1/v1.2 que la v1.3 reemplaza (incluido el «Te hace caso» que le pagaba 2 Migajas a quien jugaba Darse Cuenta).
- **Parámetros quitados:** `banco_vacio_corona`, `banco_sin_fondos` (siempre paga el líder), `impuesto_lider`, `bono_trato_activo`,
  `bono_trato_cartas_socio`, `bono_trato_solo_si_menos`, `renta_por_monton`, `crisis_solo_por_capricho`, `capricho_gasta_accion`,
  `te_hace_caso_cartas` y `darse_cuenta.prohibido_lider` (siempre activo).
- **Variantes:** queda solo `v1_3_oficial`; la base ya tiene los valores de la tabla de la sección 3.
- Con la misma semilla, `v1_3_oficial` da exactamente los mismos resultados que antes de la limpieza.
- **Pendiente de definir (no se tocó):** el Bono de Trato no se paga si el Banco está vacío (la 1.3 diría que paga el líder);
  Montaña Rusa toma "2 cartas iguales" como 2 del mismo montón; Recaída deja pagar con cartas boca abajo.


## Reglamento v1.4 (`Migajeros_GDD_v1-2.md`, revisión 1.4, variante `v1_4_oficial`) · 29/11/2026

Momfus aprobó aplicar el análisis `analisis-mecanicas-migajeros.md`. Las propuestas firmes pasan a regla oficial; las de "probar en mesa" quedan como variantes aparte. `v1_3_oficial` se renombró `v1_4_oficial`, y `v1_3_anterior` reproduce la v1.3 para comparar.

| # | Decisión v1.4 | Parámetro / código |
|---|---------------|--------------------|
| 41 | Modificador de meta impreso en cada Conquista (−5 a +4; en 6J la mitad) | `data/conquistas.json` → `modificador_meta`; se activa con `modificador_meta_conquista` (base: `true`) |
| 42 | La multa de la Crisis va al Banco (antes, al jugador de la derecha) | `crisis_multa_al_banco` (base: `true`) |
| 43 | Reacciones ⚡: una por efecto y por jugador, no se responden; "apuntar" = te nombra a vos o a "el líder" si sos vos; empate en la punta lo elige quien juega la carta | `motor.resolver_ataque` (No es lo que parece ya no se suma a otra reacción) |
| 44 | *Necesito tiempo* puede dejar pasar un «¡Date Cuenta!» que querés aceptar | `motor.resolver_ataque` (el bot lo deja pasar si busca salir) |
| 45 | Sin Banco no hay Bono de Trato (cierra el pendiente) | `Partida.bono_para` |
| 46 | Recaída solo con cartas boca arriba de tu Inversión (cierra el pendiente) | `motor.opciones_capricho` |
| 47 | Montaña Rusa: renta con 2 cartas en un mismo montón (cierra el pendiente; ya era así en el código) | umbral de renta 2 |
| 48 | Variante para probar en mesa: meta 28 en 5J | `v1_4_meta5j_28` |
| 49 | Variante para probar en mesa: el líder no cobra el Bono de Trato | `v1_4_bono_sin_lider` → `bono_trato_sin_lider` |
| 50 | Variante para probar en mesa: «¿Quién me da bola?» (el activo pide una familia, cada uno hace una oferta, el activo elige) | `v1_4_quien_me_da_bola` → `negociacion_quien_me_da_bola` (aproximación en `bots.negociar`) |
| 51 | Partida narrada turno a turno: el motor guarda cada turno con sus líneas y cómo quedó la mesa | `Partida.turnos_narrados`; `/api/narrar` devuelve `turnos` |

### Hallazgos v1.4 (3000 partidas por escala)

- **`v1_4_oficial`:** DC 33,9 / 31,2 / 33,5 / 31,6% en 3/4/5/6J; rondas 10,2 / 10,4 / 9,9 / 6,2 (≈29 / 40 / 48 / 34 turnos); trabadas ≤0,2%; rango entre asientos 3,6 / 3,3 / 3,4 / 2,1 pts.
- **Contra `v1_3_anterior`** (DC 32,5 / 29,7 / 31,2 / 31,3%): +1 o 2 puntos de DC y ~0,3 rondas más.
- **Por Conquista** (800 partidas por escala con la Conquista fija): DC de 25% (Inalcanzable) a 42% (Nada Serio), antes 17–52%. Rondas 8,9–10,0, antes 7,5–11,0. Las estrellas no cambian.
- **5J es la escala más larga** (~48 turnos). `v1_4_meta5j_28` la baja a ~46 turnos con DC 29,7%. Es la candidata a adoptar si en mesa 5J pasa de 30 minutos.
- **`v1_4_bono_sin_lider`:** DC 37,6 / 34,9 / 35,5 / 33,2%, +0,5–0,8 rondas. Si se adopta, hay que bajar el tope de Migajas para salir en 3J.
- **`v1_4_quien_me_da_bola`:** DC 40,5 / 40,2 / 44,8 / 43,0%, ~20% menos tratos. Con una oferta por jugador, los bots cierran menos tratos y la corona se frena. Hay que medirla en mesa: los bots no negocian como personas.


## Reglamento v1.5 (`Migajeros_GDD_v1-2.md`, revisión 1.5, variante `v1_5_oficial`) · 29/11/2026

Momfus aprobó la revisión 1.5. Objetivo: que se explique más rápido y se sienta más party game, sin complicar las reglas ni perder la esencia (mazo fijo 72 + 8, fichas de Migajas, Red Flags, ~30% de Darse Cuenta). `v1_4_oficial` se renombró `v1_5_oficial`, y `v1_4_anterior` reproduce la v1.4 para comparar.

| # | Decisión v1.5 | Parámetro / código |
|---|---------------|--------------------|
| 52 | Promesas en el trato: además de cartas y Migajas se pueden prometer Migajas para después (0–5); al empezar su próximo turno, quien prometió decide si paga. Se puede decir cualquier cosa, pero solo se entrega lo que se da en el momento. El Bono de Trato no cambia | `promesas` (base: `true`); mesa interactiva: el trato acepta `"promesa": n` y llega una pregunta pendiente `"promesa"` (`si` / `no`); stats `promesas`, `promesas_cumplidas`, `promesas_rotas`; narración 💌 / 💔 / 🤞 |
| 53 | Meta 28 en 5J (antes 29): tabla del Rey 30 · 30 · 28 · 24. Deja de ser la variante `v1_4_meta5j_28` | `meta_migajas` en `"base"` |
| 54 | Modo introductorio «Amor Fugaz» (~15 min): meta 22 (6J: 20) sin el 👑 de la Conquista; salir con 2 Red Flags sin tope de Migajas; sin Manía, Borrador, Releer el Chat ni Trueque de Descarte | `v1_5_amor_fugaz`: `meta_migajas` 22/22/22/20, `darse_cuenta.red_flags_necesarias` 2, `migajas_max` 99, `manias: false`, `modificador_meta_conquista: false`, `borrador_max: 0`, `releer_chat: false`, `trueque_descarte: false` |
| 55 | Parámetros nuevos para apagar piezas sin tocar el código | `manias`, `releer_chat`, `trueque_descarte` (base: `true`) |
| 56 | Variantes renombradas: las de probar en mesa siguen como variantes aparte | `v1_5_bono_sin_lider`, `v1_5_quien_me_da_bola`; para comparar, `v1_5_sin_promesas` y `v1_4_anterior` |
| 57 | Perfiles de bots con honestidad y credulidad para las promesas | `perfiles.*.honestidad` (prob. de cumplir: codicioso 0,4 · salidor 0,7 · agresivo 0,3 · adaptativo 0,6 · azar 0,5) y `credulidad` (cuánto le cree a promesas ajenas; la confianza arranca en 0,6 y sube o baja según lo que cada uno cumple) |
| 58 | Manual reordenado sin cambiar reglas: "El juego en 30 segundos", «Amor Fugaz» como primera partida, excepciones en "Para cuando ya jugaste una vez". Actuar las Excusas es una sugerencia, nunca una regla | `MANUAL_Migajeros.md`, GDD sección 2 |

### Hallazgos v1.5 (3000 partidas por escala)

- **`v1_5_oficial`:** DC 35,8 / 34,0 / 30,9 / 30,4% en 3/4/5/6J; rondas 10,2 / 10,5 / 9,6 / 6,1 (≈30 / 40 / 46 / 34 turnos); tratos 17,2 / 23,6 / 28,5 / 23,6 por partida.
- **Promesas:** 7,4 / 9,9 / 12,1 / 10,2 por partida, rotas 4,3 / 5,8 / 7,0 / 5,3. Suman ~2–3 tratos por partida (≈+12%) y se rompen ~58% de las veces.
- **Contra `v1_4_anterior`** (DC 33,8 / 30,1 / 34,6 / 31,7%; 30 / 41 / 49 / 35 turnos): 5J baja ~3 turnos y su DC baja a 30,9%; 3J y 4J suben 2–4 puntos de DC.
- **Victorias por asiento:** 3J 33,2 / 35,2 / 31,6 · 4J 24,0 / 24,6 / 27,1 / 24,1 · 5J 19,6 / 20,0 / 19,7 / 20,4 / 20,3 · 6J 16,6 / 17,8 / 15,9 / 15,6 / 16,7 / 17,4.
- **Por Conquista:** DC Casi Algo 26 · Ex que Vuelve 28 · Inalcanzable 29 · Vueltero 30 · Adicto 31 · Love Bomber 31 · Reina del Visto 41 · Nada Serio 45.
- **`v1_5_amor_fugaz`:** DC 30,7 / 30,2 / 35,2 / 28,7%; rondas 7,2 / 5,9 / 5,8 / 4,5 (≈21 / 22 / 27 / 24 turnos); tratos 11,4 / 14,8 / 19,7 / 18,5; promesas 5,3 / 6,8 / 9,0 / 8,4 (rotas 3,1 / 3,8 / 5,0 / 4,3).
- **Variantes para probar en mesa:** `v1_5_bono_sin_lider` DC 39,6 / 37,5 / 34,5 / 30,4%; `v1_5_quien_me_da_bola` DC ~40% en todas las escalas.
- **Duración estimada en mesa** (35–40 s por turno): completo 3J ~18 min, 4J ~25, 5J ~28, 6J ~21; «Amor Fugaz» 12–17 min.


## Reglamento v1.6 (`Migajeros_GDD_v1-2.md`, revisión 1.6, variante `v1_6_oficial`) · 29/11/2026

Momfus aprobó la revisión 1.6: ritmo de partida, sin mecánicas nuevas. Sale de `analisis-ritmo-migajeros.md` (consejos ✅ aplicados; ❌ descartados). `v1_5_oficial` se renombró `v1_6_oficial`, y `v1_5_anterior` reproduce la v1.5 para comparar.

| # | Decisión v1.6 | Parámetro / código |
|---|---------------|--------------------|
| 59 | Regla del visto en el trato: *«ofrecé; si el otro no contesta mientras contás hasta 10, te clavó el visto y no hay trato. Una sola contraoferta.»* Reemplaza a "si en un minuto no hay trato". Vale también en «Amor Fugaz». Es de mesa: el simulador no la mide | `MANUAL_Migajeros.md`, GDD 4.2 |
| 60 | Tope de Migajas para salir 8 · 18 · sin tope · 8 (antes 10 · sin tope · sin tope · 8). En «Amor Fugaz», sin tope | `darse_cuenta.migajas_max` en `"base"` (99 = sin tope) |
| 61 | Kits armados al guardar (consejo, no regla): al terminar, cada uno separa 1 Atención, 1 Histeriqueo sin Red Flag y 1 Excusa. Preparación ~2 minutos | `MANUAL_Migajeros.md` (recuadro y tarjeta de referencia) |
| 62 | Consejos de ritmo (no reglas): "pensá en el turno ajeno" y "si dudás, renová" | `MANUAL_Migajeros.md`, recuadro "Para que la partida vuele" |
| 63 | Mapa de la mesa: qué va al centro y qué frente a cada jugador | `MANUAL_Migajeros.md` sección 5, GDD 2.1 |
| 64 | Variantes renombradas | `v1_6_oficial`, `v1_6_amor_fugaz`, `v1_6_sin_promesas`, `v1_6_bono_sin_lider`, `v1_6_quien_me_da_bola`; para comparar, `v1_5_anterior` |
| 65 | Descartado: robar al cerrar el turno (queda apagado) | `robo_al_cierre: false` |
| 66 | Descartado: kit de 3 cartas al azar (queda apagado) | `kit_al_azar: false` |
| 67 | El resumen trae la duración estimada y las promesas por escala | `salida/resumen.json` → escalas: `minutos` (turnos × 38 s), `promesas`, `promesas_cumplidas`, `promesas_rotas` |

### Hallazgos v1.6 (3000 partidas por escala)

- **`v1_6_oficial`:** DC 31,9 / 29,7 / 32,8 / 30,2% en 3/4/5/6J; rondas 10,3 / 10,3 / 9,6 / 6,2 (≈30 / 40 / 46 / 35 turnos); ~19 / 25 / 29 / 22 minutos; tratos 17,6 / 23,9 / 28,5 / 23,8.
- **Promesas:** 7,7 / 10,2 / 12,0 / 10,3 por partida, rotas 4,5 / 6,0 / 6,9 / 5,4.
- **Contra `v1_5_anterior`** (DC 34,8 / 33,2 / 32,1 / 27,7%; 30 / 41 / 46 / 35 turnos; 19 / 26 / 29 / 22 minutos): con el tope nuevo, 3J y 4J vuelven a ~30% sin alargar la partida.
- **Tope 4J:** primero se probó 14 y la DC bajaba a 26%. Con 18 queda en 29,7%.
- **`v1_6_amor_fugaz`:** DC 30,8 / 30,9 / 35,4 / 28,6%; rondas 7,1 / 5,9 / 5,8 / 4,4 (≈20 / 22 / 27 / 24 turnos); ~13 / 14 / 17 / 15 minutos.
- **Por Conquista** (orientativo, medido con el tope 10/14 previo): DC 26–30% en seis Conquistas; Reina del Visto 37, Nada Serio 44.
- **Regla del visto, kits armados y consejos de ritmo:** no cambian la simulación. Son de mesa.
- **Descartado (#65) `robo_al_cierre`:** la DC cae a 19–26% y aparecen partidas trabadas (1–2%); con mano de 6, 21–28%. La salida depende de robar y jugar en el mismo turno.
- **Descartado (#66) `kit_al_azar`:** la DC sube a ~55%: entran Red Flags en la mano inicial. Se reemplaza por los kits armados al guardar (#61).
- **Descartado:** bajar la meta para acortar (ya probado en la 1.4: la DC se derrumba). Para partidas cortas está «Amor Fugaz».
- **Para probar en mesa:** cronómetro en mano, si la regla del visto se respeta y si 5J entra en 30 minutos. Un reloj de arena de 30 s queda para después.

## Reglamento v1.7 (`reglas/Migajeros_GDD.md`, revisión 1.7, variante `v1_7_oficial`) · 02/12/2026

Se aplican las propuestas de `analisis/propuestas-disenador-sacar-sumar-v1-6.md`. `v1_6_oficial` pasa a `v1_6_anterior` (y `v1_6_amor_fugaz` a `v1_6_amor_fugaz_anterior`) para comparar.

| # | Decisión v1.7 | Parámetro / código |
|---|---------------|--------------------|
| 68 | Meta del Rey impresa en cada Conquista, un número por escala (sale el modificador de meta) | `meta_en_conquista: true`, `data/conquistas.json` → `meta_por_escala`; `modificador_meta_conquista: false` |
| 69 | 3 Red Flags para Darse Cuenta en todas las escalas; tope 8 · 10 · 8 · 8 | `darse_cuenta.red_flags_necesarias: 3`, `migajas_max` |
| 70 | «¡Date Cuenta!» no gasta acción (1 por turno) | `amigo_sin_accion: true`; métrica `amigo_libre` |
| 71 | Sale el Trueque de Descarte | `trueque_descarte: false` |
| 72 | El Borrador del Chat pasa a la variante «Chat privado» | `borrador_max: 0`; variante `v1_7_chat_privado` |
| 73 | «¿Quién me da bola?» solo en 5–6J | `negociacion_quien_me_da_bola: {"5": true, "6": true}` |
| 74 | 3J arranca con 3 · 5 · 8 Migajas | `migajas_por_asiento.3: [0, 2, 5]` |
| 75 | Kit inicial con cartas marcadas ✦ (6 por familia) | `kit_marcadas` (`motor.preparar`) |
| 76 | «Amor Fugaz»: meta 22 siempre, El Casi Algo como primera partida, 2 Red Flags (3 en 5–6J) | `v1_7_amor_fugaz`, `v1_7_af_casi_algo` |
| 77 | De mesa (no cambian la simulación): Realidad a la pila boca abajo, Excusas violeta, Conquistas tarot, tarjeta de dos caras, renglón «Esta vez va a cambiar porque…», variantes opcionales «¡Me está dando bola!» y «El Bono no corona» | manual, GDD e imprimibles |

### Hallazgos v1.7 (3000 partidas por escala)

- **`v1_7_oficial`:** DC 30,5 / 31,0 / 33,0 / 32,1 %; ~20 / 21 / 22 / 22 minutos (1.6: ~19 / 25 / 30 / 22). Sin partidas trabadas. Pagos del líder 0 / 0,2 / 0,3 / 0,4 (1.6: hasta 2,6 en 5J).
- **Por Conquista** (1500 por Conquista y escala, `calFinal.json`): las 32 combinaciones entre 27 y 35 %.
- **Kit marcado:** con el kit fijo la DC de 5–6J subía a 42–48 % con las metas viejas; se eligió el kit B (el de la tabla) y se bajaron las metas 1 · 2 · 2 en 4 · 5 · 6J.
- **«Amor Fugaz»:** con 2 Red Flags en 5–6J la DC llegaba a 42–53 %. Con 3 vuelve a 24–31 %, pero dura ~20–26 minutos. Con El Casi Algo en 3–4J, 36–40 % (3 Red Flags ahí la baja a 23–27 %: se deja en 2 y se prueba en mesa).
- **«Chat privado»:** DC 29,6 / 33,1 / 35,5 / 39,3 %.
- **Asientos:** 3J parejo (34 · 34 · 32). En 4–6J el primer asiento gana ~3 puntos menos que el justo. A medir en mesa.
- **Perfil salidor en 3J:** 41,6 % de victorias por aparición (1.6: 44,8 %).
