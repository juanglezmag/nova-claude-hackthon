# Propuesta v3: los deberes antes del café, dentro del programa curado del organizador (12 dic 2026)

Recuentos con `python3 -I` en `scratchpad/loop4/` (k1-k3.py). Kit simulado: sirve para encontrar casos, no para validar.

## 0. Veredicto sobre la premisa: no se sostiene tal como está planteada

El dolor existe y tiene precio: IBTM multa con 100 € cada cita perdida y 1.000 € por diez o más no-shows (programas_premium §3). Pero no hay voz de organizador fuera de los vendedores, nada demuestra que un brief suba la asistencia (dolor_premium §4) y ni GSMA, ni RX, ni South Summit son alcanzables este fin de semana (cliente_con_nombre §3-4). Mantenemos la tesis del equipo ("x10 en lo suyo, no competir"), pero con el organizador que está en la sala, Nova, cuyo Gravity y cuyas cenas ya son un programa curado. Las agendas premium de ferias pasan a segundo mercado, por probar.

## 1. El dolor exacto

Nova empareja a miembros con poco tiempo (fundadores, C-level) en Gravity y en cenas, y una parte de esos encuentros no se celebra o no lleva a nada, lo que Nova paga en uso de la plataforma.

- Actor: Nova, cofundadores Ramón Rodrigáñez y Andrea Marino (cliente_con_nombre §2).
- "Our engagement metrics plummeted" (Talent First, 8 mar 2024; cliente_con_nombre §2, leído).
- Pausa de Gravity tras 3 no-shows seguidos: fragmento sin verificar (cliente_con_nombre §2); no llevarlo a diapositiva.
- Kit (perfiles con "los problemas que Nova ve en sus miembros", challenge.md): R122, "Pierdo muchas horas en reuniones que no van a ningún sitio", y en P17, "que me ahorre cafés inútiles"; R176, "todo el mundo quiere un café 'para explorar' y luego nada"; R023 (más de 50 mensajes al mes), "En frío casi nunca contesto". 35 de 200 se quejan en P12 o P08 de que les venden (regex aproximado, k2.py, sin lectura fila a fila).
- El mismo fallo en ferias: "the appointments are processed within 5 minutes due to mutual lack of interest" (programas_premium §3); un inversor en Slush rechaza a mano el 80-90% (dolor_premium §1); R104 en el kit: "una agencia de exportación que te prometía agendas en ferias. Tres reuniones y ninguna venta".

Hueco: las métricas de Gravity (asistencia, aceptación) no son públicas.

## 2. El cliente con nombre

- Firma y paga: Nova. Decisión de cofundadores [SPECULATION: que el "Ramón" del jurado sea Rodrigáñez; comprobar en persona].
- Usuario diario: el equipo de Nova que monta cenas C-level, Nova Experience (37 seleccionados al año de más de 1.000 solicitudes) y Gravity (cliente_con_nombre §2); y los miembros emparejados.
- Alcanzable este fin de semana: el hackathon es en Nova House, dos miembros del jurado son de Nova y Cristian da una charla el sábado a las 15:30 (challenge.md). Decir "socio de diseño" hasta que Nova diga sí (cliente_con_nombre §4).
- Segundo mercado, no alcanzable hoy: 4YFN vende un pase de inversor de 1.099 € con "curated founder meetings", más de 700 reuniones curadas para más de 1.000 startups, 1-4 mar 2027 (cliente_con_nombre §3); IBTM World con su programa de hosted buyers (programas_premium §1).

## 3. Cómo lo resolvemos

Se enchufa entre "Nova propone parejas o invitados" y "la pareja se ve". Nunca sustituimos la puerta (quién entra), las cuotas ni el encuentro humano; los organizadores exigen que sus reglas manden y una firma humana (programas_premium §4-5).

| Pieza construida | v3 |
|---|---|
| Ficha de agente (CV, entrevista de voz, asistente propio por MCP) | Se queda |
| Lista corta | Cambia: la entrada es la lista de invitados o las parejas de Nova |
| Conversación agente a agente, juez, brief (quién, por qué, primera pregunta) | Se queda |
| Mediador sellado público/preguntar/secreto | Se queda; el caso "abierto a moverme" deja de ser el titular |
| Doble sí, tope de 4 pendientes | Se queda |
| Pantalla de sala | Cambia a panel del organizador: aceptadas, rechazadas con motivo público, celebradas (vacío en la demo, critica_v1 M7) |
| Networking en cualquier evento por cuenta propia | Se corta |

