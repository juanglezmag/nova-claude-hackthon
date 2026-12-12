# Crítica de propuesta_v1 (12 dic 2026)

Papel: validador en contra. Comprobado contra las notas de esta carpeta, `Entrevistas simuladas ideas/sintesis.md`, `docs/nova-mcp.md`, el informe de agentes y el kit (`respuestas.json`, lectura directa de las filas citadas con `python3 -I`). Las fuentes web no se han vuelto a abrir: se ha comprobado que la propuesta cita bien las notas, no que las notas citen bien la web.

| Resultado | Recuento |
|---|---|
| FATAL | 2 |
| GRAVE | 8 |
| MENOR | 7 |
| Veredicto | No está lista |

La objeción central en una frase: la propuesta une dos dolores de poblaciones distintas (la empresa no llega a seniors pasivos; el junior activo aplica y nadie le contesta) y su caso estrella lo demuestra, porque R075 pide experiencia y R073 es junior sin experiencia en industria.

## 1. Las siete respuestas

| # | Respuesta | Veredicto | Objeción más fuerte |
|---|---|---|---|
| 1 | Qué necesita quien busca trabajo | Se sostiene | Bien etiquetada, pero describe a 112 personas mayoritariamente activas (69 "empleado y buscando cambio"), no al pasivo escaso que el dolor elegido necesita |
| 2 | El dolor exacto | No se sostiene | Funde dos dolores; el emparejamiento estrella no encaja (F2) |
| 3 | Cómo lo resolvemos | Débil | No explica cómo llega a la sesión el talento pasivo; Nova no cuenta ni invita (F1, G4); la "respuesta obligatoria" no se puede garantizar (G5) |
| 4 | Quién paga | Débil | Ninguna evidencia de 50 a 150 € por reunión; no se sabe quién organiza ni qué gana (G1, G6) |
| 5 | Por qué una persona | Débil | La diferencia con Jack & Jill es "estrecha" por admisión propia; "respuesta segura" solo vale para quien recibe petición (G5, G8) |
| 6 | Por qué una empresa | Débil | 8 de los 18 contratadores del kit son reclutadores o headhunters, los mismos contra los que se posiciona; UC3M ya vende reuniones preseleccionadas (G2, G8) |
| 7 | Propuesta de valor | No se sostiene tal como está redactada | Promete "respuesta segura" y "candidatos escasos que ya aceptaron", dos cosas que el mecanismo no garantiza |

### Comprobación de citas

| Cita en la propuesta | Qué dice la fuente | ¿Dice lo que la propuesta afirma? |
|---|---|---|
| R075 y R073 (frases literales) | Literales correctas. Pero R075 p09 pide "bioinformáticos con experiencia en datos clínicos" y p13 se queja de "CVs que no encajan"; R073 es Junior, sin empleo, y su p09 dice "las ofertas que salen piden 3-5 años de experiencia en industria" | No. Omite justo el dato que rompe el emparejamiento |
| "11 de 18 contratadores dicen que los buenos no contestan" | datos_kit.md codifica "pasivos o no contestan". Solo 7 de los 11 hablan de no contestar (R062 R075 R151 R167 R170 R186 R198) y 6 de esos 7 son reclutadores; R022, R023, R069 y R172 hablan de que no buscan o no los encuentran | Exagera |
| "15 de 18 pagarían" | Aritmética correcta: 9 pagan ellos, 6 "solo si paga mi empresa". Pero los que pagan eligen hasta 10 €/mes (4), 10 a 30 €/mes (4) o más de 30 €/mes (1), en formato suscripción y por la herramienta que imaginaron en P17 | No apoya 50 a 150 € por reunión |
| 78% ManpowerGroup | La nota dice "difficulty filling roles"; el titular de Forbes dice "dificultades para hallar talento". La propuesta escribe "no logra cubrir vacantes" | Exagera levemente |
| "Banda salarial obligatoria (lo pedían R006 y R118, sintesis.md)" | sintesis.md es juego de rol de un modelo, "not evidence". R118 es organizador de bodas hablando de pedidos ciegos con tarifa, no un candidato. R006 sí lo dice en el kit (p25) | Parcial: cita una sola fila real y una simulación |
| Jabarian y Henkel, +12% ofertas | Correcto, pero son ~70.000 candidatos a atención al cliente evaluados por una IA entrevistadora | Se usa para "preguntar lo que la persona no había escrito" a quien contrata; el estudio mide evaluación de candidatos de volumen, no elicitación de preferencias de nicho |
| GATE | Correcto, en recomendación de contenido y validación de correo | Transferencia a contratación no comprobada |
| arXiv 2611.28692 (rho 0,277) y Magentic (60 a 100%) | Correcto | Sí |
| UC3M 375 € | Correcto, y competencia.md añade que en ese servicio la empresa selecciona y la universidad reserva sala | Sí, pero es también un competidor directo que la propuesta usa solo como ancla |
| Nova: `isOpenToWork` y "cuántos perfiles hay" | Los campos existen (nova-mcp.md). Pero `search_execute` con palabras NICE_TO_HAVE devolvió 500 resultados con coincidencias del 65 al 93%; `totalResults` no es un recuento de bioinformáticos reales. Las filas vienen anonimizadas ("E*** O.", LinkedIn anonimizado) y el MCP no permite contactar | No. Nova no puede decir "cuántos hay" ni servir para invitar |
| R112, R028, R052 (Open to Work) | Literales correctas | Sí, y van contra la propia propuesta: quien activa Open to Work es quien recibe ruido, y quien no puede activarlo (R112) es a quien Nova no verá como abierto |

