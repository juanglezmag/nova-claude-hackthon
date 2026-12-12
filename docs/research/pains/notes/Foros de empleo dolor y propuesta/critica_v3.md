# Crítica de propuesta_v3 (12 dic 2026)

Papel: validador en contra, ronda 3. Comprobado contra las notas de esta carpeta, `docs/challenge.md`, `docs/nova-mcp.md`, `docs/agent-protocol.md`, `kit_hackathon_networking/LEEME.md`, el kit (`respuestas.json`, `relaciones.json`) y la web (páginas de Nova y de 4YFN abiertas hoy). Scripts de la v3 (k1-k3) reejecutados con `python3 -I`; recuento propio en `/private/tmp/claude-501/s/202865365645/scratchpad/crit3/a.py`. Kit simulado: sirve para descubrir, no para validar.

| Resultado | Recuento |
|---|---|
| FATAL | 1 |
| GRAVE | 5 |
| MENOR | 7 |
| Veredicto | No está lista. Arreglo: replanteo corto (invertir cliente y socio), no parche |

La objeción central en una frase: la v3 cambia de cliente porque Nova está en la sala, y el dolor de Nova que justifica el cambio no existe en las fuentes citadas. La cita principal ("Our engagement metrics plummeted") habla de la migración de un grupo de Facebook a la primera plataforma propia de Nova, no de parejas ni cenas; el único dato de no-shows de Gravity es de su beta, y Nova dice que lo arregló con valoraciones; y la página de activación de Nova promete hoy exactamente lo que la v3 le vende: "Every introduction is intentional, relevant, and designed to save you time... No cold outreach, no guesswork".

## 1. La premisa y el giro a Nova

### ¿Es correcto el veredicto sobre la premisa?

No. La v3 dice que la premisa "no se sostiene" por tres motivos: no hay voz de organizador, nada prueba que un brief suba la asistencia y GSMA, RX y South Summit no son alcanzables este fin de semana. Los dos primeros valen igual para Nova (cliente_con_nombre §2, Gaps: "No public Nova statement specifically about running events at scale being painful"; dolor_premium §4 no distingue organizadores). El tercero, la alcanzabilidad, no es un criterio del reto: la rúbrica pide "a clear problem and user, who pays and why, and why now" (challenge.md), no un cliente con el que hablar el sábado. Con ese filtro se descarta el mercado con mejor evidencia de dolor de primera mano (Numminen rechaza el 80-90% y dice "It's a tedious process", IBTM pone precio a cada cita perdida, El Español sobre South Summit, R104 P13) y se elige el de peor evidencia.

