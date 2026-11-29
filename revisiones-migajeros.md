# Revisiones Migajeros (sobre GDD v1.1)

El GDD original (`Migajeros_Paquete_Prompts_Google_Flow.md`) no se modifica. Acá se anotan dudas y el default que usa el simulador hasta que se decida. Cada default está en `config/variantes.json` cuando es un parámetro.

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
| 27 | «¡Amigo, Date Cuenta!»: el objetivo elige Negarse / Aceptar; 4 versiones (`sub`: usando, visto, capturas, grupo) | `efectos_v1_2.DC_VARIANTES` |
| 28 | Bono de Trato: el socio cobra +1 del Banco al cerrar el trato del turno | `bono_trato_socio` (también `bono_trato_activo`, `bono_trato_cartas_socio`) |
| 29 | Crisis también por efectos (la 6.ª carta entra por Love Bombing, Negarse, Actitud Fantasma...) | `crisis_solo_por_capricho: false` |
| 30 | Banco vacío: se corona quien tenga más Migajas (empate: el que juega más tarde) | `banco_vacio_corona: true` |
| 31 | Negociación: solo con el activo, de su interés, sin triangular. El bot ya negociaba solo como activo; no ofrece trato si el bono coronaría al socio | `bots.negociar` |
| 32 | El objetivo de «¡Amigo, Date Cuenta!» decide con una estimación de costo (Migajas × valor subjetivo + cartas perdidas + riesgo de Crisis + si busca salir) | `efectos_v1_2.costos_reaccion` |

### Hallazgos v1.2

- **Resultado final (3000 partidas por escala):** DC 33,3 / 28,5 / 28,7 / 32,8% en 3/4/5/6J; trabadas ≤0,1%; rondas 9,4 / 9,7 / 8,9 / 5,7 (≈27 / 36 / 44 / 34 turnos en total). Victorias por asiento con rango de 5,5 / 4,2 / 5,6 / 2,3 puntos (v1.1: 11,7 / 8,4 / 10,3 / 14,0 con 300 partidas).
- **El mazo fijo solo no balancea** (`v1_2_meta_30`: DC 38–51% y el Banco vacío en 1/3 de las partidas de 6J). La tabla por escala es imprescindible.
- **El Banco (120 Migajas) limita las mesas grandes.** Con meta 28–30 en 6J el Banco se agota antes de que alguien llegue (7% de partidas trabadas sin la regla de Banco vacío). Por eso baja la meta en 6J y existe la regla de Banco vacío, que hoy termina el 8–9% de las partidas de 5–6J.
- **Bono de Trato:** duplica los tratos (3J: 6,2 → 13,4 por partida; 4J: 11,5 → 20,0) y le saca peso a la salida (sin bono el DC sube a 40–50%). La versión en cartas (el socio roba 1) acelera mucho y le da al J1 hasta 45% en 3J: descartada.
- **Equidad por asiento:** la regla base del autor (+1 por asiento) alcanza en 5–6J (rango ≤4,3 pts) pero no en 3–4J (J1 37,8% en 3J). +2 por asiento empareja 3–4J pero sobrecompensa en 5–6J. Queda +2 / +1.
- **Dilema Negarse/Aceptar:** los bots se niegan ~2 veces de cada 3 (por partida: 0,7–0,9 negativas contra 0,3–0,5 aceptaciones). Quien va por la corona prefiere hundirse antes que pagar. Conviene validar en mesa si el «Negarse» de *te está usando* y *el grupo opina* (que dan Migajas) no es demasiado tentador.
- **6J es corta en rondas (≈5,7)**, pero en turnos totales queda parecida a 3J/4J. Está alineada con la regla de oro (las mesas grandes no se estiran). Si en mesa se siente corta, `v1_2_6j_largo` (meta 26, 4 RF sin tope) da 6,9 rondas con DC 23%.
- **Limitaciones del modelo:** los bots no hacen promesas ni alianzas, no farolean y negocian 1 carta por 1 carta o por 1–2 Migajas. La triangulación no se modela (está prohibida, así que no hace falta). Las ilustraciones y la legibilidad no se pueden simular.