## 2. Adornos y afirmaciones vagas

- "Sesión de 20 a 40 personas": sin fuente. R075 organizó una quedada de 15 y fue "lo más útil del año"; R074, la candidata que sí encaja con R075, pide "comida de 4 o 5 personas, no eventos enormes".
- "Coste de LLM unos 550 $ por feria de 3.000 candidatos": es el modelo de costes de la feria descartada. Quitar o rehacer para 30 personas.
- "Respuesta segura": solo para quien recibe una petición. Cambiar por "si alguien te pide reunión, te responden en X horas".
- "Candidatos escasos que ya aceptaron": el mecanismo no hace escaso a nadie; quitar "escasos" o demostrarlo.
- "Pantalla de sala: reuniones aceptadas y celebradas": en la demo no habrá ninguna celebrada.
- La tabla de 8 necesidades: el mecanismo solo atiende la 1, la 4 y en parte la 5. Recortar a las que se usan.
- "La entrevista estructurada es el mejor predictor (r = .42)": se aplica a la ficha que rellena quien contrata, que no es una entrevista de selección. Mover a la ficha del candidato o quitar.

## 3. Tres preguntas del jurado sin respuesta hoy

1. "R075 dice que los buenos ni contestan. ¿Por qué vendrían a una sesión de contratación vuestra, y cómo se enteran?"
2. "¿Quién os ha dicho que pagaría 50 a 150 € por reunión, quién monta la sesión y qué gana el evento que os acoge?"
3. "¿Por qué ahora, y qué hace el agente que no haga el formulario de UC3M o Jack & Jill, si R075 ya sabe exactamente a quién busca?" La propuesta no tiene ninguna sección de "por qué ahora", y es criterio explícito del jurado.

## 4. Alternativas frente a la favorita

| Alternativa | ¿Gana en algo? | Por qué |
|---|---|---|
| (a) Feria universitaria vendida al organizador | Sí, en negocio y en el problema de la sala | Hay pagadores que ya pagan (stand 2.950 €, encuentros 375 €, patrón Grip) y la feria trae la oferta y la demanda sola: no hay que convencer a pasivos. Se descartó con el kit, pero el kit sale de la población de Nova (profesionales); que haya 2 estudiantes de 200 dice cómo se hizo la muestra, no cómo es el mercado. Pierde en el 50% de MVP por uso del kit, y UC3M ya vende reuniones preseleccionadas |
| (b) Velada de cambios confidenciales en ventas y talento de Madrid | Sí, en "por qué una persona" y en diferencia demostrable | Es la única con algo que Jack & Jill y UC3M no enseñan: un secreto que no sale hasta el doble sí, demostrable con un agente adversario en directo. Encaja además con lo que R075 y R151 piden ("sin que parezca que les quiero robar", "sin que parezca que voy de caza"). Pierde en tamaño (10 de 200) |
| (c) Agentes que hacen networking en cualquier evento | No | Es lo que el feedback ya tumbó |

