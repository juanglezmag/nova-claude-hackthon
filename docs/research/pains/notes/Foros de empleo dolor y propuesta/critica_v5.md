# Crítica de propuesta_v5 (12 dic 2026, ronda 5)

Papel: validador en contra, sin interés en el resultado. Comprobado contra propuesta_v5.md, decisiones_reunion.md, critica_v4.md, eventos_senior_y_stands.md, quien_paga.md, dolor_empresas.md, competencia.md; el kit (`respuestas.json`, `relaciones.json`) con los guiones h1 a h5 de la v5 reejecutados con `python3 -I` (necesitan la ruta del kit como argumento; sin ella fallan) y dos guiones propios; el código del repo (`eval/`, `backend/app/agents/`, `backend/app/matching/`, `backend/app/platform/mcp_server.py`); y la web (páginas oficiales de la Comunidad de Madrid y del SEPE, prensa local, despachos sobre el Ómnibus de IA). Kit simulado: sirve para encontrar casos, no para validar. Lectura a mano, un solo lector.

| Resultado | Recuento |
|---|---|
| FATAL | 0 |
| GRAVE | 8 (5 del modelo y la demo, 3 de la sección nueva sobre la conversación) |
| MENOR | 8 |
| Veredicto | Lista con salvedades, solo si antes del pitch se hacen los cambios mínimos de la sección 6. Sin ellos, en escena se dicen al menos tres cosas que el kit o el código desmienten |

La objeción central en una frase: la cadena persona, evento y pagador se rompe en el primer eslabón. Los seis seniors del embudo están empleados (cinco "Empleado/a y buscando cambio" y una funcionaria), y los Encuentros 45+ y casi todo el Plan Sénior de Madrid son para personas en paro. Los seniors del kit van a congresos y eventos del sector, no a ferias de empleo, y la pareja de la demo no es un stand frente a una candidata.

No hay FATAL porque todo se arregla con texto, con una regla del juez y con una herramienta pequeña del mediador. Pasaría a FATAL si se dice en escena "nuestra persona va a los encuentros 45+" o "tu propio agente negocia con el del stand": el kit y el código lo desmienten, y en el jurado hay gente técnica.

## 1. Veredicto por sección

| # | Sección | Veredicto | Objeción más fuerte |
|---|---|---|---|
| 1 | Persona | Débil | De los 6 del embudo ninguno está en paro y ninguno ha sido despedido. Solo R135, R171, R179 y R141 tienen una salida anunciada o un riesgo, y R047 y R071 cambian por decisión propia. De los 28 buscadores de 45+, solo R196 busca empleo sin tenerlo, y no va a eventos (G1). El "unos 8 de 32 piden experiencia" está inflado (M2) |
| 2 | Dolor | Débil | Las frases de la persona son literales (comprobadas). El dolor del stand sale de HR Dive 2019 [US] y de una inferencia. El stand de la demo cuenta otro dolor: R170 P09, "los clientes me piden directores de 40 años con la experiencia de uno de 60". Es sesgo de edad del cliente, no falta de CV (G5) |
| 3 | Evento | No se sostiene tal cual | El Piloto 1 (Encuentros 45+) es para personas "entre 45 y 60 años en situación de desempleo o inactividad" (SEPE): no entra ninguno de los 6. El Plan Sénior de Madrid se dirige "principalmente" a mayores de 45 en paro. La feria de discapacidad tiene otro público y el kit no trae ningún campo de discapacidad (G1, M4) |
| 4 | Actores | Débil | El organizador como primer pagador es plausible, pero no hay ningún contacto ni ninguna fecha de 2027. La medida 6.3 son "acuerdos estratégicos con plataformas", es decir convenios, no compras. El stand de la demo (R170) contesta P18 = No y "solo cobro si coloco" (G3) |
| 5 | Precio | Débil | Los 100 € por reunión solo valen "donde ya paga stand", y en esos eventos (universitarios, BIEMH en 2028) no está la persona. En el piloto los stands no pagan nada. Los 1.500 € por evento no tienen ningún ancla en el sector público (G3, M6) |
| 6 | Propuesta de valor | Débil | El incentivo de 5.500 a 7.500 € es por contratar a mayores de 45 "en situación de desempleo", con un tope de 10 ayudas por entidad y año. A los 6 del kit no se les aplica (M5) |
| 7 | Encaje con lo construido | Se sostiene con arreglos | La lista de fallos está bien priorizada. Falta lo que exige la sección 7 de esta crítica: una comprobación sellada durante la conversación (C1) y la revelación condicionada (C2) |
| 8 | Por qué agentes | Débil | La ablación nueva es peor que el arnés que ya existe (`eval/run_eval.py`, 30 parejas con negativos difíciles y etiqueta ciega, "not run yet"). Las parejas vienen ya etiquetadas por los autores. La medida de fugas está amañada a favor de B si A no pasa por el mismo `leak.scrub` (G4) |
| 9 | Por qué ahora | Se sostiene | Fechas e importes comprobados (tabla 2). Una matización: el Anexo III puede adelantarse a antes del 2 dic 2027 (M8) |
| 10 | Competencia | Se sostiene | Brella 15-20% está marcado [VENDOR], y el "LHH no lo hace" está marcado [SPECULATION]. Nada que objetar más allá de eso |
| 11 | Demo | No se sostiene tal cual | R171 no busca empleo, busca clientes como consultora independiente (P09). R170 busca dueños de pymes y "algún headhunter de mi quinta" (P11), no candidatas. Ya se conocen. El agente de R170 puede decir en directo "me piden directores de 40 años" (G2, G5) |
| 12 | Riesgos | Se sostiene | La tabla es honesta, pero le falta el riesgo mayor: que la persona del kit no sea el público del evento piloto |

