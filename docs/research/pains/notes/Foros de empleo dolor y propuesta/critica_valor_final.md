# Crítica de valor de propuesta_final (12 dic 2026)

Papel: abogado en contra, sin interés en el resultado. Pregunta: ¿entrega la propuesta valor real a alguien? Comprobado contra `propuesta_final.md`, `decisiones_reunion.md`, `critica_v5.md`, `docs/challenge.md`, `docs/nova-mcp.md`, `eval/README.md`, el código (`backend/app/platform/intros.py`, `backend/app/people/meeting.py`) y el kit (`respuestas.json`, `relaciones.json`, `historial_laboral.json`, `empresas.json`). Guiones reejecutables: `python3 -I /private/tmp/claude-501/s/202865365645/scratchpad/loop9/v1.py <kit/json>` (y v2, v3, v4). Kit simulado: encuentra casos, no valida. La página publicada en inglés no se pudo abrir (devuelve solo "Claude Artifact"); todo se apoya en el markdown, y cualquier diferencia entre ambos queda sin comprobar.

| Resultado | Recuento |
|---|---|
| FATAL | 1 (la reunión de la demo no sirve a ninguno de los dos lados; se arregla con un cambio de pareja) |
| GRAVE | 5 |
| MENOR | 6 |
| Veredicto | El mecanismo es bueno; el valor que enseña no. La demo prueba que dos agentes acuerdan una reunión que, según el propio kit, ni la candidata ni el stand han pedido. Con un cambio pequeño (sección 6) pasa a enseñar valor real |

La objeción central en una frase: los seis sénior del embudo piden hablar con gente de dentro o que ya hizo el cambio (5 de 6 en P11; 0 de 6 piden recruiters), y la propuesta les vende reuniones con stands de selección; la pareja estrella, R141 x R198, no coincide ni en sector, ni en ciudad, ni en objetivo.

## 1. Qué recibe cada actor que hoy no tenga gratis

| Actor | Qué recibe | Alternativa gratis hoy | Valor real (0-5) | Evidencia |
|---|---|---|---|---|
| Candidata R141 | Hasta 4 reuniones con stands, sin decir ella que busca; sueldo comprobado sin revelarlo | Acercarse al stand; LinkedIn; su excompañera de farma, que "me ha ayudado muchísimo" (P13) | 1 | Lo que pide es otra cosa: P11 "ingenieros de procesos que hayan pasado de petroquímica a farma o alimentación"; P17 "gente que haya hecho exactamente el cambio que quiero hacer y me ayudara a pedirles 20 minutos". Sus empresas objetivo (P26) son Farmavía, Grupo Nutralia y Fliramar (hidrógeno, Tarragona). R198 coloca técnicos en pymes industriales de Madrid. Además, estar en la zona de empleo ya delata que buscas (la propia propuesta lo lista como riesgo) |
| Stand R198 | Candidatos sénior con doble sí, disponibilidad y encaje de sueldo antes del evento | Teléfono y referencias de colocados (P13: "lo que funciona es el teléfono y pedir referencias"); app del evento | 2 | Su dolor es real (P12 "veinte mensajes iguales a la semana") pero su petición es de red: P17 "que me lleve a los técnicos sin LinkedIn a través de quien sí los conoce". Lo que la hace contestar (P25 "qué busca y desde cuándo está disponible, sin rodeos") la propuesta lo sella o lo condiciona. No paga stand en ningún sitio del kit: autónoma con dos clientes |
| Organizador | Reuniones medibles y reventa a stands | Brella, b2match, Swapcard ya agendan reuniones y dan estadísticas de aceptación (Brella 15-20% [VENDOR]) | 1-2 | Ningún organizador consultado. La diferencia (revelación condicionada, guarda de edad) no es algo que el organizador haya pedido; el dolor "no demuestra retorno" sale de que el MWC no publica aceptadas, que es ausencia de dato, no prueba de dolor |
| Nova | "MCP de solo lectura, canal", sin pago | Nova Recruiter ya vende a recruiters "search, find and connect with top talent" (`docs/nova-mcp.md`, cita de su web en `nichos_eventos_espana.md`) | 1 | Nova no aparece en ninguno de los 5 pasos de la demo, aunque `search_nova` funciona en staging. Para Nova esto es o una función de su producto o un competidor por el mismo comprador [SPECULATION] |
| Jurado | Mecanismo técnico serio: comprobación sellada, revelación condicionada, juez con guarda de edad | Nada equivalente en otros equipos [SPECULATION] | 3 técnico, 2 negocio | MVP al 67% según `decisiones_reunion.md`; doble sí sin destino (el código ya tiene `suggest_meeting` en `people/meeting.py` pero el plan dice que nadie lo llama); `eval/README.md`: "Status: not run yet (no key)" |