Alternativa infravalorada: la quedada de nicho que R075 ya organiza (técnica, no de contratación) con una capa sellada de "abierto a moverme" y "contrato". Resuelve la sala (la gente va por el contenido), no etiqueta a nadie como buscador y usa el mediador como la pieza diferencial. Es (b) llevada a la sala que el kit enseña que funciona. Se descartó porque la propuesta redujo la discreción a "10 de 200", pero la discreción del lado de la empresa (R075, R151) no entró en ese recuento.

## 5. Clasificación de objeciones

### FATAL

F1. El mecanismo no llega a la gente del dolor elegido. El dolor es "quien contrata un perfil escaso escribe y no le contestan". Los únicos canales de oferta son (i) quien ya está en el evento y (ii) invitaciones que manda la empresa a perfiles de Nova, que son el mismo mensaje en frío que hoy falla, a perfiles anonimizados y filtrados por Open to Work, que es el grupo que más ruido recibe (R028, R052) y deja fuera al discreto (R112). Además R075 pide poder invitar "sin que parezca que les quiero robar", y una "sesión de contratación" es justo eso.
Pregunta de investigación: de 5 a 10 profesionales empleados que no buscan activamente (asistentes del hackathon), ¿cuántos irían a (A) una "sesión de contratación de su nicho" frente a (B) una quedada técnica de su nicho con una opción privada de "abierto a hablar", y cuántos completarían la entrevista del agente en cada caso?

F2. El dolor exacto funde dos poblaciones. "Es la necesidad 1 del candidato vista desde el otro lado" es falso en el kit: quien no recibe respuesta es el activo y junior (R073, R021, R011), y lo que busca la empresa es el senior pasivo (R075, R022). El caso estrella empareja a R075 (pide experiencia en datos clínicos, se queja de CVs que no encajan) con R073 (Junior, sin experiencia en industria). En Madrid, R022 pide seniors y los candidatos son Junior o Intermedio, y lo que piden R004 y R006 es un simulacro con alguien de dentro, no una reunión con un CTO. Si el sistema da un doble sí a R073 con R075, enseña el problema; si no lo da, el titular del pitch se queda sin historia. Hay que elegir un lado.
Pregunta de investigación: en el kit, ¿cuántas parejas de misma ciudad cumplen a la vez la necesidad escrita del contratador (seniority y experiencia de p09 y p11) y la del candidato (p09 y p17)? Si salen menos de 3, el dolor de la empresa no es demostrable con el kit y conviene pivotar al lado candidato o a (b).

### GRAVE

G1. Precio sin evidencia. Nada apoya 50 a 150 € por reunión: el kit mide suscripción mensual con techo de 30 € para 8 de 9 que pagan de su bolsillo, y 6 de 15 solo si paga la empresa. El ancla de 375 € es por empresa en una feria de estudiantes.
Pregunta: con la tarjeta de precio ya prevista, ¿cuántas de 3 a 5 personas que contratan aceptan 50, 100 o 150 € por reunión aceptada con un senior de su nicho, y cuánto pagan hoy por contratación (headhunter, LinkedIn Recruiter)?

G2. La base de pagadores son intermediarios. 8 de 18 contratadores son reclutadores o headhunters, y 6 de los 7 que dicen literalmente "no contestan" también. La propuesta se vende "frente al headhunter" y usa a un headhunter (R151) en la demo. Además "11 de 18" exagera (son 7 literales).
Pregunta: entre los 10 contratadores directos del kit (no reclutadores), ¿cuántos describen el dolor de "no contestan" y cuántos pagarían? Si son 1 o 2, decidir si el cliente es el headhunter (y cobrarle a él) o la empresa.

