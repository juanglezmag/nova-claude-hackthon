# Crítica de propuesta_v2 (12 dic 2026)

Papel: validador en contra, ronda 2. Comprobado contra las notas de esta carpeta, `docs/challenge.md`, el kit (`respuestas.json`, `relaciones.json`, `historial_laboral.json`) y la web. Recuentos propios con `python3 -I` en `/private/tmp/claude-501/s/202865365645/scratchpad/crit2/` (v.py, w.py, x.py, y.py); los scripts c1 a c6 de la v2 se han vuelto a ejecutar (necesitan la ruta del kit como argumento). Datos del kit simulados: sirven para descubrir problemas, no para validar.

| Resultado | Recuento |
|---|---|
| FATAL | 0 |
| GRAVE | 7 |
| MENOR | 7 |
| Veredicto | No está lista |

La objeción central en una frase: el producto se demuestra con personas que no lo piden ni lo pagarían, y falla con la persona que sí lo pide, lo pagaría y además es la del propio reto. R073 (caso estrella) no pide presentaciones en P17, dice No en P18 y su persona de dentro, R075, contesta "el mismo día" a cualquier bioinformático de Valencia sin presentación. R007 (jefe de producto en Barcelona, la cita "escribo mensajes cuidados por LinkedIn y nadie contesta" que abre el pitch, y la consulta de ejemplo del reto) pide exactamente este producto y pagaría 10 a 30 €/mes, pero el kit no tiene a nadie, ni hoy ni antes, en ninguna de sus tres empresas objetivo.

## 1. Las respuestas de la v2

| # | Respuesta | Veredicto | Objeción más fuerte |
|---|---|---|---|
| 0 | Decisión: opción 2 sobre la población de la 1 | Débil | Coherente en dolor, pero quien tiene ruta y quien pagaría casi no se cruzan: de los 8 con ruta de confianza, 7 dicen No en P18; pedir, pagar y tener ruta de confianza a la vez: 1 persona (R036), que además no es "buscador activo" (G1) |
| 1 | Qué necesita quien busca trabajo | Se sostiene | Recuentos correctos (38, 39, 41, 45 de 112). "6 de 7 entraron por un contacto" es n = 7: decirlo |
| 2 | El dolor exacto | Débil | Está bien formulado y elimina el desajuste de seniority de la v1. Pero la evidencia de la segunda mitad ("la persona de dentro contestaría si llega de parte de un conocido") es justo la que el caso estrella contradice: R075 contesta en frío el mismo día a ese perfil (G2) |
| 3 | Cómo lo resolvemos | Débil | Las rutas son código y el caso de "Claude elige ruta" (R036) lo resuelve una ordenación: R185 es el único tramo Media y el único que ofrece presentar. La pieza agéntica real (comprobación previa con la ficha de dentro) no tiene ablación hecha (G4) |
| 4 | Quién paga | Débil | 15 de 26 pagarían, pero es intención mensual simulada y no se solapa con la cobertura. El reclutador como "dirección secundaria" reabre la población que la v2 dice haber cerrado. Nova 79 € de pago único no deja margen recurrente [SPECULATION] |
| 5 | Por qué una persona | Débil | Buscador y persona de dentro, bien. Conector: "109 de 200 ofrecen presentar" es correcto en número, pero el conector del caso estrella (R084) no lo ofrece y sus dos tramos son Débil/Quizá |
| 6 | Por qué una empresa | No se sostiene como respuesta de empresa | Lo que hay es un reclutador (R151) y un dato de recomendaciones que la propia v2 llama "modesto" y que se contradice entre fuentes (23,3% frente a 7,5%, ambos [VENDOR]). Ninguna empresa empleadora del kit pide este flujo |
| 7 | Propuesta de valor | Débil | Frase clara, pero "te decimos quién de tu red puede presentarte" es lo que LinkedIn hace desde 2018 con "Ask for a Referral" para el primer grado (G5). Lo propio (dos saltos, revelación sellada, consentimiento del conector) no aparece en la frase |
| 8 | Por qué ahora | Débil | La línea útil es la de los mensajes escritos con IA (91 de 200 en el kit, Greenhouse [VENDOR]). RDL 39/2026 y Anexo III no explican por qué ahora una presentación cálida: el primero habla de salario en ofertas, el segundo es un coste regulatorio |
| Demo | Cinco pasos con ids | Débil | Ver sección 2 |
| Eventos | Congresos "como modo evento" | No se sostiene | La evidencia citada es de otra población y no hay modo evento en la demo (G6) |

