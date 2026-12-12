# Propuesta v2: dolor, mecanismo y negocio (12 dic 2026)

Fuentes: notas de esta carpeta y `docs/`. Recuentos nuevos: scripts c1 a c6 (`python3 -I` sobre el kit) en `/private/tmp/claude-501/s/202865365645/scratchpad/loop3/`, citados "(kit, cN)". El kit es simulado: "un punto de partida para descubrir problemas, no una validación" (datos_kit.md).

| Pregunta | Respuesta corta |
|---|---|
| Decisión | Opción 2 (camino cálido por la red) sobre la población de la 1 (quien busca cambio y no recibe respuesta); la 5 como canal [SPECULATION] |
| Paga | Sin precio probado; tres pruebas este fin de semana |
| Ferias universitarias | No sobreviven como núcleo |
| Congresos sectoriales | Sobreviven como modo evento, no como producto |
| Nova MCP | Papel menor: reserva fuera de la red, solo lectura |

## 0. Las cinco opciones

| Opción | Evidencia del dolor | Pagador | Kit (50%) | Motor | Nova | Sin probar |
|---|---|---|---|---|---|---|
| (1) Candidato sin respuesta | Media: 38 de 112; 30 de 69 activos (kit_vuelta2.md); 42% ghosting en España (dolor_candidatos.md) | Débil: 64 de 112 No (datos_kit.md) | Medio, sin relaciones | Alto | Bajo | Prometer respuesta |
| (2) Camino cálido | Media: 26 de 112 buscadores piden en P17 presentación o alguien de dentro (kit, c4); 39 de 112 quieren "Preparar entrevistas con alguien de dentro"; 6 de 7 entraron por un contacto (datos_kit.md) | Débil a media: 15 de esos 26 pagarían hasta 30 €/mes (kit, c5) | Máximo: usa las 415 relaciones; el reto sugiere esa consulta con R007 (challenge.md) | Alto con cambios | Medio | Cobertura; que el conector reenvíe |
| (3) Cena de nicho Nova | Débil: 1 pareja estricta en el kit (kit_vuelta2.md) | Nova o empresa, sin precio | Bajo | Medio | Alto | Asistencia |
| (4) Feria universitaria | Débil: 2 de 200 la mencionan, en negativo (datos_kit.md) | Fuerte: stand UC3M 2.950 €, encuentros 375 € (quien_paga.md) | Muy bajo | Alto | Bajo | UC3M ya vende reuniones |
| (5) Congreso sectorial gigante (MWC con Talent Arena, AWS Summit) | Media: 51 de 200 usan "Ferias y congresos" (datos_kit.md); 10 de 41 pasivos o discretos (kit_vuelta2.md); MWC, unos 105.000 asistentes, 45% directivos o más; 15.499 peticiones de reunión en su app, unas 0,15 por asistente; ninguna capa privada; miedo a ser visto sin evidencia (eventos_sectoriales.md) | Expositor u organizador; precios no publicados (eventos_sectoriales.md); Grip vende paquetes de reuniones (quien_paga.md) | Medio: sin asistencia a eventos concretos | Alto: se hizo para eventos | Bajo: Nova no los organiza | Venta lenta; datos del organizador |

Elijo (2) sobre la población de (1): es la única que usa el grafo, quien sufre el dolor es quien usa el producto, y quien debe contestar recibe la petición por el canal que dice contestar. Pierde en pagador. La (5) lleva la (2) a una sala donde conector y persona de dentro coinciden [SPECULATION]: piloto "miembros de Nova en MWC", 1 a 4 mar 2027, con datos que aporta cada asistente, nunca la lista del organizador (eventos_sectoriales.md; validar con un experto humano).

Lo que sobrevive del deseo del equipo: ferias de empleo, no; congresos sectoriales, sí, como modo evento (los 4 pasivos que encajan van a congresos 2 veces y a meetups 0, kit_vuelta2.md). Del MCP, poco: lo que importa de Nova es su comunidad (Gravity, eventos en más de 30 ciudades, huecos_vuelta2.md §6), que el MCP no expone.

## 1. ¿Qué necesita la gente que busca trabajo?

- Una respuesta: 38 de 112 sin ella (datos_kit.md).
- Hablar antes con alguien de dentro: 39 de 112 (datos_kit.md); R004: "una charla de media hora antes de la entrevista" (kit, c4).
- Llegar por alguien que conoce: mercado oculto 41 de 112; "Antiguos compañeros", canal más útil para 45 de 112 (datos_kit.md).

## 2. El dolor exacto

Quien quiere cambiar de trabajo aplica y escribe en frío a las empresas que le interesan y no le contestan, aunque a menudo alguien de su red conoce a una persona de dentro que sí contestaría si el mensaje llega de parte de ese conocido.

