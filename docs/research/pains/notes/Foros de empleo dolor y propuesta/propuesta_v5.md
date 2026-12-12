# Propuesta v5: el modelo del equipo, con nombre en cada pieza (12 dic 2026)

> Superseded by revision_final.md. Not built: §7 solo_si / comprobar_sellado / age guard and the §11 demo. As built, the mediator (judge) is the only one that reads private items and decides the match; agents talk on public items only and never say anything private; people get 'you should meet' with a public reason, and after the double yes each chooses what to reveal.

Refina decisiones_reunion.md. Recuentos: scripts locales, fuera del repo. Kit simulado: encuentra casos, no valida. Lectura a mano, un lector.

| Pieza | Decidido (reunión) | v5 |
|---|---|---|
| Persona | Quien busca trabajo y va a eventos | Igual, con nombre: profesional sénior en transición |
| Gratis para ella | Sí | Igual; se quita la cuota de 5 USD |
| Paga | El stand, vía organizador | Igual donde el stand ya paga. Cambio: en los encuentros 45+ públicos paga el organizador, porque allí las empresas no pagan nada (eventos_senior §2) |
| Demo | Evento ficticio, 5 conversaciones, brief, doble sí | Igual, con ids reales del kit y el juez diciendo también que no |

## 1. Persona: "profesional sénior en transición"

45 o más años, 15 o más de experiencia, salida forzosa o anunciada (despido, venta, recortes), y ya va a eventos de su sector. Es lo que piden los stands: de 32 que contratan (P23 Sí), unos 8 piden experiencia en P11 (R017, R022, R023, R045, R107, R170, R176, R198) y 1 gente joven (R057); por regex, 13 frente a 2 (h1, h3). Evita el desajuste de la v1: stand pide experiencia, candidato junior (critica_v1 F2).

Embudo (h4): 112 buscan cambio; 28 con 45 o más; 13 van a ferias, eventos o meetups (P05); 6 aceptan entrevista (P19: R047, R071, R135, R141, R171, R179). P18 de los 13: 3 No, 2 si paga la empresa, 8 pagarían poco. Sigue gratis.

Ids que encajan de verdad:
- R171, Madrid, 55+, directora comercial; los socios se jubilan y la empresa se venderá. P12: "a partir de cierta edad te invitan a los eventos para escuchar, no para contar".
- R135, Valencia, 45-54, operaciones logísticas; su empresa está en venta. P12: "en los eventos se habla de todo menos de trabajo y si sacas el tema parece que vas desesperada".
- R179, Madrid, 45-54, cooperación; recortes de financiación. P09: "a mi edad de los procesos abiertos ya no te llaman".

R196 (despedida) es el caso más puro, pero no pone eventos en P05. Contexto: 37.372 afectados por despidos colectivos en 2024 (Ministerio de Trabajo); red, 30% de recolocaciones en 2025, más en sénior (LHH XX; ambos en critica_v4). No usar el 52% de 2019.

## 2. El dolor exacto

- Persona: en la feria no sabe a qué stand acercarse ni cómo decir que busca sin parecer desesperada, y los procesos abiertos ya no la llaman (R135, R179).
- Stand: viene a por perfiles con experiencia y se va con CV que no encajan, porque el sénior no hace cola en el stand (dolor_empresas: HR Dive 2019 [US]; lo de la cola es inferencia). El 78% de las empresas españolas no logra cubrir vacantes (ManpowerGroup, 6 may 2026, dolor_empresas).

## 3. El evento

No hay feria sénior grande con stands de pago en España; lo 45+ son encuentros públicos pequeños (eventos_senior §1).

- Piloto 1: Encuentro 45+ (Talento 45+, Cámara y SEPE; 20 o más empresas; Badajoz 4 jun 2026, Torrent 9 jun 2026; 2027 sin fecha).
- Piloto 2: Plan de Empleo Sénior de Madrid, medida 3.3 ("speed job dating") o alianza de la 6.3.
- Escala: Feria de Empleo para Personas con Discapacidad, Madrid, 27-28 oct 2027 (120 empresas, 1.068 entrevistas rápidas en 2026); Saló de l'Ocupació, Barcelona (21-22 oct 2026; 2027 [SPECULATION]).
- Stands de pago: WORKinn en la BIEMH (bienal; 2028 [SPECULATION]).

Demo: "Encuentro Segunda Etapa, Madrid (evento simulado)". Ficticio y no una marca real falsa: imitar a la Cámara, la Comunidad o Nova sería engañoso, y el kit ya usa empresas inventadas (empresas.json).

## 4. Quién compra, quién lo usa, quién vende, quién cobra