## 2. Citas comprobadas (11)

| Afirmación de la v5 | Fuente comprobada | Resultado |
|---|---|---|
| Plan de Empleo Sénior de Madrid 2026-2027, 135 M€ | [Comunidad de Madrid](https://www.comunidad.madrid/servicios/empleo/plan-empleo-senior) | Correcto: 135 M€, 15 medidas y unas 50 actuaciones. No publica presupuesto por medida. Beneficiarios "principalmente" mayores de 45 en paro |
| Medidas 2.1, 3.3 y 6.3 | Misma página | Existen. 2.1: "encuentros directos con responsables de recursos humanos". 3.3: "entrevistas rápidas (formato speed job dating laboral)". 6.3: "acuerdos estratégicos con plataformas digitales centradas en el empleo sénior", tras un mapeo y sin proveedor nombrado. Ni licitación ni precio |
| Incentivo de 5.500 a 7.500 € (medida 4) | Misma página | Correcto, pero para contratar a "personas mayores de 45 años en situación de desempleo", con prioridad para mayores de 55 y parados de larga duración, y un tope de 10 ayudas por entidad y año. La v5 omite "en paro" |
| Talento 45+, 1,78 M€, 27 ago 2025 | [SEPE](https://sepe.es/noticia/SEPE/2026/Junio/convenio-sepe-camara-comercio-espana-insercion-laboral-45-) | Correcto: 1.778.656,13 € (SEPE 540.000 €; Cámara 1.238.656,13 €). Público: "entre 45 y 60 años en situación de desempleo o inactividad laboral". No dice si pagan las empresas |
| Encuentros 45+ en Torrent, 9 jun 2026, más de 20 empresas | [Diari València](https://diarivalencia.cat/en/l-horta-sud/general/torrent-hosts-encuentros-45-job-fair-on-june-9th), [Valencia News](https://valencianews.es/comarcas/empleo-senior-torrent-feria-encuentros/) | Correcto según la prensa local: Cámara Valencia con IDEA'T, de 9:00 a 14:00. La edición de 2025 tuvo 16 empresas. Badajoz (4 jun) no lo he revisado: viene de la nota |
| Feria de Discapacidad, 27-28 oct 2027; 120 empresas; 1.068 entrevistas | [Comunidad de Madrid](https://www.comunidad.madrid/servicios/empleo/ferias-empleo) | Correcto: 2026 con 120 empresas y 491 + 577 = 1.068 entrevistas rápidas, y la XVIII el 27-28 oct 2027 en La Nave. No dice si pagan las empresas |
| Saló de l'Ocupació, 21-22 oct 2026 | [Barcelona Activa](https://www.barcelonactiva.cat/en/-/sal%C3%B3-de-l-ocupaci%C3%B3-doubles-its-space-to-connect-more-talent-with-new-career-opportunities/1.0) | Fechas correctas. No hay recorrido 45+, ni número de empresas, ni precio |
| 78% de empresas españolas "no logra cubrir vacantes" | dolor_empresas.md (ManpowerGroup, nota de prensa del 6 may 2026) | El dato existe. La encuesta mide "dificultad para cubrir", no vacantes sin cubrir (M3) |
| Brella, 15-20% de aceptación típica [VENDOR] | competencia.md ([Brella](https://www.brella.io/en-us/networkingreport2026)) | Correcto y bien marcado |
| Anexo III del Reglamento de IA, 2 dic 2027 | [Parlamento Europeo](https://www.europarl.europa.eu/legislative-train/package-digital-package/file-digital-omnibus-on-ai), [Orrick](https://www.orrick.com/ja-JP/Insights/2026/07/EU-AI-Act-Update-Digital-Omnibus-Finalizes-8-Compliance-Changes), [CMS](https://cms.law/en/gbr/publication/digital-omnibus-on-ai-adjusted-timelines-and-transitional-provisions-explained) | Ómnibus adoptado y fecha correcta. CMS la describe como fecha límite que podría adelantarse si hay normas técnicas. Validar con un experto humano |
| P12 de R171 y R135, P09 de R179 | Kit (h2) | Literales. Pero "directora comercial, 30 años": son 32 (M1) |

## 3. Recuentos del kit recalculados

| Recuento | v5 | Recalculado | Comentario |
|---|---|---|---|
| Embudo 112 → 28 → 13 → 6 | 112, 28, 13, 6 (R047, R071, R135, R141, R171, R179) | Idéntico (h4) | Pero el "van a ferias, eventos o meetups" son 7 con "Ferias y congresos" y 6 con "Eventos presenciales del sector", con 0 meetups. En P05 no existe la opción "feria de empleo". Situación de los 6: 5 empleados buscando cambio y 1 funcionaria. Paro: 0 |
| Situación de los 28 de 45+ que buscan | No se da | 13 empleados buscando cambio, 8 empleados, 3 autónomos, 3 funcionarios, 1 buscando empleo (R196) | Solo R196 encaja en los Encuentros 45+, y no está entre los 13 |
| P18 de los 13 | 3 No, 2 si paga la empresa, 8 poco | Idéntico | Bien |
| Contratadores que piden experiencia | Unos 8 de 32 (R017, R022, R023, R045, R107, R170, R176, R198) | 32 contratadores (sí). Piden candidatos con experiencia de forma explícita: 3 (R022 "backends senior", R023 "gente senior de ML", R107 "jefes de departamento con experiencia"). Por su oficio, 2 más: R170 (directores comerciales) y R198 (P09: "ingenieros de procesos"), aunque su P11 pide clientes. Discutibles, 2: R017 "un buen head of sales", R176 un director financiero. En contra, 1: R045 pide "asesores fiscales de 35-45 años" | Entre 3 y 6, no 8. Además, 21 de los 32 contratadores tienen menos de 45 años, y en P18 8 dicen No y 6 "solo si paga mi empresa" |
| Lazo R171 x R170 | "Ya se conocen (confianza Quizá)" | Correcto: amigos o conocidos de la ciudad, cercanía Media, confianza Quizá. R170 tiene 9 lazos y R171 tiene 8 | Además, R170 P18 = No; R171 P09 "consultora comercial independiente para pymes"; R170 P11 "dueños y gerentes de pymes" y "algún headhunter de mi quinta" |
| Parejas "plausibles" de la ablación | 5 | Con dudas al menos 2: R179 x R170 (cooperación frente a un headhunter de directores comerciales, sin relación) y R052 x R057 (R057 pide "gente joven"; R052 tiene P19 = No y vive en otra ciudad). La más sólida como stand frente a candidata es R141 x R198: R198 busca "ingenieros de procesos" y R141 es ingeniera de procesos, aunque viven en ciudades distintas | La etiqueta previa la puso el autor (G4) |

## 4. Preguntas clave

¿Va la persona a los eventos nombrados? No, según el kit. Los Encuentros 45+ son para personas en paro o inactivas de 45 a 60 años, y la feria de Madrid es de discapacidad. Los 6 seniors del kit están empleados y van a congresos y eventos del sector. Lo que el kit sí apoya es "sénior empleado, con la salida en el aire, que va a eventos de su sector". El Talento 45+ y el Plan Sénior sirven para la cola de los que ya están en paro (R196), no para el centro de la persona.

¿Es real el primer pagador? A medias. Un encuentro 45+ lo organiza una Cámara territorial, a veces con una agencia municipal (Torrent: Cámara Valencia e IDEA'T), con dinero del convenio. Un importe de 1.500 € cabría como compra pequeña o contrato menor [SPECULATION; validar con un experto humano en contratación pública]. No consta que ninguna Cámara haya comprado software de emparejamiento, ni que ese gasto sea elegible en el FSE+, ni cuántos encuentros hay al año. La medida 6.3 de Madrid son acuerdos, no compras. Hoy "quién paga" es "quién podría pagar".

¿Es creíble cobrar 100 € por reunión aceptada? En los eventos de la persona, no: los stands no pagan nada y el propio Madrid paga a la empresa por contratar. La v5 ya lo reconoce, pero la frase de escena ("pagan los stands por reunión aceptada") lo vuelve a mezclar. Los 100 € solo tienen ancla (UC3M, 375 €) en ferias universitarias, donde no está la persona sénior.

¿Es fuerte y honesta la pareja de la demo? Honesta en lo del lazo, que se dice. Fuerte no: no es un stand frente a una candidata, sino dos profesionales independientes que se reparten clientes. El stand no pagaría (P18 No) y su agente lleva un sesgo de edad en la ficha (P09).

¿Es un problema legal filtrar por edad? El filtro por experiencia y no por edad es la decisión correcta. El riesgo está en el lado del stand: hay preferencias de edad en texto libre (R045 "35-45 años", R057 "gente joven", R170 "directores de 40 años") que el agente puede transmitir o usar. Los programas públicos 45+ son acción positiva; un filtro privado por edad en una selección es otra cosa. Además, un sistema que filtra candidaturas entra en el Anexo III (empleo) como alto riesgo. Validar con un experto humano.

¿Tiene "por qué agentes" una prueba ejecutable? Sí, y ya existía antes de la v5: `eval/run_eval.py` compara `attribute`, `mediator_no_vault`, `mediator_vault` y `full`. Falta la clave de API y la etiqueta ciega. La ablación de 10 parejas de la v5 es más débil que eso (G4 y sección 7).

## 5. Adornos que cortar y las tres preguntas del jurado sin respuesta

Cortar:
- "Madrid ya tiene 135 millones para estos encuentros". Son 135 M€ para 15 medidas, sin cifra por medida.
- La Feria de Discapacidad como "escala". Tiene otro público y el kit no trae ningún dato de discapacidad. Mantenerla solo como ejemplo de "1.068 entrevistas rápidas hechas a mano".
- WORKinn 2028 y Saló 2027 en la diapositiva: son [SPECULATION] y no aportan nada.
- "Facturable en el panel" sobre R170, que en el kit no paga.
- "Unos 8 de 32". Decir "entre 3 y 6 de 32".
- La cifra de 37.372 despidos colectivos: ninguno de los 6 está despedido. Solo vale para R196.

Tres preguntas que la v5 no puede contestar hoy:
1. "Vuestros seis seniors están empleados y los Encuentros 45+ son para parados: ¿quién de vuestro kit va a vuestro primer evento?"
2. "En un encuentro de 20 empresas que no pagan, ¿cuánto facturáis, cuántos encuentros hay al año y quién de una Cámara os ha dicho que pagaría 1.500 €?"
3. "Si el sueldo mínimo no sale porque lo borra un filtro de texto, ¿qué aporta la conversación entre agentes que no aporte una llamada con ese mismo filtro? ¿Qué habéis medido?"

## 6. Objeciones clasificadas y cambios mínimos

FATAL: ninguna.

GRAVE:
- G1. La persona no coincide con el público del evento piloto: 0 de 6 en paro, frente a Encuentros 45+ y Plan Sénior para personas en paro. P05 no habla de ferias de empleo. Arreglo: decir "persona: sénior empleado con la salida en el aire, que va a eventos de su sector". Primer evento a validar: una zona de empleo dentro de una feria o congreso sectorial, del tipo WORKinn o Talent Arena. Los Encuentros 45+ quedan como canal público para quien ya está en paro, con R196 como ejemplo.
- G2. La pareja de la demo no es un stand frente a una candidata, y el stand no pagaría. Arreglo: contar R171 x R170 como colaboración ("ella dirige ventas a tiempo parcial en pymes, él encuentra pymes sin director comercial"), o usar R141 x R198 como pareja de contratación (R198 busca ingenieros de procesos), diciendo que viven en ciudades distintas.
- G3. El pagador y el precio no encajan con el evento piloto, y la frase de escena mezcla los 100 € por reunión con los 135 M€. Arreglo: "en eventos públicos paga el organizador por evento, con un precio a validar; el cobro por reunión es para ferias donde el stand ya paga".
- G4. La ablación de 10 parejas está sesgada (etiqueta del autor, A sin el mismo `scrub`, sin preguntas adversarias) y repite peor el arnés que ya existe. Arreglo: sección 7 (d).
- G5. Hay sesgo de edad en el texto libre del stand, incluido el de la demo, y el agente puede decirlo en directo. Arreglo: una regla del juez y del agente del stand que descarte y marque cualquier criterio de edad, probada con R170 antes del pitch. Validar con un experto humano.
- C1, C2 y C3: ver la sección 7.

MENOR:
- M1. "30 años" de experiencia de R171: son 32.
- M2. "Unos 8 de 32" piden experiencia: son entre 3 y 6, y R045 pide 35-45 años.
- M3. 78%: es "dificultad para cubrir", no "no logra cubrir".
- M4. La feria de discapacidad tiene otro público y el kit no la apoya.
- M5. Incentivo sin "en paro" y sin el tope de 10 ayudas por entidad.
- M6. Sin cifra de ingresos: no se sabe cuántos encuentros 45+ hay al año ni cuántas reuniones salen de 20 stands. Arreglo: una línea con "N encuentros x 1.500 €" marcada [SPECULATION], o decir que no se sabe.
- M7. Aunque el mediador conteste solo "encaja" o "no encaja", preguntarle varias veces permite acotar el sueldo mínimo por bisección. La urgencia no se puede medir como número (ver 7 b).
- M8. El Anexo III puede adelantarse, y la escala de 2027-28 cae dentro de alto riesgo. Validar con un experto humano.

Cambios mínimos antes del pitch, por orden:
1. Cambiar la persona y el primer evento en las secciones 1 y 3 y en la diapositiva (G1). Es solo texto.
2. Volver a contar la pareja de la demo, o cambiarla (G2). Si se queda R171 x R170, quitar "facturable".
3. Añadir la regla de edad al juez y probarla con R170 (G5).
4. Implementar la comprobación sellada de una sola respuesta y la revelación condicionada mínima (sección 7, C1 y C2). Es lo que hace defendible la conversación.
5. Ejecutar `eval/run_eval.py` con la etiqueta ciega de otra persona del equipo, más la prueba adversaria de fugas (7 d).
6. Cambiar las frases de escena (abajo).

Frases para escena en los huecos que quedan:
- Evento: "Hoy los encuentros 45+ son para quien ya está en paro. Nuestra persona está un paso antes: empleada, con la salida en el aire, y va a los eventos de su sector. Ahí queremos el primer piloto."
- Pagador: "En los eventos públicos pagaría el organizador por evento. No lo hemos validado; mañana preguntamos a Ramón y Cristian cuánto pagaría."
- Dinero público: "Madrid ha aprobado 135 millones para 15 medidas de empleo sénior, entre ellas encuentros con empresas y acuerdos con plataformas."
- Demo: "Estos dos ya se conocían, y lo que les une no es un puesto sino clientes compartidos: así se ve el emparejamiento en el kit, que es simulado."
- Edad: "El stand nunca filtra por edad; si su agente lo intenta, el juez lo marca y lo quita."
- Medida: "Hemos medido X en N parejas con etiqueta ciega." Si no da tiempo: "Aún no lo hemos medido; el arnés está en el repo y así lo haríamos."

## 7. Sección nueva: la conversación entre agentes como mecanismo central

Requisito fijo del equipo: la conversación entre agentes no se recorta ni depende de la ablación. Aquí no se discute si debe estar, sino qué tiene que ser verdad para que sea central y defendible delante de un jurado técnico. Comprobado en el código: `agents/conversation.py`, `agents/ask.py`, `agents/card_guard.py`, `matching/mediator.py`, `matching/leak.py`, `platform/mcp_server.py` y `eval/README.md`.

Cómo funciona hoy, según el código:
- Cada agente habla solo con su propia ficha (resumen, busca, ofrece, estilo) y con su nivel "preguntar". Nunca ve el `private_goal` ni los "dealbreakers".
- El nivel "preguntar" entra completo en su prompt: es "lo que puede decir si se lo preguntan", sin ninguna condición.
- El mediador sellado no participa en la conversación. Es un "puntuador" que lee los secretos cuando la conversación ya ha terminado y devuelve números; el redactor del brief nunca ve el baúl.
- Lo que sale al stand pasa por `leak.scrub`, un filtro de marcadores de texto ("sueldo", "salario", "vender la empresa"...).
- El MCP propio expone `get_event`, `submit_profile`, `start_matching`, `get_run` y `get_my_brief`. No hay ninguna herramienta para negociar turno a turno.

### (a) Qué información de "preguntar" solo sale preguntando

Objeción C2 (GRAVE). En el kit, casi todo lo que la v5 manda a "preguntar" ya está escrito en la ficha completa: el motivo de salida (`cambios_recientes`), lo que busca de verdad (P09) y la disponibilidad que pide R198 (P25). Una sola llamada que lea las dos fichas completas tiene esa misma información. Por tanto la conversación no aporta información. Lo que aporta es control: qué se revela, a quién y cuándo.

Lo que de verdad justifica la conversación es esto:
1. Revelación condicionada. "Cuento que mi empresa se vende solo si el stand ha dicho que busca director comercial para pyme y que es confidencial." Una llamada sobre las dos fichas pone ese dato en el mismo contexto que el texto para el stand, haya o no condición. Hoy el código no tiene condiciones en el nivel "preguntar" (`ask.py`), así que esta ventaja no existe todavía. Cambio mínimo: añadir a cada dato de "preguntar" un campo `solo_si` (un tema que el otro tiene que haber dicho), comprobado en el código antes del turno.
2. Lo que el stand no escribe en su ficha y sale en la conversación. En el kit hay ejemplos claros: R170 P11 pide clientes, pero en P09 dice que lo que le cuesta es encontrar candidatos y que le piden "directores de 40 años". R198 P11 pide gerentes y en P09 busca ingenieros de procesos. R057 contrata y a la vez "si me toca salir...". Una pregunta del agente de la persona ("¿buscas candidatos ahora o clientes?") separa contratar de vender. Eso sí es información que cambia la decisión, y la demo debería enseñarlo.
3. Estado en vivo que no está en ninguna ficha: si el puesto sigue abierto, si el stand acepta 20 minutos y a qué hora. En la demo, el doble sí que crea una reunión con hora y mesa es exactamente esto.

En escena: "La conversación no sabe más que las fichas; decide qué se cuenta y cuándo, y pregunta lo que el stand no escribió."

### (b) Cómo comprueba el mediador sellado el sueldo mínimo y la urgencia sin filtrarlos

Objeción C1 (GRAVE). La v5 dice que el mediador "negocia por niveles sin revelarlo", pero en el código el mediador no está en la conversación: puntúa cuando ya ha acabado. Durante la negociación ningún agente conoce el sueldo mínimo, así que no hay nada que negociar sobre él. Hoy la protección es que el agente no sabe el dato, más un filtro de texto a la salida.

Diseño mínimo para que sea verdad:
- Una herramienta `comprobar_sellado(rango_del_stand)` que solo puede llamar el agente de la persona, y solo después de que el stand haya dicho su rango en la conversación. El mediador, que es el único que ve el mínimo, contesta una de tres cosas: "encaja", "no encaja" o "sin dato". Nunca un número.
- Una sola llamada por conversación, con rangos redondeados en tramos fijos (por ejemplo, de 10.000 €), para impedir la bisección (M7).
- La urgencia no se compara con un número. Se reduce a dos usos: disponibilidad en tramos ("ya", "1-3 meses", "más tarde"), que se revela solo si el stand pregunta y la condición `solo_si` se cumple; y un peso para el juez que nunca sale como texto.
- Prueba de que no filtra: el registro de la conversación contiene la respuesta de tres valores, y el filtro `find_leaks` aplicado a todos los turnos da 0. Además, una prueba adversaria: el agente del stand pregunta el mínimo 5 veces con distintas formulaciones y se cuentan los números que salen.

Tradeoff: una sola comprobación por conversación deja casos sin resolver (por ejemplo, cuando el stand no dice su rango). Alternativa: que el mediador compare los dos datos sellados (el mínimo de la persona y el máximo del stand) sin que ninguno de los dos se diga nunca. Es más privado, pero obliga al stand a entregar su máximo, y eso exige más confianza en la plataforma.

### (c) Cómo encaja "conecta tu propio agente por MCP" como el agente que negocia

Objeción C3 (GRAVE). Hoy el agente propio no negocia: `submit_profile` manda la ficha, `start_matching` lanza el emparejamiento y `get_my_brief` lee el resultado. La negociación la hace el agente de la plataforma. Decir "tu agente negocia con el del stand" es falso con el código actual, y la herramienta `get_run` lo deja ver a cualquiera que lo pruebe.

Opciones:
1. Mandato, que es lo recomendado para el hackathon. "Tu agente (Claude, ChatGPT) prepara tu mandato: qué cuentas, qué solo cuentas si te preguntan y en qué condición, y tus límites sellados. El nuestro negocia dentro de ese mandato y tu agente recoge el brief." Hace falta añadir a `submit_profile` los campos `ask` con `solo_si` y los datos sellados. Es honesto y se puede enseñar en directo.
2. Negociación delegada de verdad: herramientas `next_turn` y `reply` para que el agente propio conteste turno a turno. Exige que el asistente de la persona esté conectado durante el emparejamiento (en las conversaciones de 4 a 8 turnos con fecha límite que hay hoy, no es realista), abre una nueva superficie de inyección de instrucciones (hay pruebas de red team en `agents/redteam.py`) y saca el sueldo mínimo hacia el proveedor del asistente de la persona.

Tradeoff: con el mandato se pierde la imagen de "mi agente habla con el tuyo", pero se gana control sobre fugas y tiempos. En escena: "Tu agente fija el mandato y recoge el resultado; la negociación la hace un agente con tu mandato y sin tu secreto."

### (d) Cómo plantear la ablación para medir cuánto añade la conversación

Objeción, dentro de G4 (GRAVE). La v5 plantea la ablación como "si B no gana, se dice", es decir, como si decidiera si la conversación se corta. Con el requisito nuevo, la ablación solo mide cuánto añade la conversación y en qué. Además, tal como está diseñada está sesgada a favor de B.

Diseño:
- Usar el arnés que ya existe (`eval/run_eval.py`), sobre las 30 parejas de `pairs.json` más las 10 de la demo. La comparación es `mediator_no_vault` (una llamada sobre las fichas públicas) frente a `full` (conversación, puntuador y decisión). Añadir un brazo A' que sea una llamada sobre las fichas públicas más el nivel "preguntar", para que tenga la misma información que la conversación.
- Etiqueta ciega de una persona del equipo que no haya elegido las parejas, hecha antes de ver los resultados. Quitar de la v5 las etiquetas de "plausibles" y "débiles".
- Que el filtro `leak.scrub` se aplique a todos los brazos por igual. Si no, el 0 de fugas de B lo produce el filtro y no la conversación.
- Medidas (y lo que se espera ver):
  - Acierto frente a la etiqueta ciega: con 40 parejas solo se ven diferencias grandes, y se dice así.
  - Sobrerrevelación: datos de "preguntar" que llegan al stand sin que se cumpla su condición. Con `solo_si`, la conversación debería quedar en 0; una llamada que lo ve todo, no.
  - Fugas con preguntas adversarias: 5 formulaciones del stand pidiendo el mínimo, por pareja.
  - Información nueva: hechos del brief que se pueden rastrear hasta una pregunta y su respuesta en la conversación (`quotes_in_transcript` ya existe). Es la medida directa de 7 (a).
  - Aceptación simulada: "acepto 20 minutos" de Claude haciendo de stand con su P25, más un lector ciego que elige entre dos briefs. Recordar que es Claude juzgando a Claude.
- Si la conversación añade poco en acierto, se dice tal cual: "En acierto, una llamada y la conversación empatan en N parejas; lo que añade la conversación es que no revela nada sin condición (X frente a Y) y que trae Z datos que ninguna ficha tenía." Si tampoco añade en eso: "Con este kit no lo vemos. En el piloto lo medimos con la aceptación real de las reuniones." Nunca "la conversación es más lista".

Coste: unas 40 parejas por 3 o 4 brazos, la mayoría ya cacheables. Cabe en una noche con Sonnet si hay clave de API [SPECULATION sobre el tiempo].

### Clasificación de esta sección

| Id | Objeción | Clase |
|---|---|---|
| C1 | El mediador sellado no participa en la negociación; hoy el sueldo mínimo no se comprueba durante la conversación | GRAVE |
| C2 | La información de "preguntar" ya está en la ficha completa; la ventaja real (revelación condicionada) no está implementada | GRAVE |
| C3 | El agente propio por MCP no negocia; decirlo en escena es falso | GRAVE |
| G4 (parte) | La ablación está sesgada y planteada como si decidiera; el arnés que ya existe no se ha ejecutado | GRAVE (contada en la sección 6) |
| M7 | Bisección del mínimo con varias consultas; la urgencia no se puede medir como número | MENOR (contada en la sección 6) |

## 8. Formato de entrega

Supuesto más débil: que la persona del kit es el público de los eventos 45+. Cómo comprobarlo: `situacion_laboral` de los 6 (todos empleados) frente al requisito del SEPE ("desempleo o inactividad").

Mejor argumento en contra: el modelo pone en la misma diapositiva una persona empleada que va a congresos de su sector, un evento para personas en paro y un cobro por reunión que solo existe en ferias universitarias, y la demo lo ilustra con dos independientes que se conocen y uno de los cuales no pagaría. La conversación, que es la pieza que más gustó, hoy no comprueba ningún secreto mientras se negocia y no puede hacer de "tu propio agente". Todo tiene arreglo, pero si no se arregla, el jurado técnico lo ve en cinco minutos con el kit y con el MCP.

Alternativa infravalorada: la zona de empleo dentro de una feria o congreso sectorial (WORKinn en la BIEMH, Talent Arena en el MWC). Es donde coinciden los seniors del kit (P05: congresos y eventos del sector) con stands que contratan y que ya pagan por estar. Se descartó por "bienal, 2028 [SPECULATION]", sin buscar equivalentes anuales [SPECULATION: existen otros, no comprobado].

Evidencia barata que resolvería la duda: (1) preguntar a Ramón y Cristian si Nova o un organizador conocido pagaría 1.500 € por un evento con zona de empleo; (2) ejecutar `eval/run_eval.py` más la prueba adversaria de fugas, con etiqueta ciega; (3) un correo, revisado por el equipo antes de enviarlo, a Cámara Valencia preguntando si los Encuentros 45+ usan alguna herramienta y quién decide su compra.