Población única: los 76 buscadores activos del kit (kit, c2). Las dos mitades tienen evidencia: R073, "40 candidaturas, 3 entrevistas, 0 ofertas" (datos_kit.md); R075, de Cellelia, empresa objetivo de R073: "Bioinformáticos de Valencia: el mismo día. Si además mencionan a alguien en común, en una hora." (kit, c5). A la persona de dentro se le pide una charla, no contratar: desaparece el desajuste de seniority de la v1 (R075 ofrece "Preparar entrevistas", kit, c5).

## 3. Cómo lo resolvemos

1. Ficha del buscador (CV, voz o asistente propio por MCP): empresas objetivo, qué quiere preguntar, niveles público, bajo pregunta y secreto ("estoy buscando", empresa actual, expectativa).
2. Rutas de hasta 2 saltos hacia quien trabaja hoy en una empresa objetivo, ponderadas por confianza, cercanía, tipo de relación y último contacto. Es código, no LLM.
3. Claude elige ruta con contexto (P22 del conector, P25) y redacta una petición reenviable que envía el propio buscador.
4. Comprobación previa de 2 o 3 turnos con la ficha de la persona de dentro, para no gastar su tiempo en un no.
5. Tres consentimientos: conector, persona de dentro, revelación y brief con pregunta inicial.
6. Tope de 4 peticiones abiertas por conector y por buscador, visible: la señal escasa es la pieza con más evidencia (Coles, Kushnir y Niederle, mecanismo_y_ia.md).

| Pieza | Decisión |
|---|---|
| Fichas | Se quedan; añaden empresas objetivo y "puedo presentar a" |
| Lista corta y juez | Cambian: rutas en vez de candidatos; juez de una llamada sobre si la petición es razonable |
| Charla entre agentes 6 a 8 turnos | Se recorta a la comprobación previa |
| Mediador sellado | Pasa al centro: el conector ve solo la parte reenviable (lo piden R083, R129, R139 en P17, kit, c4) |
| Doble sí, tope de 4 | Se quedan; el tope protege al conector |
| Pantalla de sala | Modo evento: peticiones entre asistentes |
| Precio por reunión a empresas, promesa de respuesta | Se eliminan |

Qué añade el agente frente a formulario más una llamada: preguntar lo no escrito (GATE, mecanismo_y_ia.md), sostener el estado de tres personas que ven cosas distintas y negociar con la ficha de dentro antes de molestar.

Nova MCP (nova-mcp.md): sin ruta cálida, muestra perfiles anonimizados fuera de la red, marcados "en frío". Solo lectura, no contacta; `totalResults` no es un recuento. Staging falló a los 30 s: precalentado, en directo con caché de reserva.

Legal, validar con un experto humano: conectores y personas de dentro deben ser usuarios con consentimiento; importar contactos de no usuarios no está analizado. Guardar la expectativa salarial frente a la prohibición de preguntar el salario anterior (RDL 39/2026) no está comprobado (huecos_vuelta2.md §1). La dirección reclutador probablemente entra en el Anexo III desde el 2 dic 2027 (huecos_vuelta2.md §4).

## 4. ¿Quién paga, cuánto y por qué?

No existe precio público por presentación o reunión (huecos_vuelta2.md §2).
- Buscador: 15 de 26 que piden presentaciones pagarían (9 entre 10 y 30 €/mes, 6 hasta 10), frente a 41 de 112 del total (kit, c5). Suscripción, datos simulados.
- Reclutador, la ruta en la otra dirección: R151, R198 y R167 la describen en P17; 3 de 5 externos pagarían hasta 30 €/mes (kit_vuelta2.md).
- Nova: membresía de 79 € de pago único, a menudo pagada por la empresa, con Gravity (huecos_vuelta2.md §6); que lo incluya es [SPECULATION].
- Modo evento: organizador o expositor (quien_paga.md).

Prueba: tarjeta a 5 a 10 asistentes que buscan cambio con tres modelos (tramos de P18, por presentación aceptada, incluido en Nova) pidiendo cifra; igual a 2 o 3 reclutadores y a Nova.

## 5. ¿Por qué una persona?

- Buscador: deja de adivinar quién está dentro (R073, kit, c4) y pide sin mendigar, que sienten 28 de 112 (datos_kit.md).
- Conector: 109 de 200 dicen poder "Presentar a gente de mi red" (kit, c3); reenvía en un clic, máximo 4.
- Persona de dentro: le llega de un conocido, que es lo que contesta (R040: "Si viene de parte de alguien de la asociación, entonces sí", kit_vuelta2.md).

## 6. ¿Por qué una empresa?

- Reclutadores: R151 describe el producto: "quién de mi red conoce al candidato que busco y me ayude a pedir la presentación sin que parezca que voy de caza"; a 5 de 5 externos no les contestan (kit_vuelta2.md).
- Empresa de la persona de dentro: recomendaciones, 23,3% de contrataciones según isolved [VENDOR], 7,5% según Lever [VENDOR] (huecos_vuelta2.md §3): modesto.
- Nova: más valor de membresía [SPECULATION]; riesgo de competir con los créditos de Recruiter (huecos_vuelta2.md §6).