| Actor | Papel | Paga | Cobra o gana |
|---|---|---|---|
| Organizador (Cámara, operador del Plan Sénior, Barcelona Activa) | Compra | Cuota por evento | Reuniones que reportar; margen de reventa en ferias de pago |
| Stands (empresas, headhunters como R170, reclutadoras como R198) | Usan filtro y doble sí | Por reunión aceptada, donde ya pagan stand | Seniors filtrados; en Madrid, incentivo de 5.500-7.500 € por contrato 45+ (medida 4; validar con un experto humano) |
| Persona sénior | Usa ficha, voz y agente | Nada | Reuniones con doble sí; nadie recibe más de 4 peticiones pendientes a la vez |
| Nosotros | Vendemos y operamos | | Cuota y reuniones |
| Nova | MCP de solo lectura, canal de eventos | Nada | Socio de distribución, no cliente [SPECULATION] |
| Outplacement (LHH, Right Management) | Trae candidatos | Nada al principio | Recolocaciones por red [SPECULATION]; sin voz de consultor (critica_v4 G2) |
| Plan público (Madrid 135 M€; Talento 45+ 1,78 M€) | Financia al organizador | Vía organizador | Medidas 2.1, 3.3 y 6.3 |

Primer cheque: el organizador de un encuentro 45+. Cambio: en eventos públicos sénior los stands no pagan nada (eventos_senior §2), así que no pueden ser el primer pagador.

## 5. Precio y flujo de dinero

- Al stand, por reunión aceptada, donde ya paga stand. Anclas: UC3M "encuentros con empresas" 375 € + IVA (quien_paga §2); Smart City Expo, licencia de captación 235-255 € y 94-112 € la extra (pagador_asistente_normal). Propuesta: 100 € [SPECULATION]. El organizador revende con margen, como Grip (eventos_senior §3).
- Al organizador, cuota por evento. Anclas: b2match 690 € al año o desde unos 1.500 €; Swapcard desde unos 610 USD [VENDOR] (quien_paga §3). Piloto: 1.500 € por evento [SPECULATION].
- El organizador gana margen de reventa en ferias de pago y, en las públicas, medidas 3.3 y 6.3 cumplidas y medidas sin preselección a mano.
- Riesgo: cobrar por aceptación incentiva inflarla; lo frenan el juez y que nadie recibe más de 4 peticiones pendientes a la vez.
- Prueba: tarjeta con 50, 100 y 150 € por reunión a 3-5 personas que contraten en el hackathon; preguntar a Ramón y Cristian (Nova) cuánto pagaría un organizador.

## 6. Propuesta de valor

- Persona: "Llegas al evento con reuniones con stands que buscan tu experiencia, y tu sueldo mínimo no sale sin tu permiso." (nadie recibe más de 4 peticiones pendientes a la vez)
- Stand: "Pagas solo las reuniones con seniors que ya han dicho sí."
- Organizador: "De colas a reuniones medibles."
- Pitch: "En las ferias de empleo, el sénior no se acerca al stand y el stand no encuentra al sénior: nuestros agentes negocian antes y solo se ven si los dos dicen sí."

## 7. Encaje con lo construido

| Pieza | Decisión |
|---|---|
| Ficha (CV, entrevista de voz, asistente por MCP) | Se queda |
| Lista corta | Cambia: el stand filtra por rol y experiencia, nunca por edad (validar con un experto humano) |
| Conversación agente a agente, juez y brief | Se quedan; el juez muestra veredicto y motivo |
| Mediador sellado | Cambia el secreto: sueldo mínimo y urgencia. Venta o despido, en "preguntar" (critica_v4 G5) |
| Doble sí, y nadie recibe más de 4 peticiones pendientes a la vez | Se quedan |
| Pantalla de sala | Pasa a panel del organizador: peticiones, aceptadas, celebradas |
| MCP de Nova | Opcional |
| Cuota de 5 USD, panel del consultor | Fuera |

Fallos por prioridad: (1) el doble sí debe crear reunión con hora y mesa; (2) juez con veredicto y una línea de motivo; (3) quitar el perfil de prueba de la lista pública; (4) fusionar las presentaciones desde el chat; (5) QR de sala cortado; (6) vídeo de respaldo y dos ensayos.

## 8. Por qué agentes

Una llamada con las dos fichas pone el secreto en el mismo contexto que el mensaje al stand; el mediador sellado negocia por niveles sin revelarlo, y el juez puede decir que no. Eso hay que demostrarlo; "más listo" no basta (critica_v4 G4).

