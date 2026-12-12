# Propuesta v4: primero el dolor (12 dic 2026)

Recuentos con `python3 -I` en `/private/tmp/claude-501/s/202865365645/scratchpad/loop6/` (g1 a g6, `dump.py`). "Salida forzosa" y "red en otro sitio" codificados a mano, un solo lector. Kit simulado: encuentra casos, no valida (datos_kit).

## Paso 1. Todos los dolores, puntuados

Escala 1 a 5. E evidencia independiente; D dinero en juego; A alcanzable (usuario y pagador, finde y piloto); K kit; F frase del reto; L lecciones de las críticas (misma población sufre y se alcanza; pagador con dinero en juego; "por qué IA" con prueba).

| # | Dolor | E | D | A | K (recuento, fuente) | F | L | Total |
|---|---|---|---|---|---|---|---|---|
| 1 | Despedido en reestructuración que debe "activar su red" | 4 | 5 | 2 | 3 (9 de 200, 2 en Vigo; g1, g2, g5) | 5 Vigo | 4 | 23 |
| 2 | Migrante o retornado con la red en otro sitio | 4 | 3 | 3 | 4 (15 de 200; g1, dump) | 5 Málaga | 3 | 22 |
| 3 | Mayor de 45, red caducada | 4 | 3 | 2 | 4 (28 buscadores de 45+; g5) | 4 | 3 | 20 |
| 4 | Junior activo al que no contestan | 3 | 1 | 4 | 4 (38 codificados; datos_kit) | 4 Barcelona | 2 | 18 |
| 5 | Cambio de trabajo confidencial | 2 | 3 | 3 | 2 (10; datos_kit) | 5 Zaragoza | 3 | 18 |
| 6 | Joven sin red familiar | 3 | 2 | 4 | 1 (9 de 18-24, 2 estudiantes; datos_kit) | 4 Sevilla | 2 | 16 |
| 7 | Ruta cálida hacia alguien de dentro | 3 | 2 | 3 | 2 (19 de 112 con ruta; critica_v2) | 4 | 2 | 16 |
| 8 | Directivo inundado de mensajes fríos | 3 | 2 | 4 | 2 (13 de 20; pagador_asistente_normal) | 3 | 2 | 16 |
| 9 | Contratador sin acceso al senior pasivo | 4 | 4 | 3 | 1 (1 pareja estricta; kit_vuelta2) | 1 | 2 | 15 |
| 10 | Autónomo que vive de recomendaciones | 1 | 2 | 3 | 4 (41 autónomos, sin contar dolor; g5) | 2 | 2 | 14 |
| 11 | Asistente de a pie en grandes eventos | 2 | 3 | 3 | 1 (2 de 180; pagador_asistente_normal) | 3 Madrid | 2 | 14 |
| 12 | Oficios y hostelería, boca a boca | 3 | 3 | 2 | 1 (unas 3 filas: R136, R137, R198) | 2 | 2 | 13 |
| 13 | Vuelta tras una pausa de cuidados | 2 | 2 | 2 | 1 (4 por regex; g1) | 2 | 2 | 11 |
| 14 | Inversor que tría a mano en ferias | 2 | 4 | 1 | 1 (13 ofrecen invertir o asesorar; critica_v3) | 1 | 2 | 11 |
| 15 | Comprador alojado con citas inútiles | 2 | 4 | 1 | 1 (R104; critica_v3) | 1 | 2 | 11 |
| 16 | Parejas de Gravity que no se celebran | 1 | 1 | 5 | 2 (14 mencionan Nova; critica_v3) | 1 | 1 | 11 |
| 17 | Movilidad interna en gran empresa | 1 | 3 | 2 | 1 (R136) | 2 | 1 | 10 |

Fuentes de E y D: dolores_ojos_nuevos (1-3, 6, 12, 13, 17); dolor_candidatos, dolor_empresas, datos_kit (4, 9); critica_v2, linkedin_competidor (7); huecos_vuelta2 (8); asistente_de_a_pie, pagador_asistente_normal (11); programas_premium, dolor_premium, critica_v3 (14-16).

Ganador: el 1. Es el único dolor donde un tercero ya está obligado por ley a pagar por esa misma persona, y la red es, según el propio sector, el canal principal de vuelta al trabajo; el kit tiene la frase de Vigo hecha persona.
Segundo: el 2, con la frase de Málaga literal en el kit (R013), pero con pagador público y lento.

El motor encaja mejor que en rondas anteriores, no entero: sala, evento y Nova como cliente sobran.

## Paso 2. El dolor ganador

### 1. El dolor exacto

Alguien a quien despiden en una reestructuración, o que lo ve venir, oye "activa tu red" y no sabe a quién escribir primero ni cómo pedir sin sonar a súplica, porque su red era la empresa.