### Comprobación de citas y recuentos

| Afirmación en la v2 | Recalculado o leído | ¿Dice lo que la v2 afirma? |
|---|---|---|
| 26 de 112 buscadores piden presentación o alguien de dentro (c4) | Reproduce 26. Leídos uno a uno: R005 pide pares, R074 una comida de 4 o 5, R081 y R089 cruces con colegas, R137 trámites de homologación, R198 es reclutador que busca técnicos para clientes. Unos 15 piden claramente a alguien de dentro de una empresa objetivo, 5 dudosos, 6 no (lectura de un solo lector) | Infla: el regex cuenta cualquier "presentar" |
| 19 de 112 con ruta de 1 o 2 saltos (c2, c5) | Reproduce 19 (14 activos, 5 no activos). A 3 saltos, 30. Solo 42 de 112 tienen a alguien del kit trabajando en alguna empresa objetivo; 121 de 156 empresas objetivo no tienen a nadie | Sí. El techo lo pone el kit, lo que ayuda a la v2 en el kit y no dice nada del mundo real |
| 8 de 112 "con todos los tramos en Sí o Quizá" | Reproduce 8 (R036, R054, R073, R097, R105, R154, R164, R169). Solo con tramos "Sí": 1 (R097). De los 8, 7 dicen No en P18; de los 26 que piden, 4 tienen ruta de confianza (R036, R097, R105, R154) | El número es correcto; llamar "de confianza" a un "Quizá" es generoso |
| Ruta R073, R084, R075 | Reproduce: amigos Débil/Quizá; cliente o proveedor Débil/Quizá. R084 (técnico de sonido) no marca "Presentar a gente de mi red" en P22. R075 P25: "Bioinformáticos de Valencia: el mismo día. Si además mencionan a alguien en común, en una hora." R073 P17 pide un directorio de bioinformáticos de Valencia y eventos, no presentaciones; P18 No | La ruta existe; el caso demuestra que no hacía falta ruta |
| 15 de los 26 pagarían (c5) | Reproduce: 9 entre 10 y 30, 6 hasta 10, 9 No, 2 solo si paga la empresa | Sí, como intención simulada |
| 109 de 200 ofrecen presentar (c3) | El número es correcto (P22), pero c3 no lo calcula. Además "Mentoría en mi campo" aparece en 200 de 200, señal de que P22 sobreestima la disposición | Cifra bien, fuente mal |
| "Los 4 pasivos que encajan van a congresos 2 veces y a meetups 0" (kit_vuelta2.md) | La nota lo dice de R074, R153, R108 y R052: candidatos pasivos que encajan con un contratador, la población de la v1 | No: se usa para justificar congresos para buscadores activos y para F1, que es otro problema |
| Cita de pitch "Escribo mensajes cuidados por LinkedIn y nadie contesta" (challenge.md) | Traducción correcta del reto ("Product manager, Barcelona"). Es la P12 literal de R007. R007 P17: "Que me presente a la persona correcta en la empresa con un poco de contexto sobre mí". P26: Pagaro, Rutalia, Forsana: 0 personas del kit trabajan o trabajaron allí | La cita es real; el producto no le da nada en el kit |
| "El reto sugiere esa consulta con R007" (challenge.md) | Es el prompt de ejemplo del reto: "Who in R007's network knows someone inside the target companies in their P26?" | Sí, y por eso es la idea más obvia del hackathon y la consulta que un jurado probará [SPECULATION] |
| MWC 105.000, 45% directivos, 15.499 peticiones (eventos_sectoriales.md) | Coincide con la nota y sus fuentes | Sí |
| Nova 79 € de pago único, Gravity (huecos_vuelta2.md §6) | Coincide (página de precios leída) | Sí |
| "19 nov 2026: en vigor el RDL 39/2026" | La nota lo apoya en resúmenes no abiertos y dice que la convalidación en el Congreso no está confirmada | Se afirma con más seguridad que la fuente |
| R083, R129, R139 piden discreción en P17 | Leídos: sí | Sí |

## 2. Preguntas específicas

### ¿Es fatal la cobertura (19 de 112)?

