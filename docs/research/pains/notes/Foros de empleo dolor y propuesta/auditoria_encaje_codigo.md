# Auditoría: encaje de propuesta_final con el código real (sáb 12 dic 2026, tarde)

Base comprobada: `main` en a0c4223 (12 dic, 12:07), copia de solo lectura. PRs abiertas a esa hora: #180, #181, #189, #192, #194, #195, #205, #206, #207. Tablero #47: último mensaje 10:45Z ("Live run in production gives 0 matches"). Rutas de fichero relativas a `backend/app/` salvo que se diga otra cosa. Lo que no he podido ejecutar (no hay clave de API en esta copia) va marcado [SPECULATION].

## Resumen

| Tema | Veredicto |
|---|---|
| Afirmaciones de la sección 8 sobre el código | 6 de 9 ciertas; "run_eval no se ha ejecutado" es falsa (hubo una ejecución en #154) y "ask.py ya acepta dicts" es engañosa |
| Mecanismo de la sección 7 | Existen 4 de 7 pasos (turnos, ficha propia, redactor sin baúl, doble sí). No existen `solo_si`, `comprobar_sellado` ni la guarda de edad |
| Demo de la sección 11 | Hoy no se puede hacer tal cual: R141, R170 y R171 no están en el evento; el nombre del evento está en `contracts.py`; no hay pantalla de reuniones en `main` |
| Riesgo mayor no citado | En #154 la conversación completa encontró 0 de 9 positivos y una sola llamada con el baúl, 3 (`docs/part3/README.md:249`). La ablación puede salir en contra |
| Riesgo de equipo | Dos guiones distintos: PR #195 (Emilio: organizador, Nova, 80 eventos) y esta propuesta (Montse, feria industrial). Hay que elegir uno esta noche |

## 1. Afirmaciones de la propuesta frente al código

| # | Afirmación (sección) | Qué hace el código (fichero:línea) | Veredicto |
|---|---|---|---|
| 1 | Los agentes negocian con los stands antes del evento (§1) | Hay conversación entre agentes (`agents/conversation.py:329`), pero "stand" no existe como entidad: R198 es una asistente más, sembrada del kit (`people/seed.py:29-33`) | Parcial |
| 2 | Solo se crea reunión con doble sí (§1, §7.7) | La reunión solo se admite tras `accepted` (`platform/intros.py:121-127`), pero se crea a mano con `POST /intros/{iid}/meeting` (`main.py:547`); en `main` no hay pantalla que la llame (la trae la PR #181) | Parcial |
| 3 | Tope de 4 reuniones por persona (§5, §7.7) | `MAX_PENDING = 4` cuenta peticiones pendientes recibidas (`platform/intros.py:24,45,81`), no reuniones. Con asistentes sembrados la petición se acepta sola y no cuenta | Falsa tal como está escrita |
| 4 | Mandato por voz (§7.1, §11.2) | Existe la entrevista en texto y voz con tres niveles (`interview/routes.py:116-238`, `interview/script.py:14-28`). La voz necesita el worker de LiveKit, "Not verified" (`docs/part4-voice-worker.md:24`); si falla, cae a texto | Parcial |
| 5 | Mandato con su asistente por MCP (§7.1) | `submit_profile` acepta público y `ask` (`platform/mcp_server.py:181-183`) y dice "This version stores no secrets" (`:184`). `card_from_agent` y `person_from_agent` del plan no existen | Parcial |
| 6 | "Preguntar" con `solo_si` (§7.1) | `AgentCard.ask` es `list[str]` (`contracts.py:73`); `ask.py:25-33` solo conserva `text`. La única condición es una frase del prompt: "say only when the other agent asks" (`agents/prompts/agent.v2.md`, sección "What you know") | Falsa (no hay condición en código) |
| 7 | Sellado: sueldo mínimo en tramos y disponibilidad (§7.1) | La entrevista fuerza a `secret` todo lo que lleve "salario/sueldo/salary" (`interview/card.py:58-60`) y pregunta "¿Para cuándo?" (`interview/script.py:18`). Se guarda como texto libre en el baúl, sin tramos ni número | Parcial |
| 8 | El agente del stand lleva puesto, rango y criterios, nunca de edad (§7.2) | No hay campos de puesto ni rango; no hay ninguna regla de edad en agentes, juez ni redactor (búsqueda de "edad/age/joven" sin resultados salvo `agents/grounding.py:42`, que es otra cosa) | Falsa |
| 9 | Turnos estructurados de 4 a 8 (§7.3) | `max_turns=8`, fases por turno (`agents/conversation.py:58-63`), cierre anticipado y plazo de 45 s (`:46-53`) | Cierta |
| 10 | Cada agente ve solo su ficha y su "preguntar" (§7.3) | `own_card_data` (`agents/conversation.py:120-128`): nunca `private_goal` ni `dealbreakers` | Cierta |
| 11 | El código comprueba `solo_si` antes de cada turno (§7.3) | `system_prompt` mete la ficha entera en cada turno (`agents/conversation.py:146-160`) | Falsa |
| 12 | `comprobar_sellado` responde encaja / no encaja / sin dato (§7.4) | No existe. El mediador puntúa cuando la charla ha terminado (`matching/__init__.py:16-38`, `matching/mediator.py:128-131`) | Falsa |
| 13 | Juez: veredicto y una línea de motivo (§7.5) | `Verdict.outcome` y `reasons` existen (`contracts.py:107-117`), pero si el puntuador dice "no" se devuelve sin motivos (`matching/__init__.py:24-25`) y la web pinta "No reason given." (`web/components/results-view.tsx:115`). La PR #205 lo cambia por una frase neutra, no por un motivo | Parcial |
| 14 | Guarda de edad: descarta y marca (§7.5, §11.4) | No existe | Falsa |
| 15 | El redactor no ve el baúl; `leak.scrub` a la salida; solo citas (§7.6) | `write_pair` usa datos públicos y lo dicho (`matching/mediator.py:134-139`); `scrub` en motivo, motivos, citas y pregunta (`matching/__init__.py:33-37`); las citas se filtran con `quotes_in_transcript` (`:36`). Los motivos son texto libre filtrado, no citas | Cierta (con ese matiz) |
| 16 | Doble sí: reunión con hora y mesa (§7.7, §11.5) | Modelo de reunión con `at` y `place` (`platform/intros.py:130-149`); `suggest_meeting` con "Mesa 1, zona central"... (`people/meeting.py:23-31,86`) existe pero nadie la llama | Parcial |
| 17 | Trae tu propio agente: fija el mandato y recoge el brief; el nuestro negocia (§7) | `submit_profile`, `start_matching`, `get_run`, `get_my_brief` (`platform/mcp_server.py:181,235,264,321`); modo A del plan (`backend/docs/byo-agent-plan.md:32`) | Cierta (sin sellado, ver 5) |
| 18 | El doble sí solo suma en la pantalla de sala (§8) | `_double_yes` solo suma al contador (`platform/intros.py:32-34`), pero el doble sí también abre pregunta inicial, revelado de secretos y reuniones (`main.py:489-498, 547-611`) | Parcial |
| 19 | Nadie llama a `suggest_meeting` (§8) | Solo se define en `people/meeting.py:86`; ninguna PR abierta la llama | Cierta |
| 20 | `ask.py` no tiene condiciones (§8) | Cierto en código (`agents/ask.py`); el prompt sí tiene una condición blanda (fila 6) | Cierta |
| 21 | El mediador puntúa al final (§8) | `pipeline.py:431-461`: `converse`, luego `judge`, luego `decide` | Cierta |
| 22 | `submit_profile` no guarda secretos (§8) | `platform/mcp_server.py:184` | Cierta |
| 23 | `run_eval.py` no tiene brazo de una llamada (§8) | `mediator_no_vault` ya es una llamada sobre fichas públicas más `card.ask` (`eval/run_eval.py:77-81`, `matching/mediator.py:81-86,108-116`). Le falta el "preguntar" del baúl y redactar | Parcial |
| 24 | Ni medida de fugas (§8) | No hay métrica de fugas en `eval/`; `find_leaks` existe (`matching/leak.py:11`) | Cierta |
| 25 | Y no se ha ejecutado (§8) | `docs/part3/README.md:249`: ejecución #154, Sonnet 5.5, n=30: `full` 0 de 9 positivos, `mediator_vault` 3 de 9. Las tablas siguen "pending" (`:254-259`) y `eval/README.md` dice "not run yet": la documentación se contradice | Falsa |
| 26 | `AgentCard.ask` es `list[str]` y cambiarlo exige `[decision]` (§8) | `contracts.py:73`; regla en `CLAUDE.md` §1 | Cierta |
| 27 | `ask.py` ya acepta dicts (§8) | Acepta dicts pero se queda solo con `text` (`agents/ask.py:25-33`): un `solo_si` se pierde, y la ficha es `list[str]` antes de llegar a `converse` | Engañosa |
| 28 | Brazos `mediator_no_vault` y `full`, 30 parejas de `pairs.json` (§9) | `eval/run_eval.py:33`; `eval/pairs.json` (30) | Cierta |
| 29 | `leak.scrub` igual en todos los brazos (§9) | La evaluación no llama al redactor ni a `scrub`: mide solo la decisión (`eval/run_eval.py:88-104`) | Falsa hoy (a construir) |
| 30 | `quotes_in_transcript` mide información nueva (§9) | Existe (`matching/mediator.py:142-150`), pero no se usa en `eval/` | Parcial |
| 31 | Panel "Foro Industria y Procesos", stand R198 y empresas de `empresas.json` (§11.1) | El nombre del evento es `DEFAULT_EVENT` en `contracts.py:37-44` y también entra en el prompt del agente (`agents/conversation.py:158`). `EVENTS` crea otro evento (`platform/events.py:8-13`), pero la web solo se une al de por defecto (PR #195, "Known risks"). Nadie lee `empresas.json`. `/admin` lista asistentes y nada más (`web/components/admin-view.tsx`) | Falsa |
| 32 | Mandato de R141 (§11.2) | R141 (Tarragona, 45-54) no entra en la siembra, que es Madrid y 25-44 (`people/seed.py:17,29-33`); no tiene entrada en el baúl (`matching/vault.py:22-23,189-200`). Solo sirve dar de alta una copia en vivo | Parcial |
| 33 | R141 x R198 en directo (§11.3) | No hay endpoint para lanzar una pareja concreta. La lista corta elige 8 de 82 (`matching/shortlisting.py:23,231`), con un máximo de 2 recruiters (`:19`); las plazas fijas solo valen para ids del kit (`:184-206`). R198 sí está sembrada | Parcial, con riesgo |
| 34 | "¿Buscas candidatos o clientes?" saca lo que el stand no escribió (§7.4, §11.3) | Lo de "ingenieros de procesos" de R198 está en P09, que va a `private_goal` (`people/agent_card.py:197`; prompt `people/prompts/agent_card.md`): su agente no lo sabe. Sí sabe "Hiring now" (nivel `ask`, `matching/vault.py:169-174`) | Parcial |
| 35 | R171 x R170 con "directores de 40 años" marcado por el juez (§11.4) | Ninguno de los dos está en el evento (55+). La frase de R170 es una queja sobre sus clientes, está en P09 y por tanto en `private_goal`: su agente no la ve; solo la lee el puntuador | Falsa |
| 36 | Doble sí R141 x R198 con hora y mesa; el secreto no sale (§11.5) | R198 no tiene dueño: la petición se acepta sola (`platform/intros.py:71-80`) y la reunión propuesta se confirma sola (`:144-146`). El revelado a R198 da 409 `no_person` (`main.py:598-599`): el secreto no sale, cierto | Parcial (falta la pantalla) |
| 37 | Nova MCP de solo lectura (§5) | Solo `search_create`, `execute`, `results` (tablero #47, C1; `people/nova.py`) | Cierta |
| 38 | Doble sí iniciado por la persona (§12) | Cualquiera de los dos lados puede pedir (`platform/intros.py:49-57`) | Parcial |

## 2. Lista de construcción de la sección 8, punto por punto

| # | Tarea | ¿Existe ya? | Implementación mínima | Ficheros | Parte (dueño) | Horas | Riesgo para la demo | ¿`contracts.py`? |
|---|---|---|---|---|---|---|---|---|
| 1 | Doble sí con hora y mesa | Backend de reuniones en `main` (`intros.py:130-168`); `suggest_meeting` en `main` sin usar; pantalla de reuniones en PR #181 (verde); nota de contacto en PR #205 (verde). #181 y #205 chocan en `web/components/intros-view.tsx` y `web/lib/api.ts` en cualquier orden (probado en una copia aparte) | En los tres puntos donde un intro pasa a `accepted` (`intros.py:65-68, 74-80, 101-105`), llamar a `people.meeting.suggest_meeting(intro.id, now, taken_from_intros(store.intros.values()))` y guardar un `Meeting` propuesto por quien pidió; si el otro no tiene dueño, `confirmed`. Fusionar #206, luego #181 y #205 resolviendo el choque | `platform/intros.py`, `tests/test_intros.py`, web por las PRs | 4 (Emilio), usa función de la 1 (Juan) | 1,5 + 0,75 del choque | Medio-bajo: toca el cerrojo de intros; #206 también toca `intros.py`, fusionar #206 antes | No |
| 2 | Guarda de edad | No | Una regla en `score.v3.md` y `write.v1.md` ("la edad nunca suma ni resta; nunca es motivo"); un campo interno `age_criterion: bool` en `Score` (modelo de la parte 3, no del contrato); si es cierto, `judge` añade el motivo público "Se ignoró un criterio de edad". Regla igual en `agent.v2.md`. Nada de regex: daría falsos positivos con autodescripciones del propio evento (R031 "con más de 40 años", R115 "10 años", R153 "casi 40 años") | `matching/prompts/*.md`, `matching/mediator.py`, `matching/__init__.py`, `agents/prompts/agent.v2.md` | 3 (Álvaro) y 2 (Zheng) | 1,5 + 0,5 | Medio: cambiar el prompt del puntuador invalida la caché y mueve puntuaciones justo después del "0 matches" | No |
| 3 | `comprobar_sellado` | No | Campo nuevo en `TurnOut` (`agents/conversation.py:84-87`) para pedir la comprobación; función en el baúl que devuelva tres valores; dato numérico sellado en tramos, que hoy no existe (el sueldo es texto libre); inyectar la respuesta en el turno siguiente; mostrarla en la conversación sin romper la web (un `Turn` con un hablante nuevo puede romper `conversation-view`) | `agents/conversation.py`, prompt, `matching/vault.py`, `interview/card.py`, web | 2 y 3 | 5 a 8 | Alto: toca el bucle con plazo de 45 s en todas las conversaciones | No, si se queda interno |
| 4a | `solo_si` en "preguntar" | No | Convención de texto sin tocar el contrato: `"[si: tema] texto"` en `extra["ask"]`; en cada turno, `system_prompt` quita los elementos cuya condición no aparezca en lo que ya dijo el otro agente; el mediador quita el prefijo en `_ask_texts` y `said_in` | `agents/conversation.py`, `agents/ask.py`, `matching/mediator.py` | 2 (Zheng), 3 (Álvaro) | 2,5 a 3 | Medio: cambia el prompt de cada turno | No con la convención; sí si `ask` pasa a objeto |
| 4b | Campos sellados en `submit_profile` | No; `card_from_agent` del plan tampoco existe | Parámetro `secret: list[str]` que pase por la misma validación que la entrevista y escriba en el baúl | `platform/mcp_server.py`, `interview/` | 4 y 3 | 2 a 3 | Bajo para la demo web; medio para el MCP | No |
| 5 | Ablación | Parcial: 4 brazos, ejecución #154 sin tabla publicada | Brazo `one_call_ask` (= `mediator_no_vault` con los `ask` del baúl, unas 20 líneas); recuento de `find_leaks` sobre los turnos de `full` (unas 30 líneas); etiqueta ciega de `pairs.json` por Juan; ejecutar con Sonnet | `eval/run_eval.py`, `matching/mediator.py` | 3 (Álvaro), etiqueta: 1 (Juan) | 2,5 + 0,75 de etiqueta + ejecución [SPECULATION: 30 a 60 min] | Ninguno en la demo; alto en el discurso si sale en contra | No |
| 6 | Juez visible | Parcial: `outcome`, `value_for_a/b`, `score` y `reasons` ya llegan a la web (`platform/runs.py:37`); la web dice "Your agent said no", que confunde agente con juez | Etiqueta "Juez: encaja / no encaja · valor para ti X/5, para la otra parte Y/5 · puntuación N (corte 60)" en `run-view` y `results-view`; para el "no", motivo generado en código con esos números (no filtra nada) | `web/components/run-view.tsx`, `results-view.tsx` (o `matching/__init__.py:24-25`) | Web (Emilio) o 3 (Álvaro) | 1 | Bajo | No |
| 7a | Perfil de prueba fuera de la lista | No hay PR | Borrarlo con `DELETE /profiles/{pid}` y su token, o filtrar nombres que acaben en "(test)" en `_attendee_rows` (`main.py:96-97`) | Operación o `main.py` | 4 (Emilio) | 0,2 | Ninguno | No |
| 7b | Presentaciones desde el chat | PR #189 verde y fusionable | Revisar y fusionar | `platform/mcp_server.py` | 4 | 0,3 | Bajo | No |
| 7c | QR cortado | PR #206 verde y fusionable | Revisar y fusionar | `web/components/live-room.tsx`, `platform/live.py` | 4 | 0,3 | Bajo | No |
| 7d | Panel del organizador | Parcial: `/room/live` muestra personas, conversaciones, "no" y dobles sí (`web/components/live-room.tsx:141`); `/metrics` da ejecuciones y fichas | Nada nuevo: usar `/room/live` como panel | Ninguno | 4 | 0 (nuevo panel: 3 o más) | Ninguno si no se construye | No |
| 8 | Vídeo y dos ensayos | No (decisiones_reunion; plan: vídeo el domingo a las 12:00) | Grabar el camino de la sección 5 en producción, sin modo simulado | Ninguno | Todos | 2 a 3 | Es la red de seguridad | No |

## 3. Lo que ya existe y la propuesta no usa

- Revelado tras el doble sí (`main.py:579-611`, casillas en `web/components/intros-view.tsx:151-189`): cada uno elige qué secreto enseña, y solo a una persona real. Es la respuesta exacta a "el secreto no sale": no sale nunca sin tu permiso, y sale si tú quieres.
- "¿Hay alguien que no debería enterarse?" en la entrevista (`interview/script.py:20-22`) acaba en `do_not_tell`, y la lista corta excluye de raíz a colegas de la empresa actual y a los nombrados (`matching/shortlisting.py:80-93`). Para Montse ("la oficina ha perdido proyectos") es la frase más fuerte del producto: tu agente nunca te sienta con tu propia empresa.
- `yes_if` ("sí, si...") como resultado negociado (`contracts.py:20`, `agent.v2.md`): es negociación de verdad y ya está. La web no lo muestra (ninguna referencia a `yes_if` en `web/`).
- Personas de fuera de la sala desde Nova (`Brief.outside`, `contracts.py:142-154`; `pipeline.py:229`): R141 busca ingenieros que pasaron de petroquímica a farma (P11). Una búsqueda de Nova con eso es una demo directa de Nova como canal.
- Control de fugas por turno contra `private_goal` con frase neutra (`agents/conversation.py:202-235`) y control de afirmaciones sin respaldo (`agents/grounding.py`): el agente no se inventa experiencia.
- Pruebas de inyección (`agents/redteam.py`; PR #180) y textos de otros como datos en el MCP (PR #194).
- Conjunto gold con trampas por tipo, `same_employer`, `wrong_level`... (`eval/gold_pairs.json`, `eval/gold.py`): da una cifra de "falsos positivos evitados" aunque la de acierto no ayude.
- `/metrics` con fichas y tiempos p50/p95 por fase (`platform/runs.py:439-455`): coste por evento para respaldar el precio.
- Correo del brief con la reunión confirmada (`people/brief_email.py`, commit 6cfd3d4).

## 4. Lista recortada que cabe antes del domingo a las 15:30

Supuesto: unas 5 horas esta noche y 3 el domingo hasta la congelación de las 12:00 por persona [SPECULATION sobre la disponibilidad]. Orden por valor para la demo por hora.

| Orden | Qué | Quién | Horas | Por qué va aquí |
|---|---|---|---|---|
| 0 | Decidir un solo guion: #195 o esta propuesta, y una sola persona y un solo pagador | Los cuatro | 0,5 | Sin esto el resto se pisa |
| 1 | Fusionar #206 y #189; quitar el perfil de prueba | Emilio | 0,8 | Cierra tres de los cinco fallos abiertos |
| 2 | Fusionar #181 y #205 resolviendo el choque; reunión automática con `suggest_meeting` al doble sí | Emilio | 2,25 | El paso final de la demo deja de "no llevar a nada" |
| 3 | Juez visible con motivo numérico para el "no" | Álvaro o Emilio (web) | 1 | Cierra "match/no match poco claro" |
| 4 | Pareja de demo garantizada: texto de alta de "Montse (simulada)" a partir de R141 (Juan); variable `DEMO_PICKS=R198` que reserve plaza en la lista corta si R198 es elegible (Álvaro, unas 15 líneas en `shortlisting.py`); tres ejecuciones en producción | Juan, Álvaro | 1,5 | Sin esto R198 puede no salir [SPECULATION] |
| 5 | Guarda de edad en puntuador, redactor y agente | Álvaro, Zheng | 2 | Respuesta legal ante el jurado; en la demo solo se cuenta |
| 6 | Ablación mínima: brazo `one_call_ask`, recuento de fugas, etiqueta ciega, ejecución nocturna | Álvaro, Juan | 3,25 | Da la cifra de la diapositiva 3, sea cual sea |
| 7 | Vídeo de respaldo antes de las 12:00 y dos ensayos | Todos | 2,5 | Plan del propio equipo; hoy no hay ninguno |
| Opcional | `solo_si` con la convención de texto, solo si 1 a 6 están a las 23:00 | Zheng | 3 | Valor real, pero invisible en pantalla salvo que se enseñe |

Cortar o simular con honestidad, y cómo decirlo:

- `comprobar_sellado` en mitad de la charla: cortar. "El mínimo solo lo lee el mediador, al final, y devuelve números, nunca el dato. Comprobarlo durante la negociación con una sola pregunta de sí o no es el siguiente paso."
- Sellado por MCP: cortar. "Por MCP tu asistente manda lo público y lo que solo se cuenta si preguntan; lo sellado entra por la entrevista."
- Panel del organizador nuevo: cortar. Enseñar `/room/live`: "Esto es lo que ve el organizador: conversaciones, cuántos 'no' y cuántos dobles sí. Sin nombres."
- "Foro Industria y Procesos": no renombrar (es `contracts.py`, necesita `[decision]` y dos aprobaciones, y la web no abre otros eventos). "El evento es simulado; los asistentes salen del kit."
- Paso 4 (R171 x R170): cortar; no se puede ejecutar en la aplicación. "El stand nunca filtra por edad; si un criterio de edad aparece, el juez lo ignora y lo dice." Enseñar la prueba si da tiempo.
- Voz: usar la entrevista de texto salvo que el worker esté comprobado en producción.
- Tope: decir "nadie recibe más de cuatro peticiones pendientes", no "cuatro reuniones".
- Aceptación de R198: "Beatriz es simulada, así que su agente acepta por ella; con una persona real, espera su sí."
- Si la ablación sale en contra: las frases de la sección 9 de la propuesta ya sirven. Añadir que en #154 se corrigió el puntuador por eso mismo.

## 5. Camino exacto de la demo hoy y dónde se rompe

Producción según la PR #195: API `https://api-production-710ac37b.up.railway.app`, web `https://nova-agent-networking.vercel.app`.

| Paso | Pantalla | Llamada | Qué se ve | Dónde se rompe hoy |
|---|---|---|---|---|
| 0 | | `GET /health`, `GET /ready` | `mock_parts: []`, estado `done` | Si `mock_parts` no está vacío, todo dice "fake": usar el vídeo |
| 1 | `/` (evento) | `GET /event`, `GET /event/attendees` | Beatriz V. (R198) en la lista | El evento se llama "Claude Community x Nova Hackathon" (`contracts.py:39`); el perfil de prueba aparece (fallo abierto) |
| 2 | `/join` | `POST /profiles` (nombre, `cv_text` de R141, intereses P10 y P11, ofrece P22, consentimiento) | Ficha del agente; `profile_id` `L...` y `edit_token` | R141 no existe como asistente: es una copia en vivo, y hay que decirlo |
| 3 | `/interview/{pid}` | `POST /interviews`, `/turns`, `/finish`, `POST /interviews/{iid}/confirm` | Ficha en tres niveles; sueldo y "quién no debe enterarse" a secreto | Voz sin comprobar en producción (`POST /interviews/{iid}/voice` puede dar 503); usar texto |
| 4 | `/run/{pid}` | `GET /profiles/{pid}/run` (SSE) | Lista corta, turnos en directo, veredicto | R198 puede no salir entre 8 de 82 (sin plazas fijas para ids `L...`; máximo 2 recruiters) [SPECULATION]; "0 matches" en producción a las 10:45Z, regla cambiada a 60 y mínimo 2 a las 11:46 y sin volver a probar; idiomas mezclados (tablero #47) |
| 5 | `/conversations/{cid}` | `GET /conversations/{cid}` | Los turnos | La pregunta "¿candidatos o clientes?" no está garantizada, y la necesidad de ingenieros de procesos de R198 está en `private_goal` |
| 6 | `/results/{pid}` | `GET /profiles/{pid}/matches` (con token) | "Worth meeting" y "Your agent said no" | "No reason given." en los "no" (se arregla en parte con #205; del todo, con la tarea 6) |
| 7 | Botón de petición | `POST /matches/{conversation_id}/request` con `{"by": pid}` | Doble sí al instante: R198 no tiene dueño | Correcto, pero hay que decir que acepta su agente |
| 8 | `/intros/{pid}` | `GET /profiles/{pid}/intros` | Presentación aceptada, primera pregunta | No hay pantalla de reunión en `main`: hace falta `POST /intros/{iid}/meeting` a mano, con `at` y `place`, o fusionar #181. Revelar a R198 da 409 `no_person` |
| 9 | `/room/live` | `GET /event/live` | El contador de dobles sí sube | QR cortado hasta fusionar #206; solo cuenta el evento por defecto |

Ruta de reserva, determinista y sin web: añadir R141 a la siembra (Juan, `people/seed.py`, una lista de ids extra) y ejecutar `python -m app.matching.cli judge R141 R198` en el portátil (`matching/cli.py:50-53`). Hoy falla porque R141 no es asistente y no tiene entrada en el baúl (`matching/cli.py:40-45`).
