# Crítica de propuesta_v4 (12 dic 2026, ronda 4 y última)

Papel: validador en contra. Comprobado contra las notas de esta carpeta, `docs/challenge.md`, el kit (`respuestas.json`, `relaciones.json`, `historial_laboral.json`), los guiones de la v4 (g1 a g6 y `dump.py`, reejecutados con `python3 -I`) y la web: informes XVIII y XX de LHH (PDF descargados y leídos), Estadística de Regulación de Empleo 2024 del Ministerio de Trabajo (PDF leído), página de LHH Career Studio. Kit simulado: sirve para encontrar casos, no para validar. Codificación de casos a mano, un solo lector.

| Resultado | Recuento |
|---|---|
| FATAL | 0 |
| GRAVE | 5 |
| MENOR | 9 |
| Veredicto | Lista con salvedades, si se hacen hoy los cambios mínimos de la sección 6 (casi todos de texto). Sin ellos, el pitch dice al menos dos cosas falsas |

La objeción central en una frase: la v4 dice elegir "dolor primero" pero elige por el pagador, y el dato que justifica al pagador está caducado. El 52% "por contactos" es del informe LHH de 2019; el último informe de la misma LHH (XX, 7 abr 2026, datos de 2025) da un 30% por red (-3 puntos) frente a un 40% por herramientas digitales, y en el kit solo 1 de los 9 casos de "salida forzosa" está claramente dentro del plan obligatorio.

## 1. ¿Es sólido el ranking?

No. La ventaja del 1 sobre el 2 (23 frente a 22) descansa en tres notas infladas:

- D = 5 sin un solo precio (la propia v4 lo admite) y con un comprador que hoy dice tener éxito: LHH publica 5 meses de media y 72% recolocados en 6 meses (XX Informe). La obligación legal es de ofrecer el plan, no de comprar herramientas, y la participación del trabajador es voluntaria. Nota justa: 3.
- K = 3 por "9 de 200": recodificados uno a uno, solo R196 está despedida en una reestructuración y buscando; R125 y R198 salieron tras reestructuraciones pero ya son autónomos (R198 es reclutadora); R197 perdió el empleo por el cierre de su tienda, sin dato de ERE de más de 50; R127, R057 y R034 siguen empleados con rumores o anuncios; R126 tuvo un ERTE (suspensión, no despido: no genera plan de recolocación); R171 ni siquiera está en reestructuración (los socios se jubilan). Nota justa: 1.
- F = 5 "Vigo": la frase del reto es "I don't know what to say or who to write to without being a pest" de un "Process engineer, Vigo" (challenge.md); no habla de despido. R127, la persona del kit que la repite, está empleado, tiene P17 vacía y P19 = No. Nota justa: 3.
- E = 4 apoyado en el 52%: con el 30% actual y la red por detrás del canal digital, 3.

Recalculado: el 1 queda en unos 15 (E3 D3 A2 K1 F3 L3), por debajo del 2 (22, que no toco) y del 3 (20). El 1 no gana por dolor; gana solo si se pesa el pagador por encima de todo, y eso contradice el encargo del equipo ("dolor primero").

¿Dolor mal degradado? Sí, uno que no está en la tabla como fila propia: el coste de pedir ("a quién escribo sin ser un pesado"). g3 da 32 de 200 por regex; leídos, unos 27 hablan de vergüenza o apuro al pedir (falsos positivos: R041, R119 "sin parecer una vendedora", R042, R160, R200 mensajes que no suenen a plantilla) y solo 5 de esos 32 están entre los 9. La tabla trocea ese mismo dolor por pagador y cada trozo parece fino. Lo que el kit dice con fuerza es el dolor horizontal, no el segmento ERE.

Junior y cambio de trabajo: el 4 (junior) está bien puntuado en D (26 de 38 jóvenes que buscan dicen No en P18). El 5 (cambio confidencial) está algo infravalorado en K: 11 por regex de discreción (R023, R031, R045, R052, R057, R071, R083, R112, R129, R139, R155), 5 de ellos pagarían por su cuenta, y es el único dolor donde el nivel "secreto" del mediador es imprescindible. Con K = 3 llega a 19: sigue por debajo del 2, pero por encima del 1 recalculado.