Para la demo, no. Hay 8 casos con ruta de confianza y la v2 elige cuatro que funcionan. El riesgo de demo es otro y es concreto: si un jurado escribe "R007" (el ejemplo del reto y la persona de la cita del pitch), el producto contesta "sin ruta" y cae a Nova en frío, que es lo que el pitch dice que no funciona. Hay que ensayar esa respuesta o no citar a R007.

Para el producto, no es fatal pero es GRAVE por un motivo que la v2 no nombra: en el kit el grafo viene regalado; en la vida real, el segundo salto exige que el conector sea usuario y dé su consentimiento (la propia v2 lo dice en el apartado legal). La cobertura real no es "4 relaciones por persona frente a una red real más grande", es "cuántos de mis contactos usan el producto", que al lanzar es casi cero. LinkedIn tiene el grafo y ya ofrece pedir la recomendación al primer grado.

### ¿Contesta mejor "por qué agentes" que la v1?

Mejor planteado, igual de poco demostrado. Acierta al decir que las rutas son código. Pero lo que queda para Claude es: elegir entre rutas (en R036 lo hace una ordenación por cercanía y confianza), redactar un mensaje (una llamada) y "sostener el estado de tres personas" (una máquina de estados, no un agente). La única pieza agéntica que añade algo es la comprobación previa con la ficha de la persona de dentro, y ahí hay un riesgo nuevo: un agente que dice "no" en nombre de un humano antes de que el humano lo vea. La ablación sigue siendo una promesa, y con 19 casos no distingue nada estadísticamente. Al "si ya sabes lo que quieres" del feedback la v2 responde con un caso en que el buscador ya sabe la empresa (P26) y el sistema encuentra a la persona: eso es una consulta, no un agente.

### ¿Contesta con honestidad la tesis de los eventos grandes?

A medias, y se desvía. Dice bien que las ferias de empleo no sobreviven. En congresos dice "sobreviven como modo evento", pero: la evidencia citada (los 4 pasivos que van a congresos) es de la población de la v1; la demo no tiene ningún paso de evento; el piloto MWC es de marzo de 2027 con "miembros de Nova en MWC", cuya asistencia no está medida (eventos_sectoriales.md, Gaps Q6); y una presentación cálida asíncrona no necesita coincidir en una sala. La respuesta honesta al compañero es más corta: "los congresos son un canal de distribución posible, no probado y fuera de la demo de mañana". Lo de "sobreviven" es un gesto para no cerrar la discusión.

## 3. Adornos y afirmaciones vagas a cortar

- "R084 es técnico de sonido: nadie lo adivinaría": es el argumento contra sí mismo; R084 no ofrece presentar y la persona de destino contesta sin él.
- "Población única: los 76 buscadores activos" mientras se cuenta sobre 112 y la demo usa a R036 y R074 (no activos). Elegir 112 y decirlo.
- "8 con todos los tramos en Sí o Quizá" presentado como "de confianza". Decir "Quizá".
- "Claude elige ruta con contexto" en el caso R036: lo hace una ordenación. Buscar un caso donde el contexto de P22 o P25 cambie la elección, o quitarlo.
- RDL 39/2026 y Anexo III en "por qué ahora": no explican la presentación cálida. Quedarse con la línea de los mensajes de IA.
- "Congresos sobreviven como modo evento": sustituir por "canal por probar".
- "(kit, c3)" en el 109 de 200: script equivocado.
- "La señal escasa es la pieza con más evidencia (Coles, Kushnir y Niederle)": el estudio es de señales en un mercado de citas online, no de presentaciones a través de terceros [SPECULATION sobre la transferencia; ver mecanismo_y_ia.md].

## 4. Tres preguntas del jurado que la v2 no contesta hoy

1. "Vuestra cita del pitch es de R007 y el reto os sugería su consulta. Enseñadnos R007." Respuesta hoy: nada en el kit, y Nova en frío.
2. "R075 dice que contesta el mismo día a cualquier bioinformático de Valencia. ¿Qué le aporta a R073 vuestra ruta por un técnico de sonido, y por qué R073 dice que no pagaría?"
3. "LinkedIn ya enseña quién de tus contactos trabaja en la empresa y te prepara el mensaje para pedir la recomendación. ¿Qué hacéis que no haga, y cómo conseguís el grafo sin LinkedIn?"

## 5. Supuesto más débil, mejor argumento en contra y alternativa

