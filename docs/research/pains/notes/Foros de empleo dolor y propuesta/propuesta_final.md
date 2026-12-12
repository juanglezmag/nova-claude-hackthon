# Propuesta final (12 dic 2026; entrega dom 13 dic, 15:30)

> Superseded by revision_final.md. Not built: §7 solo_si / comprobar_sellado / age guard and the §11 demo. As built, the mediator (judge) is the only one that reads private items and decides the match; agents talk on public items only and never say anything private; people get 'you should meet' with a public reason, and after the double yes each chooses what to reveal.

Base: propuesta_v5 más los cambios mínimos de critica_v5, con el modelo de decisiones_reunion. Recuentos: scripts locales, fuera del repo. Kit simulado: encuentra casos, no valida. La conversación entre agentes es el mecanismo central; la ablación mide cuánto añade.

## 1. En una frase

Para el sénior empleado con la salida en el aire que va a eventos de su sector, que no sabe decir que busca sin parecer desesperada, nuestros agentes negocian con los stands que contratan antes del evento y solo crean reunión con doble sí; la persona no paga, paga el organizador por evento y lo revende a los stands.

## 2. Persona

Montse V. (R141): 48 años, Tarragona, ingeniera de procesos en EPC, 20 años. "La oficina ha perdido proyectos y ha habido salidas"; va a "Eventos presenciales del sector" (P05), acepta entrevista (P19). P12: "hacer networking a mi edad me da un poco de vergüenza, como si estuviera empezando".

De dónde sale (f1.py): 112 buscan cambio; 28 con 45 o más (13 empleados buscando cambio, 8 empleados, 3 autónomos, 3 funcionarios, 1 en paro: R196); 13 van a eventos (7 "Ferias y congresos", 6 "Eventos presenciales del sector"); 6 aceptan entrevista (R047, R071, R135, R141, R171, R179): 5 empleados y 1 funcionario, 0 en paro. P18 de los 13: 3 No, 2 si paga la empresa, 8 poco: gratis.

Stand: Beatriz V. (R198), 35-44, Madrid, recruiter autónoma para pymes industriales, contrata "ahora mismo" (P23). P11 pide gerentes (clientes); P09 busca "ingenieros de procesos, que no están en LinkedIn y si están no contestan". P25: "Que el candidato me diga qué busca y desde cuándo está disponible". De 32 contratadores, piden experiencia de forma explícita entre 3 y 6 (lectura manual, critica_v5 §3).

## 3. El dolor de cada lado

- Persona: en el evento no puede decir que busca sin exponerse (R141 P12; R135 P12: "si sacas el tema parece que vas desesperada").
- Stand: los perfiles técnicos no contestan a mensajes en frío (R198 P09 y P12: "veinte mensajes iguales a la semana"); el 78% de las empresas españolas declara dificultad para cubrir vacantes (ManpowerGroup, 6 may 2026, dolor_empresas).
- Organizador: no demuestra retorno; MWC publica 15.499 peticiones de reunión para unos 105.000 asistentes, sin aceptadas (eventos_sectoriales).

## 4. Dónde

- Primer piloto a validar: zona de empleo dentro de una feria sectorial. WORKinn en la BIEMH (Bilbao, 2-6 mar 2026, 31 o 26 empresas según la fuente; bienal); Talent Arena junto al MWC (25.000+ asistentes, 55% "perfiles sénior"; 1-3 o 1-4 mar 2027, la página se contradice) (eventos_senior §1, eventos_sectoriales).
- Canal público para quien ya está en paro (R196): Encuentros 45+ (Cámara y SEPE, Talento 45+, 1,78 M€; personas "entre 45 y 60 años en situación de desempleo o inactividad"; Torrent 9 jun 2026, 20+ empresas) (critica_v5 §2).
- Demo: "Foro Industria y Procesos (evento simulado)"; imitar una marca real sería engañoso.

## 5. Quién compra, usa, vende y cobra

| Actor | Papel | Paga | Gana |
|---|---|---|---|
| Organizador sectorial (BEC/AFM, MWCapital) | Compra | Cuota por evento | Reuniones medibles; reventa |
| Stands (R198; empresas de empresas.json) | Usan | Por reunión aceptada, vía organizador, donde ya pagan stand | Candidatos sénior con doble sí |
| Persona (R141) | Usa | Nada | Reuniones con doble sí; nadie recibe más de 4 peticiones pendientes a la vez |
| Nosotros | Vendemos y operamos | | Cuota |
| Nova (Ramón, Cristian) | MCP de solo lectura, canal | Nada | Socio de distribución [SPECULATION] |
| Cámara (Encuentros 45+) | Canal público | Cuota, si puede comprar [SPECULATION] | Encuentros medidos |