## Revisión 1.3 (`v1_3_oficial`, documentada en `Migajeros_GDD_v1-2.md`)

| # | Decisión v1.3 | Parámetro / código |
|---|---------------|--------------------|
| 33 | La partida termina solo por Rey o Darse Cuenta. Si el Banco no alcanza para un pago, el faltante lo paga el jugador con más Migajas (si sos vos, el siguiente) | `banco_sin_fondos: "lider_paga"`, `banco_vacio_corona: false` |
| 34 | Negación: las cartas que entran por negarse a un «¡Amigo!» van boca abajo (sin renta, cuentan para el límite y para Darse Cuenta) | `Jugador.boca_abajo`, ops `invertir` con `boca_abajo` e `invertir_mazo` |
| 35 | Las 4 Darse Cuenta se recalibraron (tabla 6.2 del GDD) | `data/cartas_v1_3.json` |
| 36 | Recaída (El Ex que Vuelve) paga 2 menos si usás una carta de tu Inversión | `recaida_descuento: 2` |
| 37 | 5J: Migajas por asiento 0,1,2,3,5 (el 5.º arranca con 8) | `migajas_por_asiento: {"5": [0,1,2,3,5]}` |
| 38 | Efectos declarativos: 13 cartas con efecto (incluidas las 4 Darse Cuenta) se describen con operaciones en el JSON; con las 11 de Atención (solo datos), 24 de 36 definiciones no tienen código. El bot las valúa en forma genérica | `migajeros/efectos_declarativos.py` |
| 39 | Dificultad de las Conquistas = bandas de Migajas de Caprichos por turno (simulación con Conquista fija) | `data/conquistas.json` → `dificultad_medida`, `medicion` |
| 40 | Corte al líder (impuesto por turno) disponible pero no adoptado: suma una regla y el objetivo ya se cumple | `impuesto_lider`, variante `v1_3_corte_lider` |

### Hallazgos v1.3 (3000 partidas por escala)

- **DC 32,8 / 29,7 / 31,4 / 31,1%** en 3/4/5/6J; rondas 9,8 / 10,1 / 9,1 / 6,0; trabadas ≤0,2%; rango entre asientos 1,1 / 3,3 / 3,6 / 2,3 pts.
- **Banco:** el pago del líder casi no se usa (≈0,4–0,8 Migajas por partida en 5–6J), pero garantiza que nunca falte con qué pagar. Sin el final por Banco vacío no aparecen trabadas.
- **«¡Amigo!»:** con la negación boca abajo, los objetivos se niegan el 39% de las veces (v1.2: 66%). Por versión: te está usando 27%, te clavó el visto 29%, mirá las capturas 35% y el grupo opina 54%. Quien tiene la Inversión casi llena acepta (negarse le dispara la Crisis); quien va por la corona con lugar libre se niega. Los atacantes eligen objetivos que van a aceptar, y eso baja la tasa de las versiones chicas.
- **Bot:** se corrigió una heurística. Bajarle Migajas a quien busca salir ahora cuenta como ayudarlo, no como dañarlo.
- **Conquistas:** la dificultad medida contradice la impresa. Love Bomber (2 → 5) y Reina del Visto (2 → 4) son las más duras; Inalcanzable (5 → 3) y Casi Algo (4 → 2) son de las más fáciles. El Ex que Vuelve era muy fácil (92% Rey en ~5 rondas) y con Recaída −2 queda en 78% Rey y 7,7 rondas: sigue siendo la más fácil y es la que usa el manual.
- **Pendiente para mesa real:** el DC por Conquista va de 17% (Inalcanzable) a 52% (Nada Serio). El 30/70 se cumple en promedio. Si se quiere parejo por Conquista, el próximo paso sería un ajuste por Manía.