Lo que sí sale reforzado: la unión del 1 y el 3, "profesional sénior en transición, con o sin ERE". El XX Informe dice que la red "adquiere especial importancia en la recolocación del talento sénior" y en directivos y mandos intermedios, mientras que técnicos y staff tiran de portales; y el kit tiene 28 buscadores de 45+ (g5). Puntuación aproximada: E4 D4 A2 K4 F4 L3 = 21.

## 2. Respuestas de la v4, una a una

| # | Respuesta | Veredicto | Objeción más fuerte |
|---|---|---|---|
| 0 | Ranking y ganador | Débil | Ver sección 1: el ganador sale de D, K y F inflados |
| 1 | Dolor exacto: despedido que no sabe a quién escribir | Se sostiene para R196; débil como segmento | Del kit, 1 caso claro. La frase del reto no es de un despedido |
| 2 | Paga la empresa por ley; compra la consultora (LHH) | Débil | Pagador real, presupuesto para una herramienta nueva sin probar, ninguna voz de consultor, y el incumbente ya vende plataforma con IA (sección 3) |
| 3 | Mecanismo y piezas | Débil | El "secreto" estrella (el despido) es justo lo que los contactos necesitan saber; la conversación agente a agente depende de una "bolsa" que no se sabe si existe |
| 4 | Quién paga, cuánto, por qué | Débil | "La red es el canal principal (52%)" es falso con datos de 2025 (30%). Precio desconocido. La cifra de personas sí existe y no se usa |
| 5 | Por qué lo usa la persona y lo paga el cliente | Persona: se sostiene. Cliente: no se sostiene | R196 lo pide literal. Para el cliente, todo es [SPECULATION] |
| 6 | Propuesta de valor | Débil | "Sin contar que te han despedido" choca con R198 P25 ("qué busca y desde cuándo está disponible"); "cuatro conversaciones aceptadas" promete lo que el tope no garantiza |
| 7 | Por qué ahora | Débil | Usa un número de EREs que baja (1.350 a 1.200) como motivo; Greenhouse 86% y la inferencia son ajenos al outplacement |
| 8 | Demo, contrapartidas, alternativa, riesgos | Se sostiene en honestidad, débil en contenido | Panel con 9 donde 8 no están en un plan; cierre de Vigo con un contacto frío cuando hay uno cálido mejor (R198) |

### Comprobación de citas (10)

| Afirmación de la v4 | Comprobado | Resultado |
|---|---|---|
| Plan de recolocación obligatorio, más de 50 afectados, mínimo 6 meses, empresa autorizada, fuera concursales (art. 51.10 ET, RD 1483/2012) | Fuentes secundarias y BOE del RD; el texto consolidado del ET no se pudo leer entero | Correcto en lo esencial. Matiz que falta: obligación de ofrecer; participar es voluntario; coste a cargo de la empresa. Hay doctrina (ADAPT, 2024, solo resumen) que critica el cumplimiento meramente formal. Validar con un experto humano |
| 52% de recolocados por contactos (LHH, 2019) | Law&Trends (XIII Informe) vía notas; XVIII y XX leídos hoy | Cita correcta pero caducada: XVIII (mar 2024, datos 2023) 36%, igualada con portales; XX (7 abr 2026, datos 2025) 30% (-3 p.p.) frente a 40% digital |
| "La red es, según el propio sector, el canal principal" | XX Informe LHH | Falso con datos de 2025 |
| Unos 1.200 despidos colectivos frente a 1.350 en 2023, "sin número de personas" | Estadística de Regulación de Empleo, avance ene-dic 2024 | Coherente (1.163 empresas en 2024), pero el número de personas existe: 37.372 trabajadores afectados por despidos colectivos; en empresas de 50 o más, como máximo unas 24.700 (suma de tramos), y menos dentro de EREs de más de 50 afectados |
| Mayores de 50: 5,6 meses con programa frente a más de 13 | No localizado en el XX leído | No verificado; el XX da 5 meses frente a 10,3 para todos |
| R127 "No sé qué poner ni a quién escribir sin quedar como un pesado" | Kit, P12 | Literal. Pero R127 está empleado, P17 vacía, P19 = No |
| R196 P12 y P17 | Kit | Literales |
| R115, R114, R198 P25 | Kit (g6) | Literales. R198 P25 pide saber "desde cuándo está disponible": contradice el secreto del despido |
| Frase de Vigo del reto | challenge.md | Literal; no menciona despido |
| Mordor: 46% grupal, paquetes en línea por usuario | Nota (informe de pago, global) | No verificable; global, sin España. "El consultor no escala" es inferencia |