Hay además un dato que la v3 no usa y que refuerza la premisa: el pase de inversor de 4YFN (1.099 € IVA incluido, "curated founder meetings", página oficial sin año, [4YFN Investor Pass](https://www.4yfn.com/passes/investor-pass)) lo paga el lado escaso. Es decir, existe un comprador que paga por precisamente el triaje que la v3 dice ofrecer al "miembro escaso".

### ¿Responde al feedback ("dolor real, cliente real con nombre")?

No lo responde, lo sustituye. El feedback trata del negocio de las entradas premium con lista curada y calendario de 9 a 5. Nova no vende eso: una sola tarifa, "Access", 79 € de pago único, sin nivel premium ([Nova pricing](https://novatalent.com/pricing), leído hoy). La v3 lo admite a medias ("las agendas premium de ferias pasan a segundo mercado") pero sigue presentándolo como respuesta a la tesis del equipo. El propio cliente_con_nombre §4 avisaba de que nombrar a Karumi o Prosper "would read as flattering the jury without evidence"; el mismo razonamiento aplica a Nova si no hay un dato de dolor [SPECULATION sobre cómo lo lea el jurado].

### ¿El dolor de Nova está evidenciado o inferido?

Inferido, y con una cita mal usada.

| Afirmación de la v3 | Fuente leída hoy | ¿La sostiene? |
|---|---|---|
| "Our engagement metrics plummeted" como prueba de encuentros que no se celebran | [Talent First, 8 mar 2024](https://talentfirst.substack.com/p/how-to-build-engagement-a-series): "when we forced the migration of the first hundreds of members from a Facebook Group... to our first MVP of a proprietary community platform... Our engagement metrics plummeted". Gravity aparece una vez como lo que los miembros "loved". No hay no-shows ni reuniones | No. Es un problema histórico de migración de plataforma |
| No-shows en Gravity | [Blog de Nova, actualizado 23 nov 2022](https://www.novatalent.com/blog/how-to-create-connections-to-grow-personally-and-professionally): "In order to avoid the repeated and uncontrollable no-shows of the beta version, you can rate your match after each call" | En contra: el problema era de la beta y Nova lo presenta como resuelto |
| Pausa tras 3 no-shows | No localizado (Medium devuelve 403) | La v3 ya lo marca como no verificado: bien |
| Gravity empareja y Nova "propone parejas" a mano | [Nova activate](https://www.novatalent.com/activate): "Gravity, our AI-powered matching tool"; "Every introduction is intentional, relevant, and designed to save you time"; "No cold outreach, no guesswork" | Nova ya dice tener emparejamiento con IA y presentaciones con sentido |
| Nova Experience como sitio donde se usaría el brief | [Talent First, 11 oct 2024](https://talentfirst.substack.com/p/ai-will-never-be-able-to-network): "a 3-day event where our members meet each other, outside of space and time, on a chosen island"; 37 seleccionados al año | No: es un retiro de 37 personas juntas tres días, sin agenda de citas que preparar |
| Kit "con los problemas de los miembros de Nova" | LEEME: "respuestas simuladas a partir de esa trayectoria y de los problemas de networking que vemos en Nova" | Parcial: son problemas que Nova ve, no miembros de Nova; 14 de 200 mencionan Nova |

## 2. Respuestas de la v3, una a una

| # | Respuesta | Veredicto | Objeción más fuerte |
|---|---|---|---|
| 0 | La premisa no se sostiene; giro a Nova | No se sostiene | Usa la alcanzabilidad como criterio de verdad y elige el cliente con menos evidencia (sección 1) |
| 1 | Dolor exacto: parejas de Gravity y cenas que no se celebran o no llevan a nada | No se sostiene | Cita mal atribuida; dato de no-shows de 2022 y declarado resuelto; sin métrica pública (lo admite: "Hueco") |
| 2 | Cliente: Nova firma y paga | Débil | Ramón como Rodrigáñez sin comprobar (bien marcado). Nova Experience no es un usuario diario posible. "Socio de diseño" es honesto, pero entonces el pagador no existe aún |
| 3 | Cómo se resuelve: entre la propuesta de Nova y el encuentro | Débil | Encaje técnico correcto, pero Gravity ya es "AI-powered" y Nova Recruiter es "agentic": la capa que se vende es la que Nova ya dice construir. ¿Por qué no la hace Nova en un sprint? |
| 4 | x10: no hay evidencia; piloto A/B | Se sostiene como honestidad, débil como argumento | Decir "no hay x10" es correcto; queda una métrica de piloto sin línea base de Nova. El x10 plausible (triaje del lado escaso) es el del inversor de 4YFN, no el de Nova |
| 5 | Quién paga: Nova, sin cifra | No se sostiene | Gravity va incluido 3 meses en un pago único de 79 €: mejorar Gravity no mueve ingresos visibles de Nova. No consta que las cenas C-level se cobren (la página no las lista dentro de la cuota). El 10 de 12 es intención individual mensual: otro pagador |
| 6 | Por qué cada lado | Débil | El lado escaso (R023) "Solo si lo paga mi empresa" en P18 y P19 No; el "lado que pide" son 12 de 200 que levantan inversión |
| 7 | Propuesta de valor | Débil | "Cada cena con los deberes hechos" es buena frase, pero dirigida al cofundador cuyo producto promete ya "no guesswork" |
| 8 | Por qué ahora | Se sostiene en parte | 91 de 200 con mensajes de IA "a menudo" o "casi todos" (17 + 74) reproduce. Nova MCP del 11 dic es un hito del equipo, no del mercado |
| 9 | Uso del kit en la demo | Débil | Ver sección 3 |

### Comprobación de citas (10)

| Afirmación | Comprobado | Resultado |
|---|---|---|
| IBTM: 100 € por cita perdida, 1.000 € si 10+ no-shows | programas_premium §3, T&C de IBTM | Correcto. Son multas al comprador alojado, no al que paga stand |
| "Our engagement metrics plummeted" | Web, leído hoy | Mal usado: migración desde Facebook |
| Nova Experience 37 de más de 1.000 | Web, leído hoy | Cifra correcta; es un retiro de 3 días, no un programa de citas |
| 4YFN 1.099 € con "curated founder meetings" | Web oficial y agregador | Correcto en precio; la página oficial no dice el año; lo paga el inversor, el lado escaso |
| "the appointments are processed within 5 minutes..." | programas_premium §3 | Cita de 2016 a través de un vendedor (Converve). Usable con fecha |
| Slush 80-90% y 25% de 16 | dolor_premium §1 | Correcto; es un solo inversor, "a few investor events" |
| El Español, 4 jun 2026 | dolor_premium §5 | Correcto según la nota |
| Aceptación 15-20% / ~40% | cliente_con_nombre §3, Brella | Correcto y bien marcado [VENDOR] |
| Nova MCP: 16 s, cortes a 30 s, "E*** O.", `totalResults` | nova-mcp.md | Correcto |
| Cristian, charla sábado 15:30 | challenge.md | Correcto |
| Kit con "problemas de los miembros de Nova" | LEEME | Exagerado: "problemas de networking que vemos en Nova"; no son miembros |

### Recuentos del kit recalculados

| Afirmación | Recalculado | ¿Se sostiene? |
|---|---|---|
| 35 de 200 se quejan de que les venden (k2) | El regex da 35. Leídos uno a uno (un solo lector): unos 21 se quejan de vendedores en sus espacios (R011, R023, R026, R030, R038, R041, R043, R048, R052, R053, R060, R083, R094, R121, R122, R139, R143, R155, R159, R176, R193), 3 dudosos (R031, R042, R065) y 11 dicen lo contrario, que no saben venderse o que les toman por vendedores (R025, R066, R082, R085, R100, R152, R153, R160, R161, R169, R198). La queja es sobre grupos y eventos llenos de proveedores de cursos y seguros, no sobre reuniones 1:1 premium. Solo 4 de los 21 son C-level | Inflado en un tercio y fuera del dolor que se vende |
| 10 de 12 que levantan inversión pagarían (k1) | Reproduce: 2 más de 30 €/mes, 4 entre 10 y 30, 4 hasta 10, 2 No | Correcto, pero es pago individual mensual simulado; la v3 dice que paga Nova |
| 13 de 200 ofrecen "Invertir o asesorar"; R038 único rol de inversión | Reproduce 13. R038 es asociado de inversiones "buscando cambio", no invierte | Correcto |
| 91 de 200 mensajes de IA | 17 + 74 = 91 | Correcto |
| R122 P12 y P17 | "Pierdo muchas horas en reuniones que no van a ningún sitio"; "que me ahorre cafés inútiles"; P18 10-30 €/mes | Literal |
| R176 P12 | "todo el mundo quiere un café 'para explorar' y luego nada" | Literal |
| R023 P24 y P25 | "Más de 50"; "En frío casi nunca contesto, salvo que sea alguien de ML que se ha currado el mensaje" | Recortado: la segunda mitad dice que un mensaje bien preparado sí le llega, sin agente |
| R104 | P13: "una agencia de exportación que te prometía agendas en ferias. Tres reuniones y ninguna venta. Lo que más me ha servido es que otra bodega me pase un contacto." | Literal, pero es una agencia, no un programa de organizador, y su solución es un contacto cálido |
| Población del escenario "cena C-level" | 10 de 200 son C-level (R016, R017, R018, R022, R023, R045, R120, R122, R143, R176); 14 fundadores; 12 levantan inversión; 9 reciben más de 50 mensajes | La demo usa unos 6 ids de 200 |

## 3. La demo, el kit y "por qué agentes"

Uso honesto del kit: a medias. Decir en voz alta que es una lista simulada está bien. Pero "Una sola población: miembros de Nova en un programa de Nova" (tabla de lecciones) no es lo que dice el LEEME, y el escenario elegido (cena C-level) recorta el kit a unas 10 personas. El criterio del 50% pide "real use of the data"; una cena de 6 a 10 ids se parece a un caso preparado, no a un uso de los 200 [SPECULATION sobre cómo lo puntúe el jurado]. Un afterwork de Nova en Madrid (48 de 200 viven allí) usaría el kit entero con la misma maquinaria.

Profundidad técnica: se conserva en el código (conversación agente a agente, juez, mediador con niveles, doble sí, tope), pero lo visible se encoge a "brief + un no". El nivel "preguntar", que es lo único que un formulario no hace, deja de ser titular por decisión de la propia v3.

El "no" en directo, R122 con R023, no demuestra agentes. El motivo (R122 busca un CTO que se mude a Málaga con equity; R023 es CTO empleado en Madrid que busca pares y contrata) está en campos públicos: ciudad, P01, P10, P11. Un filtro lo decide sin conversación. Y hay un riesgo de demo: R023 marca en P22 "Invertir o asesorar a startups" y "Presentar a gente de mi red", y R122 busca inversores; un juez honesto puede decir "sí, como asesor o para una presentación", y la v3 ya ha escrito que "debe decir no". Guionizar el veredicto de un modelo es lo que la propia v3 prohíbe para el "sí".

"Por qué agentes": tercera ronda con la ablación definida y sin hacer (v1 G7, v2 G4, v3 riesgo 2). La definición es mejor (20 parejas, lector ciego, salida honesta), pero el sábado por la tarde sigue siendo una promesa, y con 20 parejas y un lector solo distingue diferencias grandes.

## 4. Adornos a cortar y preguntas sin respuesta

Cortar:
- "Our engagement metrics plummeted" como dolor de Gravity: es de la migración desde Facebook.
- Nova Experience como "usuario diario": es un retiro de 3 días.
- "Una sola población: miembros de Nova": el kit no son miembros.
- "35 de 200 se quejan de que les venden": decir "unos 21, sobre grupos llenos de proveedores".
- "es el x10 visible" sobre el "no" R122-R023: lo resuelve un filtro.
- "Segundo mercado" para 4YFN con R104 o R095 como "el lado que paga": en 4YFN paga el inversor.

Tres preguntas que la v3 no contesta hoy:
1. (Ramón o Cristian) "Gravity ya es AI-powered y nuestra web dice que cada presentación es intencional y relevante. ¿Qué dato tenéis de que nuestras parejas o nuestras cenas fallen? El post que citáis es de cuando salimos de Facebook."
2. (Nova) "Gravity va incluido tres meses en 79 € de pago único. ¿Cuánto ganamos nosotros si sube vuestra métrica, y cuánto nos cobraríais?"
3. (Javier o Eduardo) "Quitad el agente: fichas públicas y una llamada a Claude. ¿En cuántas de vuestras parejas cambia la decisión? ¿Y por qué el 'no' de R122 con R023 no lo saca un filtro por ciudad?"

## 5. Clasificación

### FATAL

F1. El dolor del cliente nombrado no está evidenciado y la cita principal está mal usada. Nova presenta los no-shows como resueltos desde la beta (2022) y promete hoy presentaciones "intentional, relevant"; el pitch le dice a su cofundador que su producto falla sin un dato. Si Nova contesta "nuestra asistencia está bien", no queda dolor ni cliente.
Pregunta: "En los últimos tres meses, ¿qué porcentaje de parejas de Gravity se celebró, cuántas tuvieron una segunda conversación, cuántas plazas de cenas C-level quedaron vacías o sin seguimiento, y Nova lo considera un problema por el que pagaría o dedicaría equipo?" A Cristian o Ramón, hoy.

### GRAVE

G1. No responde al feedback del equipo. Nova no vende entradas premium; el criterio para elegirla es la alcanzabilidad, que no está en la rúbrica.
Pregunta: "¿Qué organizador español con programa de reuniones curadas de pago (4YFN, IBTM, South Summit) publica o comparte aceptación o asistencia de esas reuniones, y quién del equipo, de Nova o del jurado tiene contacto con GSMA, Mobile World Capital o South Summit?"

G2. No hay pagador con dinero en juego. Gravity incluido 3 meses en un pago único; cenas sin precio público; el 10 de 12 es otro pagador.
Pregunta: "¿Cobra Nova las cenas C-level o el patrocinio por empresa, cuánto ingresa por membresía patrocinada y qué presupuesto tiene para herramientas de eventos?"

G3. "Por qué agentes" sigue sin probar, y el "no" estrella lo resuelve un filtro (y podría salir "sí" por P22 de R023).
Pregunta: "En 20 parejas del kit, ¿en cuántas cambia la decisión entre (a) ficha pública con una llamada, (b) filtro por ciudad, P10 y P11, y (c) conversación con nivel 'preguntar', y prefiere un lector ciego el brief de (c)?" Hacerlo antes del domingo a las 12:00.

G4. Nova puede construirlo ella misma. Gravity "AI-powered" y Nova Recruiter "agentic" ya existen; un socio de diseño que es a la vez quien juzga y quien podría copiarlo.
Pregunta: "¿Qué ve hoy un miembro cuando Gravity le presenta a alguien (motivo, pregunta, contexto) y qué tiene Nova en su hoja de ruta para Gravity?" Mirar con una cuenta de miembro del equipo y preguntarlo tras la charla.

G5. El escenario de la demo usa unos 6 a 10 ids de 200 y sobreclama la población ("miembros de Nova").
Pregunta: "¿Cuántas parejas candidatas salen del kit con el escenario elegido frente a un afterwork de Madrid (48 de 200), y cuántas producen un 'sí' que no esté guionizado?"

### MENOR

- M1. 35 de 200 inflado: unos 21, y la queja es sobre grupos de proveedores, no reuniones premium.
- M2. Nova Experience es un retiro de 3 días, no un programa de citas.
- M3. 4YFN: el pase de 1.099 € lo paga el inversor; la alternativa pone a R104 o R095 como pagadores. Año del precio no visible en la página oficial.
- M4. R104 culpa a una agencia, no a un organizador, y su solución es un contacto cálido.
- M5. R023 P25 recortado: contesta en frío a un mensaje de ML bien preparado.
- M6. Panel del organizador vacío en la demo (ya señalado en critica_v1 M7; sigue).
- M7. "Por qué ahora" mezcla un hito del equipo (Nova MCP) con razones de mercado.

## 6. Supuesto más débil, mejor argumento en contra y alternativa

Supuesto más débil: que a Nova le falla lo que pasa entre emparejar y quedar. Si es falso, no hay cliente. Comprobarlo: la pregunta de F1, hoy, a Nova.

Mejor argumento en contra: la v3 elige al cliente por estar en la sala, no por su dolor. La única cita de dolor de Nova es de una migración de plataforma, el dato de no-shows es de una beta que Nova da por arreglada y la web de Nova promete ya presentaciones con sentido y sin conjeturas. Nova no ingresa nada recurrente por Gravity, así que tampoco hay quien pague. Y lo que queda como prueba en la demo, un "no" que decide un filtro por ciudad, no enseña agentes.

Alternativa infravalorada: invertir los papeles. Cliente que paga: el organizador con reuniones curadas de pago, empezando por 4YFN, donde el inversor paga 1.099 € por "curated founder meetings" y el dolor de triaje tiene voz de primera mano (Numminen). Nova como socio de diseño y canal: sus cenas y afterworks como piloto de bajo coste y su MCP para traer gente de fuera. Se descartó por "no alcanzable este fin de semana", que no es un criterio del jurado. Contra: sin voz de organizador, sin contacto en GSMA y con pocos inversores en el kit (13 de 200 ofrecen invertir o asesorar); el lado escaso de la demo habría que construirlo con esos 13 y R023.

Evidencia barata que resolvería la duda: tras la charla de Cristian, dos preguntas a Nova: (1) la de F1; (2) "si mañana un organizador como 4YFN quisiera probar esto, ¿nos dejaríais pilotar en una cena vuestra de enero y presentaros como socio de diseño?". Si Nova da un número malo de asistencia o seguimiento, la v3 aguanta con Nova como cliente. Si no, se pasa a la alternativa sin tocar el código.

## 7. Veredicto

No está lista: 1 FATAL y 5 GRAVE. El arreglo no es un parche de redacción: hay que cambiar quién es el cliente y qué prueba la demo. Pero es un replanteo corto, porque la maquinaria construida sirve igual: (1) preguntar hoy a Nova por F1 y G2; (2) según la respuesta, Nova como cliente con dato o 4YFN como cliente y Nova como socio de piloto; (3) hacer la ablación de G3 esta noche y cambiar el "no" estrella por uno que solo salga con el nivel "preguntar"; (4) ampliar el escenario a un evento que use el kit entero.

Fuentes web usadas en esta ronda:
- [Talent First, How to Build Engagement (2/3), 8 mar 2024](https://talentfirst.substack.com/p/how-to-build-engagement-a-series)
- [Talent First, AI will never be able to network, 11 oct 2024](https://talentfirst.substack.com/p/ai-will-never-be-able-to-network)
- [Nova pricing](https://novatalent.com/pricing)
- [Nova activate](https://www.novatalent.com/activate)
- [Nova blog, How to create connections (actualizado 23 nov 2022)](https://www.novatalent.com/blog/how-to-create-connections-to-grow-personally-and-professionally)
- [4YFN Investor Pass](https://www.4yfn.com/passes/investor-pass)
- [hub.causo.ai, 4YFN](https://hub.causo.ai/events/4yfn)