## 2. ¿El dolor es real y lo sienten las personas de la demo?

Real en el kit, sí; de la persona de la demo, solo en parte; y el remedio que pide la gente es otro.

- La frase de la sección 1 ("no sabe decir que busca sin parecer desesperada") es de R135, no de R141. R135 P12: "si sacas el tema parece que vas desesperada". R141 P12 dice otra cosa: "Que en Tarragona todo es el polígono. Y que hacer networking a mi edad me da un poco de vergüenza, como si estuviera empezando". Su dolor es una red monocultivo (P08: "todo petroquímica. Si quieres conocer gente de farma o alimentación tienes que irte a Barcelona") y un hueco de conocimiento (P09: "en las entrevistas me preguntan por GMP y no tengo ni idea"). No es miedo a exponerse: P02 lo cuenta abiertamente.
- La discreción sí existe en el kit: R071 P17 "con discreción" (conflicto de intereses con licitadores), R135 P17 "sin que parezca que voy a por su puesto", y en el propio reto: "Changing jobs without my company finding out" (`docs/challenge.md`). Esto juega a favor de la propuesta.
- Pero lo que piden los seis (v3.py, v4.py): P11 de 5 de 6 pide gente de dentro o que ya hizo el salto (R071 "mujeres ingenieras que hayan pasado de lo público a lo privado", R135 "gente que haya dado el salto", R141, R171 "mujeres que hayan hecho este cambio después de los 50", R179 "que me cuente qué buscan"). 0 de 6 piden recruiters o headhunters. P10: 4 de 6 eligen "Preparar entrevistas con alguien de dentro". El dolor está reconstruido hacia el comprador (stand) y no hacia lo que la persona dice querer.
- Lado stand: R198 P09 y P12 son literales. Pero de 32 contratadores solo 3 son gran empresa (250+), 8 autónomos y 12 pequeñas (v4.py); el tipo de empresa que compra stand en BIEMH o Talent Arena casi no está en el kit [SPECULATION sobre quién compra stands].

## 3. ¿La conversación entre agentes produce algo pagable o es decoración?

El producto que se paga es la reunión con doble sí. La conversación solo vale si cambia esa decisión respecto a una llamada sobre las dos fichas más el formulario del evento. En la pareja de la demo no la cambia:

- Lo que la conversación revela con condición ("la oficina ha perdido proyectos") no le importa a R198; lo que a R198 le importa (disponibilidad, P25) la propuesta lo sella. El efecto neto del diseño en esta pareja es esconder lo que el stand pide y revelar lo que no pide.
- La pregunta "¿buscas candidatos o clientes?" es buena, pero la respuesta honesta de R198 sería "clientes, y candidatos técnicos para Madrid". El resultado correcto sería "no hay reunión", y la demo enseña lo contrario.
- `comprobar_sellado` ("encaja/no encaja" de sueldo) ahorra una reunión inútil, pero un recruiter pregunta el sueldo en el primer minuto; vale poco salvo en candidatos que no lo dirían en voz alta.
- Sin la ablación ejecutada, nada distingue hoy la conversación de una llamada única. La frase "hemos medido X" no se puede decir.

Dónde sí sería pagable: cuando la revelación condicionada desbloquea una reunión que el stand habría descartado leyendo la ficha. El caso exacto está en el kit: R141 no tiene GMP. Leyendo su ficha, una farmacéutica la descarta; si su agente solo revela "no tengo GMP, he hecho un curso" después de que el stand diga que forma en GMP o que busca procesos de refino para hidrógeno, la reunión ocurre. Eso es un cambio de decisión, y es lo que un stand con vacantes difíciles pagaría.