### Recuentos del kit recalculados

| Afirmación | Recalculado | ¿Se sostiene? |
|---|---|---|
| 9 de 200 con salida forzosa | Reproduce 9 (lista a mano). En el alcance del plan obligatorio: R196 claro; R125, R197, R198 dudosos; R127, R057, R034, R171 empleados; R126 ERTE | Inflado: 1 claro, 3 dudosos |
| R127, la frase de Vigo hecha persona | 4 lazos: R056 (MSL en Barcelona), R194 (casa rural en Huesca), R128 (junior en Vigo), R198 (excompañera, hace 6-12 meses, confianza No) | La frase sí; el despido no. Y su mejor lazo, R198, busca literalmente "ingenieros de procesos" (P09) y "técnicos sin LinkedIn a través de quien sí los conoce" (P17). La v4 no lo ve y cierra con R146, sin lazo y P19 = No |
| R196: 10 lazos, ninguno de más de un año | Reproduce. 3 en moda o tienda (R111, R114, R115), ninguno en compras; R198 recluta técnicos industriales, no compras de moda | Correcto; la red de R196 no tiene a nadie de lo que busca |
| Red fina de los despedidos | 62 lazos en 9 (6,9 de media), 37 sin R198 (4,6); media del kit 4,15 (415 relaciones x 2 / 200). R125 con 0 | No son más finos que la media; lo fino es la relevancia, no el número |
| 32 de 200 hablan de pesados, súplica o vergüenza | Regex 32; unos 27 tras leer; 5 de los 32 están entre los 9 | Ligeramente inflado y prueba un dolor horizontal, no del segmento |
| 9: 5 No, 1 empresa, 3 sí en P18 | Reproduce | Correcto |
| 10 de 200 piden ayuda con sus propios contactos (P17) | Reproduce; de ellos solo R171 y R196 están en los 9 | Correcto; casi todos fuera del segmento |
| 28 buscadores de 45+ | Reproduce (16 No en P18) | Correcto; es la población que de verdad usaría el kit |
| Contexto | P01: 69 "Empleado/a y buscando cambio", 7 "Buscando empleo" | El kit es de gente con empleo que quiere moverse, no de despedidos |

## 3. Comprador, incumbentes, demo y "por qué IA"

¿Tiene la consultora el dolor y el presupuesto? Presupuesto, sí: la empresa que despide paga por ley y el mercado existe (hasta unas 24.700 personas al año en empresas de 50 o más, según el ministerio). Dolor, no demostrado. LHH se presenta con éxito (5 meses frente a 10,3; 72% en 6 meses; 86% con contrato indefinido o largo) y su propio informe sube el peso del canal digital, no el de la red. Además el 31% de sus participantes de 2025 fueron operarios, el perfil que según LHH menos usa la red. Si el plan se compra como cumplimiento al menor coste [SPECULATION apoyada solo por el resumen de ADAPT], un extra por participante es difícil de vender. Lo que sí apunta a algo: LHH dice que el outplacement crece como "off-boarding responsable" voluntario (Madrid aporta el 47% de los programas individuales), es decir, por marca empleadora y no por la ley. La v4 ancla el pitch en la ley y se pierde dónde crece el mercado.