Supuesto más débil: que la señal que hace contestar a la persona de dentro es una cadena de personas. Si es falso, sobra el grafo. En el kit, con un regex aproximado sobre P25 (un solo lector, y.py), 41 de 200 dicen contestar por identidad compartida (mismo nicho, ciudad, asociación: R073, R075, R040, R068) frente a 29 de 200 por contacto en común; solo 4 dicen las dos cosas. Cómo comprobarlo: leer a mano las 66 filas que salen y clasificarlas.

Mejor argumento en contra: la v2 construye una cadena de tres consentimientos para entregar una señal (conocido en común) que en su propio caso estrella no hace falta, porque la persona de dentro ya contesta a cualquiera de su nicho y ciudad. La cobertura de ese diseño es 19 de 112 en el kit y casi cero en el arranque real, porque el conector tiene que ser usuario. El usuario que más lo pide y lo pagaría (R007) no tiene ruta. La diferencia con LinkedIn se reduce al segundo salto y a la discreción, y ninguna de las dos se ve en la demo prevista como diferencia.

Alternativa infravalorada: personas de dentro que se ofrecen por la comunidad, con la ruta cálida como extra. Es decir, quien ya marcó "Preparar entrevistas" o "Presentar a gente de mi red" en P22 y trabaja en una empresa objetivo, contactado como "otro miembro de tu nicho en Nova", con la revelación sellada de la v2. En el kit, 41 de 112 buscadores tienen a alguien así a cualquier distancia del grafo, frente a 19 con ruta de 2 saltos. Se descartó demasiado rápido porque la opción 3 se juzgó con el recuento de parejas contratador y candidato de la v1 (1 pareja), no con este. Además da a Nova un papel real (la comunidad es la señal, como Gravity), que es lo que pide el compañero. Contra: pierde la historia de "nadie adivinaría a R084" y depende de que Nova quiera ese uso de su comunidad.

Evidencia barata que resolvería la duda: esta tarde, 6 a 10 asistentes del hackathon que trabajan en una empresa que alguien querría. Mensaje A: "X, al que conoces, te pide que hables 20 minutos con Y". Mensaje B: "Y, de tu mismo nicho y ciudad, miembro de Nova, te pide 20 minutos". ¿Cuántos aceptan cada uno? Si B iguala a A, el grafo es un extra y no el núcleo.

## 6. Estado de las objeciones de critica_v1 según la v2

| Objeción | La v2 dice | Comprobación |
|---|---|---|
| F1 | Resuelto en diseño | Desaparece al cambiar de dolor, no se resuelve. Lo que hereda (¿reenvía el conector? ¿contesta la persona de dentro?) no está probado, y la evidencia citada es de otra población |
| F2 | Resuelto | Sí en lo esencial. Queda la incoherencia 76 frente a 112 y la vuelta del reclutador como segunda dirección (MENOR) |
| G1 | Riesgo aceptado | Sigue abierto y empeora: pago y cobertura casi no se cruzan |
| G2 | Mitigado | Aceptable como secundario |
| G3 | Resuelto | Parcial: dos de las cinco fechas no explican esta propuesta |
| G4 | Resuelto | Resuelto en lo técnico; abre el problema de que la reserva de Nova es el mensaje en frío que el pitch critica |
| G5 | Resuelto | Sí |
| G6 | Mitigado | No: dice "no necesita evento" y a la vez apoya la tesis de congresos. El canal real (grafo con usuarios) no tiene dueño |
| G7 | Mitigado | No: la ablación no está hecha y la demo no muestra la diferencia |
| G8 | Mitigado | No: LinkedIn "Ask for a Referral" existe desde marzo de 2018 |

## 7. Clasificación

### FATAL

Ninguna. La demo puede funcionar con los 8 casos, y el dolor es coherente.

### GRAVE

G1. Caso estrella que contradice el dolor. R075 contesta en frío el mismo día a R073; R073 no pide presentaciones (P17) ni pagaría (P18); R084 no ofrece presentar.
Pregunta: entre los 8 con ruta de confianza y los 26 que piden, ¿qué caso cumple a la vez que pide presentación (P17), que la persona de dentro NO contesta en frío a su perfil (P25) y que el conector ofrece presentar (P22)? R036 con R185 y R037 es el mejor candidato que hay: R036 pide exactamente esto (P17), pagaría 10 a 30 €/mes, R185 ofrece presentar, y R037 (P25: "Si es una chica que empieza en el sector, siempre") no contestaría en frío a R036, asociado intermedio. Queda que R036 no es "buscador activo" (M1). Las otras personas de dentro leídas también contestan por identidad, no por contacto: R076 "que sea del gremio", R104 "que venga de otra bodega o de alguien de la Cámara", R092 a latinoamericanos recién llegados.