G3. Falta "por qué ahora", criterio del jurado. Hay material en las notas sin usar: avalancha de candidaturas escritas con IA (Greenhouse [VENDOR], Genbeta), Directiva de transparencia salarial con fecha de transposición 7 de junio de 2026 (estado en España no verificado), obligaciones del Reglamento de IA desde diciembre de 2027.
Pregunta: ¿ha transpuesto España la Directiva (UE) 2023/970 y obliga ya a dar la banda antes de la entrevista? Si sí, es el "por qué ahora", pero también quita valor a la "banda visible" como diferencia. Validar con un experto humano.

G4. El papel de Nova no funciona como se describe. `totalResults` con palabras opcionales no es un recuento; los perfiles vienen anonimizados; el MCP es de solo lectura y no contacta, así que "invita la empresa" significa un InMail en frío fuera del producto. La demo lee resultados guardados, y el jurado puntúa "funciona en directo".
Pregunta: con un criterio MUST (rol y ciudad), ¿cuántos resultados devuelve Nova para "bioinformática clínica, Valencia", qué fracción de los 20 primeros es de verdad bioinformática clínica, y cuántos tienen `isOpenToWork` u `isOpenToOpportunities`?

G5. "Respuesta obligatoria" no se puede prometer. Con tope de 4 por persona y una vacante por empresa, la mayoría de candidatos no recibe ninguna petición y sigue en silencio. Obligar a quien paga a responder con motivo choca con su incentivo, y dar motivos de rechazo tiene riesgo legal (competencia.md: las empresas evitan dar feedback por eso). Validar con un experto humano.
Pregunta: en una simulación con las parejas del kit, ¿qué porcentaje de candidatos recibe al menos una petición? Y a 3 personas que contratan: ¿aceptarían responder en 48 h con un motivo de lista?

G6. Cadena de valor sin dueño. "Dentro de un evento existente" y "el organizador como canal" no dicen qué evento, quién cura el nicho ni qué gana el organizador si paga la empresa.
Pregunta: ¿qué 2 o 3 eventos de nicho reales en Valencia (datos y salud) o Madrid (backend) existen en el primer trimestre de 2027, con cuántos asistentes, y aceptaría alguno una capa de reuniones a cambio de qué?

G7. "Por qué agentes" sigue flojo. La respuesta es "el agente entrevista", pero la evidencia es de otros dominios (GATE) o de evaluación de candidatos de volumen (Jabarian). R075 ya sabe a quién busca; el jurado verá un formulario con chat.
Pregunta: ablación ya prevista, ampliada: sobre las fichas del kit, ¿cuántos campos que cambian la lista corta aparecen solo con la entrevista del agente frente a un formulario de 6 campos?

G8. Diferencia frente a competidores insuficiente. Jack & Jill ya presenta solo si ambos aceptarían y es gratis para el candidato; UC3M ya vende reuniones preseleccionadas por 375 €. La propuesta degrada a función secundaria el mediador sellado, que es la única pieza que nadie enseña en directo.
Pregunta: ¿ofrece Jack & Jill en España revelación condicionada de datos privados (expectativa salarial, empresas excluidas) o solo doble aceptación? Comprobar en su web y en una alta de prueba.

### MENOR

- M1. "No logra cubrir" frente a "tiene dificultades" (78%).
- M2. Coste de LLM calculado para otra escala.
- M3. Sackett aplicado a la ficha de quien contrata.
- M4. Tabla de 8 necesidades más larga de lo que el mecanismo usa.
- M5. Tamaño de sesión de 20 a 40 sin fuente y contra lo que piden R074 y R075.
- M6. R118 citado como candidato que pide banda, cuando es una simulación de un organizador de bodas.
- M7. Pantalla de "reuniones celebradas" que la demo no puede llenar.

## 6. Veredicto

No está lista: quedan 2 FATAL y 8 GRAVE. Los dos FATAL se refuerzan: el lado empresa del dolor no se demuestra con el kit y el mecanismo no llega a quien lo sufre. La salida más barata no es pulir la v1 sino decidir esta tarde entre (i) quedarse con el lado candidato (activo, ghosting, junior) y su pagador débil, o (ii) mover el formato a la quedada de nicho con capa sellada, que recupera (b) y el diferencial demostrable, y usar R074 con R075 como caso estrella. La prueba de F1 (5 a 10 entrevistas con el encuadre A frente a B) y el recuento de F2 sobre el kit se hacen en menos de dos horas.