¿Puede un equipo de hackathon venderle? Con credibilidad, solo como hipótesis: ninguna voz de consultor en las notas, ningún jurado del sector y la prueba de "mensaje a 3 a 5 consultores" no consta hecha.

¿Lo hacen ya los incumbentes? En parte. LHH Career Studio (comunicado del 5 dic 2024) combina coaching con IA (Career Canvas, que sugiere trayectorias y puestos) y seguimiento de candidaturas; la página leída no describe una función de red. Un resumen de búsqueda menciona un agente "Ella" y un "Digital Talent Exchange" con 24.000 responsables de contratación, sin verificar (la página devolvió 429). Right Management escribe que hay herramientas de IA que sugieren con quién conectar, sin producto propio nombrado. Conclusión: el hueco plausible es "activar la red propia con briefs y peticiones aceptadas", no "IA para outplacement", que ya existe. La pregunta "¿por qué LHH no lo hace en un trimestre?" no tiene respuesta en la v4.

¿Demo honesta con el kit? A medias. Bien: "celebradas" vacío y dicho; juez sin veredicto guionizado. Mal: el panel "con los 9" presenta como participantes de un plan a gente empleada o en ERTE; R198 aparece a la vez como participante y como mejor contacto de R196 y de R127; la "bolsa de exrecolocados" es el kit con otra etiqueta y hay que decirlo; la demo usa unos 10 a 15 ids de 200.

¿Conserva profundidad técnica? En código sí; en lo visible baja. La conversación agente a agente queda limitada a una bolsa hipotética, y el mediador sellado se luce con un secreto (el despido) que el receptor necesita para ayudar. Donde el secreto sí carga peso es en el cambio confidencial (dolor 5) o en el sueldo y la urgencia de R196.

¿Está contestado "por qué IA/agentes"? No. Cuarta ronda con la ablación definida y sin resultados. La propia v4 escribe "Una llamada con las dos fichas quizá también lo logre". Las diferencias de los briefs para R115, R114 y R198 salen literalmente de su P25: una plantilla que lea P25 hace lo mismo. El único caso donde un agente aporta algo que un filtro no es leer P09 y P17 de R198 y ver que busca a gente como R127: eso sí es interpretación, y la v4 no lo usa.

## 4. Adornos a cortar y preguntas sin respuesta

Cortar:
- "La red es el canal principal (52%)". Decir: "30% en 2025, y más cuanto más sénior (LHH, XX Informe, abril 2026)".
- "La frase de Vigo hecha persona" para un despedido: R127 está empleado.
- "Panel del consultor con los 9": solo R196 está claramente en un plan.
- "Sin contar que te han despedido" como propuesta de valor para la persona.
- "Cada participante sale con cuatro conversaciones pedidas y aceptadas": son como mucho cuatro, aceptadas si el otro dice sí.
- 1.200 EREs y Greenhouse 86% en "por qué ahora": uno baja, el otro es de otro mercado.
- "32 de 200" como prueba de que la entrevista saca lo que tapa la vergüenza: es un regex sobre texto que ya está escrito.

Tres preguntas del jurado que la v4 no contesta hoy:
1. (Ramón o Cristian) "LHH publicó en abril que la red explica el 30% de las recolocaciones y lo digital el 40%, y que recolocan en 5 meses. ¿Dónde está el problema de la consultora y qué métrica suya movéis?"
2. (Javier) "¿Cuánto paga hoy una empresa por participante y cuánto cobraríais? ¿Por qué LHH, que ya tiene Career Studio con IA, no lo construye?"
3. (Eduardo) "Quitad el agente: una plantilla que lea el P25 del receptor. ¿En qué cambia el mensaje y la aceptación? ¿Lo habéis medido?"

## 5. Clasificación

### FATAL

Ninguna. El pagador existe por ley, la persona del kit (R196) pide exactamente esto y la v4 marca sus especulaciones. Lo que falla se arregla con texto y una prueba corta.

### GRAVE