G2. Pago y cobertura no se cruzan. 7 de 8 con ruta de confianza dicen No; 1 persona pide, paga y tiene ruta.
Pregunta: con la tarjeta de precio, a 5 a 10 asistentes que buscan cambio, ¿cuánto pagarían por una presentación aceptada a alguien de su empresa objetivo, y cuántos tienen hoy un contacto que conozca a alguien allí?

G3. Arranque del grafo. El segundo salto exige conectores usuarios; la cobertura real al lanzar es casi cero y la v2 la discute como "4 relaciones por persona".
Pregunta: ¿de dónde sale el grafo el primer día (importar contactos propios, la comunidad Nova, LinkedIn)? ¿Qué permite legalmente cada fuente para no usuarios? Validar con un experto humano.

G4. "Por qué agentes" sin demostrar. Rutas en código, elección resoluble por ordenación, ablación pendiente.
Pregunta: en los 8 casos, ¿en cuántos la elección o el mensaje de Claude difiere de una ordenación por cercanía, confianza y P22 más una plantilla, y lo nota un lector ciego?

G5. LinkedIn ya hace la parte central. "Ask for a Referral" (2018) muestra tus contactos en la empresa y prepara el mensaje.
Pregunta: ¿sigue activo en 2026 en España, muestra segundo grado, y qué ve el empleador actual? Comprobar en una oferta real con una cuenta del equipo (y en linkedin_competidor.md cuando exista).

G6. La tesis de eventos grandes, mal respondida. Evidencia de otra población, nada en la demo, piloto en marzo de 2027.
Pregunta: de 10 miembros de Nova presentes, ¿cuántos irán a MWC, Talent Arena o AWS Summit 2027 y usarían ahí una petición privada en lugar de un mensaje asíncrono?

G7. R007, la persona del reto y del pitch, sin ruta. Riesgo de pitch en directo.
Pregunta: ¿qué devuelve hoy el sistema para R007 y para los 5 ids que el jurado pueda probar (R007, R129, R004, R083, R139)? Ensayar la salida "sin ruta" para que muestre algo útil.

### MENOR

- M1. 76 frente a 112 y R036, R074 fuera de la población declarada.
- M2. 26 de 112 inflado por el regex (unos 6 falsos positivos, incluido un reclutador).
- M3. "Confianza" incluye "Quizá"; solo con "Sí", 1 de 112.
- M4. 109 de 200 citado a c3, que no lo calcula; P22 marca "Mentoría" en 200 de 200.
- M5. RDL 39/2026 afirmado como en vigor sin convalidación confirmada; RDL y Anexo III no apoyan este "por qué ahora".
- M6. La reserva de Nova MCP es el mensaje en frío que el pitch critica; papel de Nova pequeño en un hackathon de Nova [SPECULATION sobre cómo lo puntúa el jurado].
- M7. Coles, Kushnir y Niederle aplicado fuera de su dominio.

## 8. Veredicto

No está lista: 0 FATAL y 7 GRAVE. La v2 resuelve bien F2 y G5 y es más honesta que la v1, pero el caso estrella, el pagador y la persona del reto apuntan en direcciones distintas. Lo más barato esta tarde: (1) cambiar el caso estrella por uno que cumpla P17, P22 y P25 a la vez, o reconocer el caso R073 como "nicho que ya se habla"; (2) ensayar R007; (3) hacer la prueba A frente a B de la sección 5, que decide si el núcleo es la cadena o la comunidad, y con ello cuánto pesa Nova; (4) decir al compañero, sin adornos, que los congresos son un canal por probar y no entran en la demo.

Fuentes web usadas en esta ronda: [LinkedIn, Introducing Ask for a Referral (19 mar 2018)](https://blog.linkedin.com/2018/march/19/introducing-ask-for-a-referral-making-it-easier-to-find-your-way-in); [TechCrunch, 19 mar 2018](https://techcrunch.com/2018/03/19/linkedin-now-lets-job-seekers-ask-for-referrals-with-a-click-of-a-button); [Engadget, 19 mar 2018](https://www.engadget.com/2018/03/19/linkedin-request-job-referrals-from-connections/). No se ha comprobado que la función siga igual en 2026.