Qué añade el agente frente a un formulario más una llamada: el nivel "preguntar" suelta un dato solo si el otro agente pregunta algo que lo hace pertinente (el ticket y la fase de R122; las ganas de R023 de hablar con "gente senior de ML que se esté pensando moverse", P11, que no publicaría), y varias vueltas pueden acabar en "no" antes de gastar un café. No está demostrado: ver riesgo 2.

Nova MCP: a partir de lo que buscan los invitados, propone personas de fuera de la sala para que Nova las invite a la próxima cena. Límites (nova-mcp.md): solo lectura, no contacta, nombres anonimizados ("E*** O."), `totalResults` no es un recuento, primera búsqueda 16 s y cortes a 30 s en staging. Se precalienta y nunca va en el camino en directo.

## 4. Por qué es x10 para el organizador

No hay evidencia para afirmar un x10. La métrica que puede moverse: encuentros que ambos califican de útiles por miembro premium, con no-shows y minutos de equipo por encuentro confirmado como métricas secundarias.

| Referencia | Valor | Fuente |
|---|---|---|
| Seguimiento tras reuniones (Slush) | 25% de 16 | dolor_premium §1 |
| Aceptación típica / buena | 15-20% / ~40% [VENDOR] | cliente_con_nombre §3 |
| No-show presencial | 15-40% [VENDOR], cifras en conflicto | programas_premium §3 |
| Gravity | no público | cliente_con_nombre §2 |

Donde un x10 es plausible [SPECULATION]: peticiones que el miembro escaso tiene que cribar a mano por cada encuentro útil (hoy rechaza el 80-90%, dolor_premium §1). Piloto: una cena C-level o dos semanas de Gravity, la mitad de parejas con brief y precalificación y la mitad como hoy; medir aceptación, asistencia, seguimiento a 2 semanas (una pregunta) y minutos del equipo de Nova.

## 5. ¿Quién paga, cuánto y por qué?

Paga Nova como organizador, por evento o por cohorte [SPECULATION]. No hay ancla en las notas para un precio B2B a Nova, así que no ponemos cifra.

- Nova: 79 € de pago único; membresías pagadas por empresas; Nova Recruiter sin precio público (cliente_con_nombre §2). Su ingreso vendría de un nivel premium o de más patrocinios [SPECULATION].
- Anclas de mercado: 4YFN 1.099 €, MWC Leaders 2.199 €, IBTM visitor buyer 399-499 €, South Summit 299-1.399 € (programas_premium §1, eventos_sectoriales Q1); coste por hueco de 625 $, ilustrativo [VENDOR] (programas_premium §3).
- Kit: de 12 que quieren levantar inversión, 10 pagarían (2 más de 30 €/mes, 4 entre 10 y 30, 4 hasta 10) y 2 no (k1.py, intención simulada).
- Prueba: tarjeta con tres modelos (por evento, por encuentro aceptado, incluido en un nivel premium) a los jurados de Nova; y a 5 fundadores del hackathon, cuánto pagarían por encuentro aceptado con un inversor precalificado.

## 6. ¿Por qué lo usaría cada lado?

- Lado escaso (R023; el inversor de Slush): menos peticiones, ya filtradas, y el secreto no sale sin su sí.
- Fundador o expositor (R122, R176; R104 en ferias): sabe antes del café si hay de qué hablar y deja de pagar agendas que acaban en cero.

## 7. Propuesta de valor

- Nova: "Cada cena y cada Gravity con los deberes hechos: menos citas vacías y una cifra para enseñar a las empresas que patrocinan."
- Miembro escaso: "Solo te llega quien encaja, con el porqué y la primera pregunta; lo que no quieres publicar no sale sin tu sí."
- Quien pide: "Sabes antes del café si merece la pena."
- Pitch: "No sustituimos al organizador ni al café: hacemos los deberes para que el café valga. Empezamos por Nova; después, las agendas premium de las ferias."

## 8. Por qué ahora

- 11 dic 2026: la búsqueda agéntica de Nova Recruiter funciona por MCP desde nuestro servidor (nova-mcp.md).
- 2025-2026: todas las plataformas venden "AI matchmaking" que ordena perfiles; ninguna fuente describe agentes que conversen (programas_premium §5) [SPECULATION].
- 4 jun 2026: El Español sobre South Summit, "la necesidad de networking real es insatisfecha" (dolor_premium §5).
- Kit: 91 de 200 reciben mensajes que parecen de IA a menudo o casi siempre (k3.py, P21). Escribir ya no cuesta nada; el filtro del lado escaso se satura.