- Ley: plan de recolocación externa obligatorio en despidos colectivos de más de 50 trabajadores, al menos seis meses, con empresa autorizada (art. 51.10 ET y RD 1483/2012, dolores_ojos_nuevos §1; validar con un experto humano).
- Canal: el 52% de los recolocados encontró trabajo por sus contactos (LHH, 2019, [VENDOR], dolores_ojos_nuevos §1).
- Kit (g6, dump): R196, despedida en septiembre "en una reestructuración del grupo", P12 "Pedir ayuda. Escribir 'estoy buscando' me cuesta la vida", P17 "Que me ayude a escribir a mis contactos sin que suene a súplica, y me diga quién está contratando en compras antes de que salga la oferta". R127, ingeniero de procesos en Vigo con prejubilaciones anunciadas: "No sé qué poner ni a quién escribir sin quedar como un pesado". Es casi la frase de Vigo del reto (challenge.md). R125: "mis contactos son todos de la misma empresa".

### 2. Cliente que paga y usuario

- Paga la obligación: la empresa que hace el despido colectivo (dolores_ojos_nuevos §1).
- Compra la herramienta: la consultora de recolocación autorizada. Nombre que permiten las notas: LHH (Lee Hecht Harrison, del grupo Adecco), que publica los informes citados (dolores_ojos_nuevos §1). Para mayores de 50 sin despido colectivo, Generación SAVIA de Fundación Endesa (§2) [SPECULATION como comprador].
- Usuario: la persona y su consultor, que no escala: la recolocación grupal tiene el 46% del mercado (Mordor, [VENDOR], §1) [SPECULATION sobre el efecto].

### 3. Cómo lo resolvemos

Mecanismo: entrevista de voz; separación en público, preguntar y secreto; orden de a quién escribir primero entre sus contactos y la bolsa de exrecolocados de la consultora [SPECULATION: que exista]; brief por contacto (quién, por qué, primera pregunta) según lo que hace contestar a cada uno; tope de 4 peticiones abiertas.

| Pieza | v4 |
|---|---|
| Ficha (CV, entrevista de voz, asistente propio por MCP) | Se queda. La entrevista saca lo que no se escribe: el despido, la urgencia, cómo traducir la experiencia (8 de 200 lo piden en P17, 7 no pagarían; g3) |
| Lista corta | Cambia: contactos propios y bolsa de la consultora, no asistentes a un evento |
| Conversación agente a agente | Solo con contactos de la bolsa; con los de fuera queda el mensaje |
| Juez y brief | Se quedan; el brief es el producto |
| Mediador sellado | Se queda con uso claro. Público: "busco compras en retail en Madrid". Preguntar: "¿hay algo en compras en tu empresa?". Secreto: el despido, la hipoteca, el sueldo mínimo |
| Doble sí y tope de 4 | Se quedan: señal escasa (mecanismo_y_ia §1) y respuesta a "sin ser un pesado" |
| Pantalla de sala | Pasa a panel del consultor: peticiones, aceptadas, celebradas |
| Eventos | Se cortan |

Qué añade la IA frente a formulario y una llamada: la entrevista saca lo que la vergüenza tapa (32 de 200 hablan de pesados, súplica o vergüenza; regex sin lectura fila a fila, g3) y el brief cambia según el receptor. En la red de R196, R115 pide "algo concreto de la tienda o de la marca", R114 "dos líneas: quién eres y qué quieres", R198 "qué busca y desde cuándo está disponible" (g6). Una llamada con las dos fichas quizá también lo logre: hay que medirlo.

Prueba (esta noche, antes del domingo 12:00): los 9 de "salida forzosa" con sus 5 mejores contactos, hasta 45 parejas. (a) Formulario de 6 campos y una llamada; (b) entrevista, juez, brief y comprobación previa. Claude interpreta al receptor con su fila y su P25 (`prompt_entrevista.txt` si P19 = Sí); se mide "acepto 20 minutos" y un lector ciego elige mensaje. Si (b) no gana, se corta la conversación agente a agente. Riesgo: Claude juzga a Claude, y 45 parejas solo muestran diferencias grandes.

Nova no es el cliente. Su MCP es de solo lectura, anonimizado y `totalResults` no es un recuento (nova-mcp.md; critica_v1 G4). Papel opcional: sugerir puestos y empresas donde trabaja gente con ese perfil; fuera de la demo si mete latencia (16 s, cortes a 30 s; nova-mcp.md).

### 4. ¿Quién paga, cuánto y por qué?

- Quién: la empresa que despide, por ley, a través de la consultora (dolores_ojos_nuevos §1; validar con un experto humano).
- Cuánto: no hay precio público por persona (dolores_ojos_nuevos §1, Gaps). Contexto: unos 1.200 despidos colectivos el año previo a mayo de 2025, frente a 1.350 en 2023, sin número de personas (LHH, [VENDOR], §1). Precio por participante: [SPECULATION]; es la primera cifra que pedir.
- Por qué: el sector dice que la red es el canal principal (52%) y que con programa los mayores de 50 tardan unos 5,6 meses frente a más de 13 ([VENDOR], §1). Más recolocaciones por contacto y por consultor es lo que vende la consultora [SPECULATION].
- La persona no paga, y el kit cuadra: de los 9, 5 dicen No en P18, 1 solo si paga la empresa, 3 sí (g5).