## 4. Coherencia con el reto y con Nova

- Encaja en el enunciado: entre los focos sugeridos están "New types of events with AI", "Agents that connect, advise or manage" y "Different ways of finding jobs" (`docs/challenge.md`). No es FATAL.
- Pero los problemas que puso el organizador son de red, no de selección: "I don't know what to say or who to write to without being a pest" (ingeniero de procesos, Vigo; R127 P12 casi literal: "sin quedar como un pesado"); "In architecture there are no job postings, there's knowing someone". Un producto donde paga el recruiter por reunión se lee como embudo de selección, terreno que Nova ya cubre con Nova Recruiter [SPECULATION sobre cómo lo leerá el jurado].
- La demo no toca el MCP de Nova, que el equipo ya tiene funcionando. Dos de los cuatro jurados son de Nova y el criterio de MVP pide "real use of the data".
- El propio dato de "por qué ahora" (LHH: 30% se recoloca por red) apoya presentaciones a gente de dentro más que reuniones con stands.

## 5. Errores, exageraciones e incoherencias

- Persona con la cita de otra (R135 atribuida en espíritu a R141), ver sección 2.
- Pilotos sin la persona: BIEMH es máquina-herramienta en Bilbao y la edición nombrada (2-6 mar 2026) ya pasó; la siguiente es 2028 (bienal). Talent Arena es talento tecnológico junto al MWC. Ninguno es el evento de una ingeniera química de Tarragona, cuyos eventos reales están en P07: "La asociación empresarial química de Tarragona organiza jornadas [...] También el colegio de químicos".
- Cifras que se contradicen en la misma línea: "31 o 26 empresas", "1-3 o 1-4 mar 2027, la página se contradice". En una diapositiva restan credibilidad.
- Precio contra el propio stand: 100 € por reunión frente a R198 P18 "Sí, entre 10 y 30 €/mes". De 32 contratadores, 29 dicen No, "solo si paga mi empresa" o como mucho 30 €/mes; 3 más de 30 €/mes (v4.py). Matiz justo: P18 pregunta por una herramienta de networking, no por un servicio de selección, que se paga mucho más por colocación.
- Conflicto de interés: se cobra por reunión aceptada y quien decide el encaje es nuestro juez. "Lo frenan el tope de 4 y el juez": el tope es por persona, no por stand, y el juez es parte interesada.
- "Hasta 4 reuniones" no aparece en la demo, que enseña una.
- MWC "15.499 peticiones para 105.000 asistentes, sin aceptadas" se presenta como dolor del organizador; es un dato que falta, no un dolor observado.

## 6. Objeciones clasificadas

FATAL
- F1. La reunión que la demo presenta como valor no sirve a ninguno de los dos lados. R141 quiere farma, alimentación o hidrógeno, cerca de Tarragona, y gente que haya hecho el cambio (P11, P17, P26). R198 busca clientes en pymes de Madrid y técnicos para ellas (P11, P26: Vorroto, metal, Madrid; Trazalia; Aerovant). No tienen lazo (v1.py: el único lazo de R141 es R122, un CEO de restauración en Málaga). Un jurado de Nova que abra el kit ve un doble sí que nadie pidió. Se arregla con el cambio mínimo de abajo.

GRAVE
- G1. El remedio no es el que pide la persona: 5 de 6 piden gente de dentro o que ya cambió; 0 de 6 piden recruiters.
- G2. Los pilotos nombrados no contienen a la persona ni al stand de la demo (BIEMH, Talent Arena frente a jornadas químicas de Tarragona; R198 no paga stands).
- G3. El precio no tiene apoyo y lo contradice el propio stand (10-30 €/mes frente a 100 €/reunión). El primer pagador sigue sin nombre.
- G4. En la pareja de la demo, la conversación esconde lo que el stand pide (disponibilidad) y no cambia ninguna decisión; la ablación no se ha ejecutado.
- G5. Nova queda fuera de la demo y del dinero, con un modelo que compite por el comprador de Nova Recruiter.