## 7. Propuesta de valor

- Persona: "Te decimos quién de tu red puede presentarte a alguien de dentro de la empresa que quieres, y pedimos la presentación sin enseñar lo que no quieres."
- Empresa: "Llegas al candidato por quien ya le conoce, no con el mensaje número cincuenta."
- Pitch: "'Escribo mensajes cuidados por LinkedIn y nadie contesta' (challenge.md). No hay ofertas, hay conocer a alguien. Encontramos a ese alguien en tu red y pedimos la presentación con tu permiso y el suyo."

## 8. Por qué ahora

- 19 nov 2026: en vigor el RDL 39/2026, salario en las ofertas y prohibido preguntar el anterior; la banda deja de diferenciar (huecos_vuelta2.md §1). Validar con un experto humano.
- 15 sep 2026: Jack & Jill levanta 40 M$; LinkedIn Hiring Assistant ya en español: el mensaje frío se automatiza a ambos lados (huecos_vuelta2.md §1).
- 2026: 86% de empleadores cambió su proceso por candidaturas hechas con IA, Greenhouse [VENDOR] (huecos_vuelta2.md §1); en el kit, 91 de 200 reciben a menudo o casi siempre mensajes que parecen IA (kit, c3).
- 6 may 2026: 78% de empresas con dificultades para cubrir puestos, ManpowerGroup (dolor_empresas.md).
- 2 dic 2027: Anexo III del Reglamento de IA (huecos_vuelta2.md §1).

[SPECULATION] Si cualquier mensaje frío lo escribe una IA, la señal que queda es quién lo envía.

## Demo con ids del kit (datos simulados)

1. R073 (Valencia, en paro) hace la entrevista por voz; objetivos Plisalia, Clínica Plecalo, Cellelia (kit, c6).
2. Ruta R073, R084 (amigos, Débil, Quizá), R075 en Cellelia (cliente o proveedor, Débil, Quizá) (kit, c5). R084 es técnico de sonido: nadie lo adivinaría.
3. Comprobación con R075, petición reenviable, aceptaciones, brief.
4. R036 tiene tres rutas hacia R037 (Parferel); el agente elige R185 (Media, Quizá, ofrece presentar) y sella "busco cambio" (kit, c5, c6).
5. R021 llega a R190 (Indarta) por R151 (Sí) pero el último tramo es "No": el agente lo dice y Nova MCP muestra perfiles en frío.
6. Una diapositiva de la otra dirección: R151, R021 (Media, Sí), R153 (Débil, Quizá) (kit, c1).

## Tradeoffs

- Cobertura: 19 de 112 buscadores tienen ruta de 1 o 2 saltos a su empresa objetivo; 8 de 112 con todos los tramos en Sí o Quizá (kit, c5). El kit tiene unas 4 relaciones por persona [SPECULATION: una red real, más].
- Pagador débil a cambio de dolor coherente y mejor uso del kit.
- Congreso: distribución y pagador; venta larga.

## Alternativa

(5) como producto: capa sellada "abierto a hablar" y "contrato" en un congreso, vendida a expositores. Pro: el senior pasivo ya va (MWC, 45% directivos) y la empresa ya paga por estar. Contra: el kit no tiene asistencia a eventos, ningún organizador ha comprado algo así y su atención está en vender (eventos_sectoriales.md).

## FATAL y GRAVE de critica_v1.md

| Objeción | Estado | Cómo |
|---|---|---|
| F1 No llega a quien sufre | Resuelto en diseño; cobertura, riesgo aceptado | El buscador usa el producto; a la persona de dentro se llega por un conocido (los 4 pasivos que encajan usan antiguos compañeros, kit_vuelta2.md). Cobertura 8 de 112 |
| F2 Dos poblaciones | Resuelto | Una: buscadores activos. Se pide una charla, no una contratación |
| G1 Precio | Riesgo aceptado | Sin cifra inventada; tarjeta con tres modelos |
| G2 Pagadores intermediarios | Mitigado | El reclutador es dirección secundaria y lo pide él |
| G3 Por qué ahora | Resuelto | Sección 8 |
| G4 Nova | Resuelto | Sin recuentos ni invitaciones; reserva en frío con caché |
| G5 Respuesta obligatoria | Resuelto | Promesa eliminada; estado visible y caducidad |
| G6 Cadena sin dueño | Mitigado | No necesita evento; canales Nova y congreso; preguntar a Nova |
| G7 Por qué agentes | Mitigado | Ablación con los 19 buscadores con ruta: formulario y una llamada frente a agente; si ruta y petición no cambian, se simplifica |
| G8 Diferencia | Mitigado | Jack & Jill no publica grafo ni revelación sellada ni opera en España (huecos_vuelta2.md §5). Funciones de recomendación de LinkedIn sin investigar [SPECULATION]: comprobar antes del pitch |