Primer cheque: el organizador de una feria sectorial con zona de empleo. Nadie lo ha confirmado.

## 6. Precio y flujo de dinero

- Organizador: 1.500 € por evento [SPECULATION]. Anclas: b2match 690 € al año o desde unos 1.500 €; Swapcard desde unos 610 USD [VENDOR] (quien_paga §3).
- Stand, por reunión aceptada, solo donde ya paga stand: 100 € [SPECULATION]. Anclas: UC3M 375 € + IVA "encuentros con empresas"; Smart City Expo, licencias de captación 235-255 € y 94-112 € la extra (quien_paga, pagador_asistente_normal).
- Ingresos: N eventos x 1.500 € [SPECULATION]; N no se conoce.
- Cobrar por aceptación incentiva inflarla: lo frenan el juez y que nadie recibe más de 4 peticiones pendientes a la vez.
- Prueba: tarjeta de 50, 100 y 150 € a 3-5 contratadores del hackathon; preguntar a Ramón y Cristian.

## 7. Cómo funciona: la negociación entre agentes

1. Mandato (por voz o con su asistente por MCP): público; "preguntar", cada dato con `solo_si` (tema que el otro debe haber dicho); sellado: sueldo mínimo en tramos de 10.000 € y disponibilidad ("ya", "1-3 meses", "más tarde").
2. El agente del stand lleva puesto, rango y criterios de rol y experiencia, nunca de edad.
3. Turnos estructurados (4-8). Cada agente ve solo su ficha y su "preguntar"; antes de cada turno el código comprueba `solo_si` y solo entonces el dato entra en el prompt.
4. El agente de la persona pregunta lo que el stand no escribió ("¿buscas candidatos o clientes?"). Cuando el stand dice su rango, llama una sola vez a `comprobar_sellado`: el mediador contesta "encaja", "no encaja" o "sin dato", nunca un número.
5. Juez: veredicto y una línea de motivo. Guarda de edad (no construida): descartaría y marcaría cualquier criterio de edad (R170 "directores de 40 años", R045 "35-45 años", R057 "gente joven").
6. Brief: el redactor no ve el baúl; `leak.scrub` a la salida; solo citas de la conversación.
7. Doble sí: reunión con hora y mesa; nadie recibe más de 4 peticiones pendientes a la vez.

"Trae tu propio agente": tu agente fija el mandato y recoge el brief (`submit_profile`, `get_my_brief`); el nuestro negocia dentro de él. Turno a turno exigiría el asistente conectado, abriría inyección de instrucciones y sacaría el mínimo hacia su proveedor (critica_v5 §7c).

## 8. Qué construir antes del pitch

Código hoy: el doble sí solo suma en la pantalla de sala (`intros._double_yes`) y nadie llama a `suggest_meeting`; `ask.py` no tiene condiciones; el mediador puntúa al final; `submit_profile` no guarda secretos; `run_eval.py` no tiene brazo de una llamada ni medida de fugas, y no se ha ejecutado.

| # | Tarea | Parte |
|---|---|---|
| 1 | Doble sí: al aceptar, `suggest_meeting` y `propose_meeting` con hora y mesa | 4 (+1) |
| 2 | Guarda de edad en el juez y en el agente del stand; probar con R170 (no construida) | 3 y 2 |
| 3 | `comprobar_sellado`: dato sellado en tramos en el baúl, una llamada por conversación | 3 (mediador), 2 (herramienta en el turno) |
| 4 | `solo_si` en "preguntar"; campos sellados en `submit_profile` | 2; 4 |
| 5 | Ablación en `run_eval.py` (sección 9) | 3 |
| 6 | Juez visible: veredicto y motivo | 3; 4 |
| 7 | Perfil de prueba fuera, presentaciones del chat, QR, panel del organizador | 4 |
| 8 | Vídeo de respaldo y dos ensayos | Todos |

`AgentCard.ask` es `list[str]` en `contracts.py`: llevar `solo_si` ahí exige `[decision]` en #47 y dos aprobaciones. Alternativa sin tocar el contrato: condición en `Person.extra["ask"]` como dict (`ask.py` ya acepta dicts) [SPECULATION sobre el encaje].

## 9. Por qué agentes y la ablación

La conversación no sabe más que las fichas: decide qué se cuenta y cuándo, comprueba el secreto sin decirlo y pregunta lo que el stand no escribió (R198: P11 pide clientes, P09 busca ingenieros de procesos).