Ablación de esta noche: 10 parejas (h5).
- Plausibles: R171-R170, R047-R023, R179-R170, R141-R198, R052-R057.
- Débiles: R047-R022, R135-R156, R135-R040, R071-R198, R179-R198.
- Antes de ejecutar, alguien del equipo etiqueta cada pareja "sí" o "no".
- A: formulario de 6 campos (con sueldo mínimo) y una llamada a Claude que decide y redacta. B: motor completo.
- Medidas: acierto frente a la etiqueta; fugas del sueldo mínimo en lo que ve el stand (B debe dar 0); "acepto 20 minutos" de Claude haciendo de stand con su P25; lector ciego que elige brief.
- Si B no gana en fugas ni acierto, se dice. Límites: Claude juzga a Claude; con 10 parejas solo se ven diferencias grandes.

## 9. Por qué ahora

- 27 ago 2025: convenio Talento 45+ SEPE-Cámara (1,78 M€), con eventos con empresas (eventos_senior §4).
- 2026-27: Plan de Empleo Sénior de Madrid, 135 M€, medidas 2.1, 3.3 y 6.3 e incentivo de 5.500-7.500 € (eventos_senior §2, §4).
- 7 abr 2026: LHH XX; 30% por red, más en sénior (critica_v4).
- 6 may 2026: el 78% de las empresas no cubre vacantes (dolor_empresas).
- 2026: Brella informa de un 15-20% de aceptación típica en las peticiones de reunión [VENDOR] (competencia).
- Reglamento de IA: emparejar candidatos con stands es un sistema de alto riesgo del anexo III 4(a) (empleo: selección de candidatos). La decisión es humana: hace falta el doble sí. Validar con un experto.

## 10. Competencia y diferencia

| Rival | Qué hace | Diferencia |
|---|---|---|
| LHH Career Studio (dic 2024) | Coaching con IA, trayectorias, seguimiento de candidaturas; no se vio función de red (critica_v4) | Nosotros: reunión con un stand con sí de ambos lados en un evento |
| Apps de evento (South Summit, b2match, Brella) | Emparejamiento genérico y peticiones; Brella, 15-20% de aceptación típica (eventos_sectoriales, competencia) | Secreto sellado, juez, y nadie recibe más de 4 peticiones pendientes a la vez; pensado para contratar |
| Barcelona Activa (marketplaces), Madrid (entrevistas rápidas) | Preselección a mano [SPECULATION] y colas (eventos_senior §1, §3) | Automatizado antes del evento y medido |

¿Por qué LHH no lo hace en un trimestre? Su producto vive en el plan de recolocación, no en el evento [SPECULATION].

## 11. Demo (5 tiempos)

1. Panel del organizador: "Encuentro Segunda Etapa (simulado)", stands R170 y R198 y empresas de empresas.json; "kit simulado".
2. Ficha de R171 por voz. Público: "directora comercial, 30 años, pymes"; preguntar: venta de su empresa; secreto: sueldo mínimo y urgencia.
3. Su agente negocia con el de R170 (busca directores comerciales para pymes). Juez en directo, sin guion. Ya se conocen (confianza "Quizá", h4): decirlo.
4. R135 frente a R156: se espera un no con motivo; si sale sí, se enseña.
5. Doble sí con R170: reunión con hora y mesa, facturable en el panel, secreto sin salir.

Cuatro frases para el escenario:
- "En las ferias de empleo, el sénior no se acerca y el stand no lo encuentra."
- "Sus agentes negocian antes; solo se ven si los dos dicen sí, y el sueldo mínimo no sale nunca."
- "Pagan los stands por reunión aceptada, o el organizador por evento; Madrid ya tiene 135 millones para estos encuentros."
- "El kit es simulado; hemos medido X en 10 parejas" (o: "aún no lo hemos medido; así lo haríamos").

## 12. Riesgos abiertos y prueba más barata

| Riesgo | Prueba este fin de semana |
|---|---|
| El organizador no paga | Preguntar a Ramón y Cristian; borrador a Barcelona Activa y la Cámara, confirmado con el equipo antes de enviar |
| Precio por reunión | Tarjeta de 50, 100 y 150 € (sección 5) |
| El sénior no termina la entrevista | 2-3 asistentes de 40 o más, 10 minutos: ¿terminan y marcan algo secreto? |
| Agentes no ganan a una llamada | Ablación (sección 8) |
| Discriminación por edad | Filtrar por experiencia, nunca por edad; validar con un experto humano |
| Datos de asistentes a stands | Doble sí iniciado por la persona (eventos_sectoriales Q5); validar con un experto humano |
| Kit con una pareja fuerte (R171-R170) | Decirlo |
| La demo se rompe | Vídeo de respaldo y dos ensayos |