### 5. ¿Por qué lo usaría la persona? ¿Por qué lo pagaría el cliente?

- Persona: lo pide con sus palabras (R196; R179: "retomar el contacto sin que parezca que solo escribo para pedir trabajo"; 10 de 200 piden en P17 ayuda con sus propios contactos, g2), y el secreto no sale sin su sí.
- Cliente: ya paga seis meses por ley; convertir "activa tu red" en peticiones aceptadas y medidas por participante es un dato que hoy no tiene [SPECULATION].

### 6. Propuesta de valor

- Persona: "Te decimos a quién escribir primero y qué preguntarle, sin contar que te han despedido."
- Consultora: "Cada participante sale con cuatro conversaciones pedidas y aceptadas, y tú lo ves."
- Pitch: "La ley ya paga seis meses para recolocar a quien despiden; nosotros lo convertimos en conversaciones con su red."

### 7. Por qué ahora

- Mayo de 2025: unos 1.200 despidos colectivos al año (LHH XIX, [VENDOR], dolores_ojos_nuevos §1).
- Junio de 2025: el 55,4% de los mayores de 50 que buscan lleva más de un año (Fundación Adecco, §2); los mayores de 45 son el 58,3% del paro registrado (SEPE 2025, §2).
- 2025: llegan paquetes de recolocación en línea con precio por usuario (Mordor, [VENDOR], §1).
- 2026: el 86% de los empleadores cambió su proceso por candidaturas falsas o hechas con IA (Greenhouse, [VENDOR], huecos_vuelta2 §1): la candidatura en frío pierde y el contacto gana [SPECULATION].
- 2 dic 2027: Anexo III del Reglamento de IA para empleo (huecos_vuelta2 §1). Es un riesgo, no un motivo: la herramienta ayuda al candidato y no filtra para el empleador; validar con un experto humano.

### 8. Demo, contrapartidas, alternativa y riesgos

Demo (5 minutos):
1. Ficha de R196 por entrevista de voz (P19 = Sí, interpretable con `prompt_entrevista.txt`); el despido, en secreto.
2. Lista corta de sus 10 lazos (g6); el juez ordena en directo, sin veredicto guionizado (critica_v3). Plausibles: R198 (reclutadora, confianza Sí), R115 y R111 (moda, ofrecen presentar), R114 (contrata, pero en tienda).
3. Briefs para R115 y R198, distintos según su P25.
4. Doble sí con un contacto de la bolsa por el nivel preguntar; el secreto no sale.
5. Panel del consultor con los 9 (R034, R057, R125, R126, R127, R171, R196, R197, R198); "celebradas" vacío, y se dice.
6. Cierre en Vigo: R127 apunta a Astimar (E028), donde trabajó R146 en eólica marina, que ofrece presentar (g4). Un filtro por empresa también lo encuentra; la IA solo aporta mensaje y traducción de la experiencia, por probar.

Contrapartidas: comprador concentrado que puede hacerlo dentro (dolores_ojos_nuevos, cruce final); red de los despedidos fina en el kit (R125 sin lazos, R196 sin lazos de más de un año; g2), así que pesa más la bolsa que el grafo; ninguna voz de consultor en las notas. A cambio: pagador obligado y población que sufre y no paga, coherentes.

Alternativa (el segundo): migrantes o retornados que reconstruyen la red (dolores_ojos_nuevos §3). R013 es la frase de Málaga ("Allá tenía una red de 15 años; acá nadie sabe quién soy") y R001 la de Sevilla. Mismo mecanismo; paga el FSE+ vía itinerarios de entidades sociales, sin importe público, y 9 de los 15 dicen No en P18 (g1). Más historia social, compra pública más lenta.

Tres supuestos más arriesgados y prueba más barata este fin de semana:

| Supuesto | Prueba |
|---|---|
| Al consultor le falla convertir "activa tu red" en peticiones, y su empresa pagaría por persona | Sábado: borrador de mensaje (revisar antes de enviar) a 3 a 5 consultores de recolocación: qué pasa hoy en esa sesión y cuánto cuesta un plan por persona. Preguntar al jurado si conoce a alguien |
| La IA mejora la aceptación frente a formulario y una llamada | Ablación de las 45 parejas, esta noche (sección 3) |
| Alguien recién despedido cuenta la verdad a un agente y envía el mensaje | 3 asistentes que hayan pasado por un despido o un ERTE: 10 minutos de entrevista de voz; ¿la terminan, marcan algo como secreto, enviarían el borrador? |

Legal, a validar con un experto humano: alcance del art. 51.10 ET (más de 50 afectados; fuera las empresas en concurso); datos de terceros no usuarios al importar contactos; responsable y encargado del tratamiento entre consultora y plataforma.