G1. Dato central caducado: 52% (2019) frente a 30% por red y 40% digital (LHH XX, 2025). Con él, "la red es el canal principal" es falso.
Pregunta: "¿Qué porcentaje de recolocados por red da el XX Informe para directivos y mandos intermedios?" (el XX dice que sube con la seniority; buscar el desglose en el informe completo).

G2. Dolor y presupuesto del comprador sin una sola voz; el incumbente declara éxito y ya vende plataforma con IA.
Pregunta: "A un consultor de recolocación: ¿qué pasa hoy en la sesión de 'activa tu red', cuántos participantes escriben a alguien la primera semana y cuánto cuesta un plan por persona?" Borrador a revisar antes de enviar; confirmar con el equipo antes de cualquier contacto externo.

G3. Población del kit inflada y ranking invertido: 1 caso claro de 9, panel engañoso; corregido, el 1 queda por debajo del 2 y del 3.
Pregunta: "¿Cuántos ids del kit son despedidos o en transición sénior con P19 = Sí?" (de los 28 buscadores de 45+, contar P19 = Sí y usar esa población).

G4. "Por qué IA" sin prueba en la cuarta ronda; los briefs salen de P25 literal.
Pregunta: "En 10 parejas, ¿elige un lector ciego el brief del juez frente a una plantilla con P25, y cambia la decisión del receptor simulado?" Antes del domingo a las 12:00, o decir en el escenario que no está medido.

G5. El secreto del mediador está mal elegido: el despido es lo que el receptor necesita (R198 P25) y lo que tarde o temprano se dice. La pieza técnica más distintiva queda decorativa.
Pregunta: "¿Qué dato de R196 no debe salir nunca y cambiaría la respuesta del receptor?" (sueldo mínimo, hipoteca, urgencia; el despido pasa a "preguntar").

### MENOR

- M1. R127 no es un despedido; la frase del reto no habla de despido.
- M2. R198 es a la vez participante y contacto; recluta técnicos industriales, no compras de moda.
- M3. Cierre de Vigo con R146 (sin lazo, frío) en vez de R198 (excompañera, busca ingenieros de procesos).
- M4. "Por qué ahora" con EREs en descenso y Greenhouse.
- M5. La "bolsa de exrecolocados" es el kit reetiquetado; decirlo.
- M6. 32 de 200 incluye unos 5 falsos positivos y prueba un dolor horizontal.
- M7. Mordor 46% es global y de pago; "el consultor no escala" es inferencia.
- M8. "5,6 frente a 13 meses" no verificado; usar 5 frente a 10,3 (XX).
- M9. "Cuatro conversaciones aceptadas" promete más que el tope.

## 6. Supuesto más débil, argumento en contra, alternativa y veredicto

Supuesto más débil: que a la consultora le falla convertir "activa tu red" en conversaciones y pagaría por persona por arreglarlo. Si es falso, no hay cliente. Comprobarlo: G2, una conversación con un consultor; o preguntar al jurado si conoce a alguien en LHH, Right Management o similar.

Mejor argumento en contra: la v4 dice "dolor primero" pero elige el segmento por el pagador, y el pagador se apoya en un 52% de 2019 que la misma LHH ha bajado al 30%, por detrás de lo digital. En el kit, el segmento es una persona (R196) más ocho que no están en un plan obligatorio. El incumbente presume de recolocar en 5 meses y ya tiene una plataforma con IA. Y la pieza más distintiva del motor, el secreto sellado, protege un dato que el receptor necesita para ayudar.

Alternativa infravalorada: "profesional sénior en transición" (unión de los dolores 1 y 3), con el mismo comprador (consultora de outplacement, programas colectivos e individuales) y Fundación Endesa (Generación SAVIA) como segundo. Por qué se descartó demasiado rápido: la v4 la puntuó por separado y le dio A = 2 por no tener pagador propio, sin ver que el propio XX Informe dice que la red pesa más cuanto más sénior es el perfil y que el outplacement individual voluntario crece. Usa 28 ids del kit en vez de 1 a 4. En contra: sigue sin voz de consultor y sin precio.

