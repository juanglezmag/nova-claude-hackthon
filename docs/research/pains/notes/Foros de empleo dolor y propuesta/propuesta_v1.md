# Propuesta v1: dolor, mecanismo y negocio (12 dic 2026)

Fuentes: notas de esta carpeta, `reports/Agentes personales y nicho networking.md` (informe de agentes), `Entrevistas simuladas ideas/sintesis.md` y `docs/nova-mcp.md`. El kit es simulado: "un punto de partida para descubrir problemas, no una validación" (LEEME, citado en datos_kit.md). Sus recuentos ilustran, no prueban.

| Pregunta | Respuesta corta |
|---|---|
| ¿Foros de empleo masivos? | No. El kit casi no los conoce y el miedo a ser visto no tiene evidencia |
| Dolor elegido | Quien contrata un perfil escaso escribe y no le contestan; el candidato que encaja aplica y tampoco |
| Escenario | Sesión de contratación pequeña y curada de un nicho, dentro de un evento existente |
| Agente | Vale por entrevistar a la persona, no por charlar con otro agente |
| Nova MCP | Decide si hay mercado para la sesión y a quién invitar de fuera |
| Paga | La empresa, por reunión aceptada por ambos |

## 1. ¿Qué necesita la gente que busca trabajo?

| # | Necesidad | Fuerza | Evidencia |
|---|---|---|---|
| 1 | Una respuesta, aunque sea un no | Media | 42% sufre ghosting en España, dato LinkedIn vía prensa ([RRHH Digital](https://www.rrhhdigital.com/despedido/793073/ghosting-en-procesos-de-seleccion/)) (dolor_candidatos.md); kit 38 de 112 (datos_kit.md) |
| 2 | Que un humano le escuche antes de filtrarle por edad, título o sector | Media-débil | Edadismo, obstáculo principal para el 57,87% (Infoempleo-Adecco, extracto de búsqueda) (dolor_candidatos.md); kit 49 de 112 |
| 3 | Acceso al mercado oculto | Media-débil | Kit 41 de 112; 6 de 7 consiguieron trabajo por un contacto, 0 por ferias (datos_kit.md) |
| 4 | Saber si merece la pena antes (banda salarial) | Media | Solo el 48% de ofertas de InfoJobs 2025 mostró banda ([Laboral-Social](https://www.laboral-social.com/node/30735)) (dolor_candidatos.md) |
| 5 | Pedir sin sentir que mendiga | Media (literatura) | Se subestima hasta un 50% la probabilidad de un sí ([PubMed](https://pubmed.ncbi.nlm.nih.gov/18605856/)) (informe de agentes); kit 28 de 112 |
| 6 | Saber qué le falta | Débil | Kit 15 de 112; verbatim UH Manoa ([arXiv](https://arxiv.org/html/2509.10717v1)) (dolor_candidatos.md) |
| 7 | Que estén las empresas que le sirven | Débil | 2 de 200 (R128, R189: "todo consultoras") (datos_kit.md) |
| 8 | Que no se entere su empresa | Ninguna en ferias | 10 de 200 en el kit; solo datos generales de ocultación (dolor_candidatos.md) |

## 2. El dolor exacto

Una responsable de datos de una empresa de salud en Valencia (R075) necesita bioinformáticos que "no están buscando" y, cuando les escribe, la toman por "una headhunter más" y no contestan; mientras, una bioinformática en paro de la misma ciudad (R073) lleva "40 candidaturas, 3 entrevistas, 0 ofertas", sin ningún vínculo entre ellas (datos_kit.md).

Por qué este:
- Tiene pagador: 15 de 18 contratadores del kit pagarían (ellos o su empresa) frente a 48 de 112 candidatos (datos_kit.md).
- Tiene la evidencia externa más fuerte: el 78% de las empresas españolas no logra cubrir vacantes (ManpowerGroup 2026, 1.023 empresas, [Forbes España](https://forbes.es/economia/902199/el-78-de-las-empresas-tienen-dificultades-para-hallar-talento-3-puntos-mas-y-por-encima-de-la-media-global/)) (dolor_empresas.md); en el kit, 11 de 18 contratadores dicen que los buenos no contestan.
- Es la necesidad 1 del candidato vista desde el otro lado.
- La discreción queda como función del mediador, no como titular: 10 de 200 no sostiene un mercado.

¿Foros de empleo? No. El buscador del kit tiene 25 a 44 años y empleo (69 "empleado y buscando cambio", 1 estudiante de 112); 2 de 200 mencionan un foro, los dos en negativo (datos_kit.md). El miedo a ser visto en una feria no tiene evidencia (dolor_candidatos.md, Q4). En su lugar: una sesión de 20 a 40 personas sobre un nicho (datos de salud en Valencia, backend en Madrid) dentro de un evento existente, con huecos de 15 minutos acordados. Los dos casos positivos de feria del kit fueron un momento concreto con la contraparte correcta (R060, R097).

Qué se queda de la feria: paga la empresa, como ya paga stands (UC3M 2.950 €) y "encuentros con empresas" (375 €) (quien_paga.md); sala acotada con fecha; reuniones reservadas; el organizador como canal. La feria universitaria queda como alternativa.

## 3. Cómo lo resolvemos

1. Ficha del puesto: el agente entrevista a quien contrata (voz, formulario guiado o su asistente por MCP): requisitos, banda salarial obligatoria (lo pedían R006 y R118, sintesis.md) y 2 o 3 preguntas del puesto. La entrevista estructurada es el mejor predictor (r = .42, Sackett 2022) (mecanismo_y_ia.md).
2. Nova MCP antes del evento (abajo).
3. Ficha del candidato: misma entrevista; niveles público, bajo pregunta y secreto (expectativa salarial, empresas excluidas).
4. Emparejamiento: filtros duros más una llamada estructurada al LLM por pareja, con nombres ocultos y orden aleatorio por los sesgos de nombre y de primera propuesta (mecanismo_y_ia.md).
5. Aclaración: solo si el juez marca una incógnita que bloquea (banda frente a expectativa secreta), el mediador sellado compara y devuelve un veredicto, en 2 o 3 turnos.
6. Tope de 4 peticiones pendientes, visible para quien recibe ("1 de sus 4").
7. Respuesta obligatoria en una ventana, con motivo de una lista [SPECULATION: sin evidencia causal] (mecanismo_y_ia.md).
8. Doble sí: revelación, hueco y brief con primera pregunta. El primer mensaje lo escribe la persona.
9. Pantalla de sala: reuniones aceptadas y celebradas.

| Pieza actual | Decisión |
|---|---|
| Fichas por CV, voz y "trae tu agente" | Se quedan; el agente propio como entrada rápida (informe de agentes) |
| Lista corta, juez, brief | Se quedan; el juez pasa a una sola llamada con rúbrica fija |
| Conversación agente con agente de 6 a 8 turnos | Se recorta a aclaración opcional de 2 o 3 turnos |
| Mediador sellado, doble sí, tope de 4 | Se quedan; el tope es la pieza con más evidencia (Coles, Kushnir y Niederle, [NBER](https://www.nber.org/papers/w16185)) |
| Pantalla de sala | Cambia: reuniones, no conversaciones |
| Nova "gente fuera de la sala" | Crece |

Qué aporta el agente frente a formulario más una llamada: preguntar lo que la persona no había escrito. El LLM que pregunta obtiene preferencias más informativas que el texto escrito (GATE, [arXiv](https://arxiv.org/abs/2310.11589)) y la entrevista por IA estructurada dio un 12% más de ofertas (Jabarian y Henkel, [Chicago Booth Review](https://chicagobooth.edu/review/2026/march/does-ai-beat-humans-recruiting)) (mecanismo_y_ia.md). La conversación entre gemelos aporta poco: rho 0,277, el contraste principal cruza cero y es un contexto de citas ([arXiv 2611.28692](https://arxiv.org/abs/2611.28692)); los agentes eligen la primera propuesta entre el 60 y el 100% de las veces ([arXiv 2510.25779](https://arxiv.org/abs/2510.25779)) (mecanismo_y_ia.md).

Nova MCP, papel mayor:
- Masa crítica: con la ficha del puesto, `search_create` y `search_execute` dicen cuántos perfiles hay en la ciudad y cuántos con `isOpenToWork` o `isOpenToOpportunities`. Si no bastan, no se convoca. Responde a que el cuello de botella es la sala (sintesis.md).
- Invitados: perfiles abiertos fuera de la sala para quien contrata (los "Open to Work" responden un 37% más, LinkedIn [VENDOR], dolor_empresas.md). Invita la empresa; nosotros no contactamos a nadie.
- Límites (nova-mcp.md): solo lectura, tres herramientas permitidas; cada ejecución gasta cuota y en staging falló a los 30 s y tardó 16 s la primera vez, así que se precalienta la noche antes y la demo lee resultados guardados (5 a 7 s); título de búsqueda fijo, nunca objetivos privados en Nova; las personas de Nova nunca tienen agente. Usar perfiles públicos para invitar no está analizado bajo RGPD: validar con un experto humano.

Legal: filtrar candidatos es probablemente alto riesgo (Anexo III del Reglamento de IA, desde el 2 dic 2027) (mecanismo_y_ia.md). Validar con un experto humano.

## 4. ¿Quién paga, cuánto y por qué?

La empresa, por reunión aceptada por ambos: el doble sí la hace verificable (quien_paga.md). Anclas: encuentros UC3M 375 € + IVA, stand UC3M 2.950 €, UB 550 a 700 €; headhunter 20 a 33% del salario ([Factorial](https://factorial.es/blog/headhunting-o-que-e/)); Jack & Jill 10% del primer año [VENDOR]; Grip vende paquetes de reuniones a expositores (quien_paga.md, competencia.md). Precio a probar: 50 a 150 € por reunión o 375 € por empresa y sesión [SPECULATION]. Coste de LLM estimado en unos 550 $ por feria de 3.000 candidatos [SPECULATION] (quien_paga.md). El candidato no paga: 64 de 112 dicen No (datos_kit.md).

## 5. ¿Por qué una persona nos usaría?

- Frente a LinkedIn: "Open to Work" lo ven los jefes (R112) y trae ofertas irrelevantes (R028, R052) (datos_kit.md). Aquí lo secreto no sale hasta el doble sí.
- Frente a Jack & Jill: ya presenta solo si ambos aceptarían (competencia.md). Diferencia, estrecha: hueco con fecha en una sala, banda visible, respuesta obligatoria.
- Frente a la feria: sabe antes quién encaja, en vez de "aplica en nuestra web" y un 48,8% con poca o ninguna confianza en el seguimiento ([arXiv](https://arxiv.org/html/2509.10717v1)) (dolor_candidatos.md).

## 6. ¿Por qué una empresa nos usaría?

- Frente al headhunter: paga por reunión, no un porcentaje del salario.
- Frente a Handshake o encuentros UC3M: allí solo filtra la empresa; nadie filtra para el candidato ni hay revelación sellada (competencia.md).
- Frente a Paradox: optimiza el embudo de volumen de la empresa (competencia.md).
- Frente a Nova Recruiter solo: más alcance agrava el exceso de volumen (dolor_empresas.md) y los mensajes se ignoran (R167: "escribo a 50 desarrolladores y me contestan cinco"). Aquí llegan candidatos que ya dijeron sí. Riesgo: que Nova lo construya [SPECULATION].

## 7. Propuesta de valor

- Candidato: "Reuniones con empresas que ya dijeron que sí, con la banda salarial delante y una respuesta segura."
- Empresa: "Pagas solo por conversaciones con candidatos escasos que ya aceptaron, no por pilas de CV."
- Pitch: "Quien contrata escribe y nadie contesta; quien busca aplica y nadie contesta. Preguntamos a cada uno lo que necesita, comprobamos en secreto que el interés es mutuo y solo entonces les damos una reunión."

## Demo con ids del kit (datos_kit.md)

1. Valencia: R075 crea la ficha; Nova (precalentado) cuenta bioinformáticos de salud abiertos en Valencia y propone invitados.
2. R073, R074, R010, R011: lista corta, aclaración sellada de banda con R074, doble sí con R073, brief y hueco.
3. Madrid: R022 con R004, R005, R006, R021 (R022 pide seniors y R004 y R021 son junior: sirve para enseñar un "no" con motivo); R151 con R153.
Todo etiquetado como datos simulados.

## Tradeoffs

- Nicho curado: mejor encaje y medible, pero poco volumen y dependencia del organizador.
- Recortar la charla entre agentes: más barato y auditable, pero menos vistoso.
- Más Nova: alcance y encaje con el anfitrión, pero latencia, cuota y la duda de si Nova lee a los candidatos.

## Alternativa

Complemento para ferias universitarias vendido al organizador (como Grip): lista previa y brief por 300 a 500 €, junto a los 375 € de UC3M (quien_paga.md). Pro: distribución y precio anclado. Contra: estudiantes casi ausentes del kit y servicios de empleo acostumbrados a herramientas gratuitas (JobTeaser).

## Hipótesis más arriesgadas y prueba barata este fin de semana

| Hipótesis | Prueba |
|---|---|
| Una empresa paga por reunión aceptada | Tarjeta de precio a 3 a 5 personas que contratan o de Nova en el hackathon; contar síes y precio |
| Personas reales dan su información privada y responden a tiempo | 5 a 10 asistentes hacen la entrevista; contar quién rellena el nivel secreto y quién responde en la ventana |
| La aclaración entre agentes cambia algo frente a una llamada | Ablación sobre parejas del kit con y sin ronda; si la lista o el brief apenas cambian, se elimina |