MENOR
- M1. Cita de R135 en la frase de la persona.
- M2. Cifras contradictorias en la diapositiva (31/26; 1-3/1-4 mar).
- M3. MWC como dolor del organizador.
- M4. Conflicto de interés del juez con el cobro por aceptación.
- M5. "Hasta 4 reuniones" sin enseñar.
- M6. LHH apoya más la alternativa que la propuesta.

## 7. El cambio más pequeño que más valor añade, y una alternativa

Cambio mínimo: sustituir el stand de la demo R198 por el stand de Fliramar (E623: hidrógeno verde, pyme, Tarragona, en la P26 de R141), y hacer que la revelación condicionada trabaje sobre el hueco de GMP y de sector. Guion: el agente del stand dice que busca ingeniería de procesos para su planta y que forma en lo específico; solo entonces el agente de R141 revela "20 años en refino, sin GMP, curso hecho, la oficina ha perdido proyectos (confidencial)"; `comprobar_sellado` da "encaja"; doble sí con hora y mesa. Además, la reunión trae un segundo hueco que pide la persona: "y un ingeniero del equipo que vino de petroquímica, 15 minutos" (su P17).
- Por qué es el que más suma: arregla sector, ciudad y objetivo de golpe; la conversación cambia una decisión que la ficha sola habría tomado al revés (descartar por falta de GMP); el stand es una empresa contratante de verdad, el comprador del modelo. Coste: una ficha de stand nueva y el guion, sin tocar contratos.
- Contrapartidas: Fliramar es una empresa inventada sin voz en la encuesta, así que se pierden las citas literales de R198 y baja algo la "real use of the data"; hay que decirlo ("empresa del kit, ficha del stand escrita por nosotros"). R198 puede quedarse como segundo stand que el juez rechaza ("busca clientes en Madrid"), lo que de paso enseña un "no" con motivo.

Alternativa: primer piloto en la Nova House, con Nova como organizador que paga y las empresas de Nova Recruiter como stands; la candidata ve reuniones con gente de dentro y los stands pagan por las de contratación. A favor: el primer cheque está en la sala mañana, la demo usa `search_nova` y deja de competir con Nova. En contra: los miembros de Nova probablemente no son sénior industriales de 45+ [SPECULATION], así que la persona R141 encaja peor, y depende de que Ramón y Cristian lo quieran.

## 8. Formato de entrega

- Supuesto más débil: que lo que el sénior en transición quiere de un evento es una reunión con un stand de selección. Comprobación: P11 y P10 de los 6 (v3.py): 5 de 6 piden gente de dentro, 0 de 6 recruiters.
- Mejor argumento en contra: la demo acaba en un doble sí entre una ingeniera química de Tarragona que quiere entrar en farma o hidrógeno y una recruiter de Madrid que busca clientes en pymes de metal; el kit dice que esa reunión no le sirve a ninguna. El diseño sella justo lo que la recruiter dice que la hace contestar (disponibilidad), y cobra 100 € por reunión a quien declara pagar 10-30 € al mes. La conversación entre agentes es técnicamente buena, pero hoy no se ha medido (`eval/README.md`: "not run yet") y en esta pareja no cambia ninguna decisión. El riesgo no es que el jurado no entienda el mecanismo, sino que lo entienda y pregunte "¿y a quién le sirve esta reunión?".
- Alternativa infravalorada: la Nova House como primer organizador (ya estaba en `nichos_eventos_espana.md` como piloto más rápido) se descartó sin probarlo, aunque es el único organizador con quien se habla mañana.
- Evidencia barata: (1) preguntar a 2-3 asistentes de 40 o más del hackathon "¿qué reunión de 20 minutos querrías en un evento: con quien contrata o con quien ya hizo tu cambio?"; (2) ejecutar la pareja R141 x Fliramar y R141 x R198 con el mismo arnés y comprobar que el juez acepta la primera y rechaza la segunda; (3) preguntar a Ramón y Cristian si Nova pagaría por esto en un evento de la Nova House.