Evidencia barata que resolvería la duda: hoy, dos cosas. (1) Una llamada o mensaje a un consultor de outplacement con la pregunta de G2. (2) La ablación de G4 con 10 parejas. Si el consultor reconoce el problema y la ablación favorece al juez, la v4 aguanta. Si no, el pitch debe venderse como herramienta para la persona en transición sénior con el pagador como hipótesis.

### Veredicto: lista con salvedades

Cambios mínimos antes del pitch:
1. Sustituir el 52% por "30% en 2025, más en perfiles sénior (LHH, abril 2026)" y no decir "canal principal".
2. Mercado con dato público: "37.372 personas afectadas por despidos colectivos en 2024; hasta unas 24.700 en empresas de 50 o más" (Ministerio de Trabajo).
3. Población: "transición sénior"; panel con los buscadores de 45+ del kit (o, como mínimo, quitar del panel a los empleados, a R126 y a R198).
4. Secreto: sueldo mínimo y urgencia; el despido, en "preguntar".
5. Cierre de Vigo: R127 con R198, excompañera que busca ingenieros de procesos; decir que R127 aún no está en un plan.
6. Ablación de 10 parejas, o decir en voz alta que no está medida.
7. Nombrar a LHH Career Studio como existente y decir en qué se diferencia.

Qué decir en el escenario con los huecos que quedan (borrador):
- "La ley obliga a ofrecer seis meses de recolocación en despidos colectivos de más de 50 personas: en 2024 fueron hasta unas 24.700. La propia LHH dice que el 30% se recoloca por su red, y más cuanto más sénior. Esa parte depende de la persona, y es la que más cuesta: 'no sé a quién escribir sin ser un pesado'."
- "Las consultoras ya tienen plataformas con IA para el CV y las ofertas. Nosotros hacemos otra cosa: a quién de tu red escribir primero, qué preguntarle y una petición que el otro acepta o no."
- "No sabemos aún cuánto pagaría una consultora por participante. Es lo primero que preguntaremos."
- "El kit es simulado. Hemos medido X en 10 parejas" o, si no se hace: "No hemos medido todavía si el agente gana a una plantilla; así lo mediríamos."

Fuentes web usadas en esta ronda:
- [XX Informe LHH sobre Outplacement, nota de prensa, 7 abr 2026](https://www.adeccogroup.com/-/media/project/adecco-group/spain/ndpxx-informe-lhh-sobre-outplacement-dp.pdf)
- [XVIII Informe LHH sobre Outplacement, nota de prensa, 11 mar 2024](https://www.adeccogroup.com/-/media/project/adeccogroup/Spain%20Content/2024%20Press%20Releases/2024-03-11-NdP_XVIII-Informe-LHH-sobre-Outplacement.pdf)
- [Estadística de Regulación de Empleo, avance enero-diciembre 2024, Ministerio de Trabajo](https://www.mites.gob.es/estadisticas/reg/reg24ene_dic/reg_1_12_2024.pdf)
- [LHH Career Studio, comunicado](https://www.lhh.com/en-us/insights/career-studio-launch)
- [Right Management, job hunting advice: how AI can help](https://right.com/insights/job-hunting-advice-how-ai-can-help) (solo resumen de búsqueda)
- [ADAPT, artículo sobre el plan de recolocación externa](https://ejcls.adapt.it/index.php/rlde_adapt/article/view/1406/1506) (solo resumen de búsqueda)
- [BOE, RD 1483/2012](https://www.boe.es/eli/es/rd/2012/10/29/1483)
- [Law&Trends, XIII Informe LHH (2019)](https://www.lawandtrends.com/noticias/empleo/mas-de-la-mitad-de-las-personas-recolocadas-encuentra-empleo-gracias-a-su-red-de-contactos-1.html) (vía notas)

Legal (alcance del art. 51.10 ET, datos de terceros al importar contactos, responsable y encargado): validar con un experto humano.