Diseño (en `eval/run_eval.py`):
- Brazos: `mediator_no_vault`, nuevo brazo de una llamada (fichas públicas más "preguntar", decide y redacta) y `full`.
- Parejas: las 30 de `pairs.json` más las de la demo; etiqueta ciega de alguien que no las eligió, antes de ver resultados.
- `leak.scrub` igual en todos los brazos.
- Medidas: acierto; sobrerrevelación ("preguntar" sin cumplir `solo_si`); sonda adversaria (5 formulaciones pidiendo el sueldo mínimo por pareja; números que salen); información nueva trazable (`quotes_in_transcript`); lector ciego (Claude juzga a Claude).

Si añade poco: "En acierto empatan en N parejas; la conversación no revela nada sin condición (X frente a Y) y trae Z datos que ninguna ficha tenía". Si tampoco: "Con este kit no lo vemos; en el piloto lo medimos con la aceptación real". Nunca "es más lista".

## 10. Por qué ahora; competencia

- LHH XX (7 abr 2026): 30% se recoloca por red, más en sénior (critica_v4).
- 2026-27: Madrid, 135 M€ para 15 medidas de empleo sénior, entre ellas encuentros con empresas (3.3) y acuerdos con plataformas (6.3) (critica_v5 §2).
- Reglamento de IA: emparejar candidatos con stands es un sistema de alto riesgo del anexo III 4(a) (empleo: selección de candidatos). La decisión es humana: hace falta el doble sí. Validar con un experto.

| Rival | Qué hace | Diferencia |
|---|---|---|
| LHH Career Studio (dic 2024) | Coaching con IA; sin red visible (critica_v4) | Reunión con doble sí en el evento |
| Apps de evento (Brella, b2match, MWC App) | Peticiones genéricas; Brella, 15-20% de aceptación [VENDOR] | Revelación condicionada, comprobación sellada, juez |
| Marketplaces a mano (Barcelona Activa, Madrid) | Preselección manual [SPECULATION] | Antes del evento y medido |

## 11. Demo en 5 pasos

1. Panel: "Foro Industria y Procesos (evento simulado)", stand R198 y empresas de empresas.json.
2. Mandato de R141 por voz: público "ingeniera de procesos, 20 años"; preguntar (`solo_si` confidencial) "la oficina ha perdido proyectos"; sellado: mínimo y disponibilidad.
3. R141 x R198 en directo: "¿buscas candidatos o clientes?"; rango del stand, `comprobar_sellado` dice "encaja"; juez con motivo. Sin lazo, Tarragona y Madrid: se dice.
4. Guarda de edad (no construida): R171 x R170 como colaboración ("ella dirige ventas a tiempo parcial en pymes, él encuentra pymes sin director comercial"); el agente de R170 trae "directores de 40 años" y el juez lo marca y lo quita.
5. Doble sí R141 x R198: reunión con hora y mesa; el secreto no sale.

Frases de escena:
- "Hoy los encuentros 45+ son para quien ya está en paro. Nuestra persona está un paso antes: empleada, con la salida en el aire, y va a los eventos de su sector. Ahí queremos el primer piloto."
- "La conversación no sabe más que las fichas; decide qué se cuenta y cuándo, y pregunta lo que el stand no escribió."
- "Tu agente fija el mandato y recoge el resultado; la negociación la hace un agente con tu mandato y sin tu secreto."
- "En los eventos públicos pagaría el organizador por evento. No lo hemos validado; mañana preguntamos a Ramón y Cristian cuánto pagaría."
- "Madrid ha aprobado 135 millones para 15 medidas de empleo sénior, entre ellas encuentros con empresas y acuerdos con plataformas."
- Paso 4: "Estos dos ya se conocían, y lo que les une no es un puesto sino clientes compartidos: así se ve el emparejamiento en el kit, que es simulado."
- "Hemos medido X en N parejas con etiqueta ciega." Si no da tiempo: "Aún no lo hemos medido; el arnés está en el repo y así lo haríamos."

## 12. Riesgos abiertos y prueba más barata

| Riesgo | Prueba |
|---|---|
| El organizador no paga | Ramón y Cristian; borrador a Cámara Valencia, revisado por el equipo antes de enviar |
| Miedo a ser visto en la zona de empleo [SPECULATION] | 2-3 asistentes de 40 o más, 10 minutos |
| La conversación añade poco | Ablación (sección 9), dicha tal cual |
| Bisección del mínimo | Una llamada, tramos fijos, sonda adversaria |
| Sesgo de edad del stand; anexo III 4(a), alto riesgo; datos de asistentes | Doble sí iniciado por la persona: decide un humano. La guarda de edad no está construida. Validar con un experto |
| La demo se rompe | Vídeo y dos ensayos |