## 9. Uso del kit en la demo

Escenario: "Cena de fundadores de Nova en Madrid", lista simulada. Es honesto porque el kit son perfiles reales anonimizados con los problemas de los miembros de Nova (challenge.md), no asistentes de una feria; se dice en voz alta.

| Papel | Ids | Por qué |
|---|---|---|
| Quien pide (protagonista) | R122 | Su P17 pide exactamente esto ("que filtre a quién merece la pena... que me ahorre cafés inútiles") y pagaría de 10 a 30 €/mes |
| Quien pide (segundo) | R176, R017 | Mismo dolor en P12; R017 pagaría más de 30 €/mes |
| Lado escaso | R023 | Más de 50 mensajes al mes, casi nunca contesta en frío, tiene un deseo que no publicaría (P11) |
| Un "no" en directo | R122 con R023 | R122 busca un CTO que se mude a Málaga con equity; R023 es CTO en Madrid y busca pares. El juez debe decir no y ahorrar el café: es el x10 visible |
| Fuera de la sala | Nova MCP | Inversores en foodtech: el kit casi no tiene (un rol de inversión, R038; 13 de 200 ofrecen "Invertir o asesorar", k1.py) |
| Ensayo obligatorio | R007 | Ejemplo del reto y frase del cartel; el jurado puede escribirlo (critica_v2 G7) |

El "sí" no se guioniza: se ensayan parejas esta noche.

## Contrapartidas

- Ganamos: cliente alcanzable, misma población que sufre y está en el kit.
- Perdemos: la escala y el dinero de las ferias; y Nova puede leer "agentes" contra su "AI will never be able to network" (cliente_con_nombre §2). Respuesta: los humanos siguen quedando.

## Alternativa

Ir directo a las agendas premium de ferias, con 4YFN como cliente y perfiles como R104 o R095 como el lado que paga. Más dinero (1.099 € por pase), pero sin contacto este fin de semana, sin voz de organizador y con el lado escaso casi ausente del kit.

## Los 3 supuestos de más riesgo y su prueba más barata

1. Nova quiere esto dentro de Gravity o de sus cenas. Prueba: a Cristian o Ramón tras la charla del sábado: ¿asistencia y seguimiento de Gravity?, ¿quién elige a mano los invitados de una cena C-level y cuánto tarda?, ¿probaríais brief en la mitad de las parejas de una cena de enero?
2. El agente aporta algo frente a formulario más una llamada. Prueba esta noche: 20 parejas del kit, (a) fichas públicas con una sola llamada frente a (b) conversación con nivel "preguntar"; contar en cuántas cambia la decisión y si un lector ciego prefiere el brief de (b). Si no hay diferencia, lo decimos y vendemos el brief.
3. El miembro escaso acepta que un agente filtre por él y guarde secretos. Prueba: a 6-10 asistentes con muchos mensajes entrantes, dos peticiones (con y sin brief): ¿cuál aceptan?, ¿dejarían el nivel secreto al agente? Puntos de datos personales (artículo 22 del RGPD sobre emparejamiento automático, consentimiento para pasar datos al organizador): validar con un experto humano.

## Cómo evita la v3 las lecciones GRAVE

| Lección | Cómo la evita la v3 |
|---|---|
| v1 F1, v1 F2: el mecanismo no llega a quien sufre; dos poblaciones | Una sola: miembros de Nova en un programa de Nova, que Nova ya reúne |
| v1 G1-G2, v2 G2: precio, pagador | Paga el organizador; sin cifra inventada; tarjeta de precios |
| v1 G3: sin "por qué ahora" | Sección 8 con fechas |
| v1 G4: papel de Nova mal descrito | MCP solo para sugerir invitados, precalentado, sin recuentos ni contacto |
| v1 G5-G6: respuesta garantizada, cadena sin dueño | No se promete; el evento es de Nova |
| v1 G7, v2 G4: por qué agentes | Ablación definida (riesgo 2), con salida honesta si falla |
| v1 G8, v2 G5: competidores, LinkedIn | No vendemos presentaciones; la precalificación conversada no aparece en Swapcard, Brella ni Grip (programas_premium §5) [SPECULATION] |
| v2 G1: caso estrella que contradice el dolor | R122 pide en P17 justo esto; el "no" en directo es el producto |
| v2 G3: arranque del grafo | No hace falta grafo: la lista es de Nova |
| v2 G6: tesis de eventos | Dolor real, cliente no alcanzable; segundo mercado |
| v2 G7: R007 sin ruta | Ensayo obligatorio |
