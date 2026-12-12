# Kit, second pass: closing the data gaps in critica_v1 (F1, F2, G1, G2, "11 of 18")

Scope: answers the data questions raised in [critica_v1.md](critica_v1.md) against [propuesta_v1.md](propuesta_v1.md) and [datos_kit.md](datos_kit.md). Source: the hackathon kit ([respuestas.json](../../kit_hackathon_networking/json/respuestas.json), [relaciones.json](../../kit_hackathon_networking/json/relaciones.json), [historial_laboral.json](../../kit_hackathon_networking/json/historial_laboral.json), [cuestionario.json](../../kit_hackathon_networking/json/cuestionario.json)). Survey answers are simulated from real anonymised careers; LEEME: "un punto de partida para descubrir problemas, no una validación". Every count is "X of N" from `python3 -I` scripts b1 to b8 in `/private/tmp/claude-501/s/202865365645/scratchpad/loop2/` (shared definitions in `common.py`, pair table in `pairs.json`). Pair fit is my manual reading of both rows (single reader), encoded in `b5_main.py` so the counts are reproducible.

## Summary

| Question | Answer from the kit |
|---|---|
| F2: same-city pairs where hirer ask and candidate want match and the candidate is open | 1 strict pair in the whole kit (R075 with R074, Valencia). With one criterion off: 2 more (R075 with R073, R151 with R153). 24 hirer x candidate combinations read; 18 same city, 1 same region only |
| Any city with 5 or more matching pairs? | No. Best city is Valencia with 2 (1 strict + 1 near). Madrid has 1 near (with a headhunter, R151). Even counting weak fits, no city passes 2 |
| Who suffers "no reply"? | The active and junior side. Unanswered applications or cold messages: 30 of 69 active vs 7 of 32 passive vs 1 of 9 discreet; 25 of 59 Junior or Intermedio vs 13 of 51 Senior and above. What hirers ask for is the other population: 12 of 16 hirers with a stated need ask experienced, senior, head or director profiles; 8 of 18 say their targets are not looking or already employed |
| F1: channel to reach passive/discreet candidates who fit | Former colleagues (4 of 4), LinkedIn (3 of 4), congresses (2 of 4). Meetups: 0 of 4. Across all 41 passive or discreet non-hirers: Meetups 4, Colegio 10, Ferias y congresos 10, Antiguos compañeros 32 (P5); P6 most useful: Antiguos compañeros 16 of 41 |
| Who are the 18 hirers | 10 in-house hiring managers, 3 in-house talent acquisition, 5 external recruiters or headhunters. 3 of the 10 managers have fundraising, not hiring, as their main challenge (P9) |
| What they would pay (P18, monthly tool) | Managers: Solo si lo paga mi empresa 5, Sí entre 10 y 30 €/mes 3, Sí más de 30 €/mes 1, No 1. In-house TA: Sí hasta 10 €/mes 2, Solo si lo paga mi empresa 1. External: Sí hasta 10 €/mes 2, Sí entre 10 y 30 €/mes 1, No 2. No per-meeting or per-hire price exists in the kit |
| Validator's format: niche meetup with a private "open / hiring" layer | 29 of 200 list Meetups in P5 (38 counting text mentions), concentrated in tech (10 of 29). Only one hirer and fitting candidate pair co-occur at a meetup: R075 with R073, the junior. The strict match R074 does not go to meetups and says so |
| "Good candidates don't reply", literal | 7 of 18 hirers: R062 R075 R151 R167 R170 R186 R198. 5 external recruiters, 1 in-house sourcer, 1 hiring manager (R075) |

Bottom line [SPECULATION]: the kit cannot carry the company-side pain as a market. It has one clean senior-passive match, and it sits in a city where the hirer already met the candidate at a sector event. The candidate-side pain (active, junior, unanswered) has volume (38 coded cases, 30 of them active) but its hirers are few and want someone else.

## 1. F2: same-city pairs where ask, profile and want all match

### Takeaway
Out of 18 hirers, only 1 produces a pair where role, seniority, sector and the candidate's own goal all match in the same city, and the candidate is open: R075 (Valencia, health data lead) with R074 (principal clinical data scientist, passive). No city reaches 5 pairs, or even 3.

### Method
- For each hirer I wrote what they ask (P9, P11, P17) and searched all 200 rows by role keywords (`b2_scan.py`), then read every plausible candidate's P2, P9, P10, P11 and P17 (`b4_dump.py`).
- Four criteria, each Y / P (partial) / N: role, seniority, sector, and "wants" (does the candidate's stated goal match what the hirer offers). STRICT = 4 Y; NEAR = exactly one P or N; WEAK = no N but two or more P; else NO.
- Openness: active = P1 "Empleado/a y buscando cambio" or "Buscando empleo"; passive = other P1 but P10 includes Cambiar de trabajo, Cambiar de sector or Volver al mercado laboral; discreet = the 10 verified confidential searchers from datos_kit.md (R031 R052 R057 R071 R083 R112 R129 R139 R145 R155); not open = none of those. A pair needs an open candidate to qualify.
- Hirers with no specific role in text are excluded: R156 (P9 to P11 are about her own network) and R157 (P9 "Aprender a ser manager"). Hirers whose city has no candidate in the role: R062 Sevilla, R122 Málaga, R167 Murcia, R198 Madrid technicians, R023 Madrid ML, R017 Barcelona head of sales, R172 Madrid car sales.

### Every pair read (same city unless noted)

| Hirer | Candidate | City | Cand. seniority | Cand. status | Role / Sen / Sector / Wants | Grade | One-line reason |
|---|---|---|---|---|---|---|---|
| R075 | R074 | Valencia | Senior | passive | Y Y Y Y | STRICT | Clinical data scientist, 25 years, wants data science and AI in clinical work in Valencia; R075 wants health data scientists with clinical data |
| R075 | R073 | Valencia | Junior | active | Y N Y Y | NEAR | Bioinformatician seeking first industry job; R075 p09 asks "con experiencia en datos clínicos" |
| R151 | R153 | Madrid | Intermedio | passive | Y P Y Y | NEAR | AE with about 2 years in SaaS wants "un SaaS más tech"; R151 says clients ask "AE con cinco años en SaaS" |
| R022 | R005 | Madrid | Intermedio | active | Y P Y P | WEAK | Backend 6 years wants better pay and modern stack; R022 asks seniors and "sin poder pagar lo que pagan las grandes" |
| R057 | R058 | Barcelona | Intermedio | active | P Y Y P | WEAK | Computational biology postdoc wants industry discovery work, not an MSL role |
| R186 | R108 | Las Palmas (same region, not city) | Senior | passive | P Y P P | WEAK | German-speaking guide wants an office or training role; R186 fills remote customer service with German |
| R075 | R011 | Valencia | Junior | active | P N N P | NO | Junior analyst in a data consultancy, no health; wants a product company |
| R075 | R010 | Valencia | Junior | active | P N N N | NO | Wants football analytics |
| R022 | R006 | Madrid | Intermedio | active | Y P Y N | NO | Wants "una empresa grande de verdad"; R022 is a startup under 50 |
| R022 | R004 | Madrid | Junior | active | Y N Y N | NO | Junior, wants a big product company |
| R022 | R021 | Madrid | Junior | active | P N Y Y | NO | Full stack Junior seeking any first contract; R022 asks senior backend |
| R170 | R171 | Madrid | Director/a | active | Y Y P N | NO | Sales director, 56, wants to become an independent consultant for pymes, not an employee |
| R172 | R153 | Madrid | Intermedio | passive | P Y N N | NO | Wants SaaS, not car sales |
| R069 | R068 | A Coruña | Intermedio | not open | Y P N Y | NO | Both want a clinic partner; R068 has 4 years and is not a pelvic-floor or sports specialist |
| R176 | R039 | Valencia | Senior | not open | Y Y P P | NO (not open) | Wants fractional CFO clients, not a job |
| R176 | R040 | Valencia | Director/a | not open | Y Y P P | NO (not open) | CFO of a pyme, settling in; interim only as plan B |
| R057 | R056 | Barcelona | Junior | not open | Y Y Y N | NO (not open) | Already an MSL, not looking |
| R151 | R152 | Madrid | Junior | not open | Y N Y P | NO (not open) | Junior AE, content where he is |
| R107 | R106 | Palma | Mánager | not open | N Y Y N | NO (not open) | Revenue manager, new to Palma, not looking |
| R057 | R051 | Madrid (other region) | Senior | active | Y Y Y Y | STRICT except city | Family doctor wants pharma, "medical advisor, MSL"; R057 hires MSLs in Barcelona |
| R057 | R052 | Madrid (other region) | Senior | discreet | Y N Y Y | NEAR except city | Anaesthetist, 25 years, wants pharma; R057 asks "gente joven" |
| R023 | R074 | Valencia (other region) | Senior | passive | Y Y Y P | NEAR except city | Regulated clinical data, wants AI in trials but in Valencia; R023 is in Madrid |
| R057 | R053 | Madrid (other region) | Junior | active | P Y Y P | WEAK | Wants digital-health startups |
| R023 | R058 | Barcelona (other region) | Intermedio | active | Y P P Y | WEAK | ML postdoc, no regulated-industry experience |

(Source: b5_main.py over respuestas.json)

### Counts
- Same city (18 combinations): STRICT 1, NEAR 2, WEAK 2, NO 10, NO because not open 3.
- Same city STRICT or NEAR by city: Valencia 2, Madrid 1. STRICT, NEAR or WEAK: Valencia 2, Madrid 2, Barcelona 1. No city reaches 5.
- Candidates in same-city or same-region STRICT/NEAR/WEAK (6): passive Senior 2 (R074, R108), active Intermedio 2 (R005, R058), active Junior 1 (R073), passive Intermedio 1 (R153). Discreet 0.
- Hirer type of the 3 same-city STRICT or NEAR pairs: hiring manager R075 twice, external headhunter R151 once.
- Existing ties: R074 and R075 already have an edge, "Se conocieron en eventos o comunidades del sector", "Salud en Valencia", Débil, confianza No. R073 and R075 have none; R151 and R153 have none. (Source: relaciones.json)
- Cross-region, the cleanest match in the kit is R057 (Barcelona) with R051 (Madrid), and R051 accepts an interview (P19 Sí) and would pay up to 10 €/mes. MSL roles are often regional, so location may matter less [SPECULATION].

### Who suffers "no reply"
- Coded pain "applications or cold messages go unanswered" (VOID list, 38 people, single-reader coding from datos_kit.md, a7.py): by status active 30, passive 7, discreet 1; by seniority Intermedio 15, Senior 11, Junior 10, Mánager 2.
- Rates over the 110 open non-hirers: active 30 of 69, passive 7 of 32, discreet 1 of 9; Junior or Intermedio 25 of 59, Senior and above 13 of 51.
- What hirers ask (16 with a stated role): experienced 5, senior 3, director 2, head 1, CTO 1, junior accepted 1 (R057), any profile 2 (R062 volume, R186 bilingual). 12 of 16 want experienced people.
- Hirers whose text says their targets are not looking or already placed, 8 of 18: R022 "los buenos no están buscando", R023 "que se esté pensando moverse", R069 "aunque no estén buscando activamente", R075 "aunque no estén buscando", R167 "Los buenos no están buscando", R170 "quién podría moverse", R172 "que estén pensando moverse", R186 "ya tiene trabajo o no contesta".

### Inferences
- The validator's F2 holds with numbers: the "no reply" pain is concentrated in active and junior people, while hirers want the passive and senior population. The R075 with R073 story is a seniority mismatch by R075's own words. [SPECULATION on the market; the kit only shows it]
- If the demo keeps the company side, the defensible star pair is R075 with R074, not R073. But R074 already met R075 at a sector event and still has "confianza No", which suggests the missing piece is a reason to talk about a move, not an introduction. [SPECULATION]
- A per-city session needs at least 5 pairs; the kit has at most 2 per city. Any claim of "a session per niche and city" has to come from outside the kit (Nova or real hirers).

### Gaps
- Single reader judges fit; P vs N on seniority is the most contestable cell. Changing R073 to P would not change the city counts (it stays NEAR).
- The kit has 18 hirers and 200 people; absence of pairs partly reflects sample size, not the market.

## 2. F1: how passive or discreet candidates who fit would be reached

### Takeaway
None of the 4 passive or discreet candidates who fit a hirer uses meetups. All 4 rely on former colleagues, and the two senior health profiles live in congresses and professional societies. The channel the kit supports for them is a warm intro through someone they worked with, not an event invitation.

### Cited findings
- The 4 (STRICT, NEAR or WEAK and passive or discreet): R074, R153, R108, R052. P5: Antiguos compañeros 4, LinkedIn 3, Ferias y congresos 2, Eventos presenciales del sector 1, Comunidades online 1, Grupos de WhatsApp 1, Meetups 0, Colegio 0. P6 most useful: Ferias y congresos 2, Antiguos compañeros 1, Grupos de WhatsApp 1. (Source: b6_channels.py)
- What each one says:
  - R074 P7: "Una sociedad internacional de data management clínico, online". P12: "a los 50 me da pereza ir a un meetup lleno de chicos de 25." P17: "formato pequeño, tipo comida de 4 o 5 personas, no eventos enormes." P25: "Hoy, que me escriba alguien de Valencia me gana."
  - R153 P7: "Ninguna en serio." P13: "Fui a tres eventos de ventas SaaS este año." P25: "«¿Tienes diez minutos para contarme cómo es X?» me vale".
  - R108 P7: "A WhatsApp group of German speaking guides". P25: "If it is in German, I answer."
  - R052 P7: "La sociedad de anestesia y la de dolor. Voy a congresos desde hace 20 años." P8: "a partir de cierta edad no te ven como alguien a quien contratar". P25: "A antiguos residentes o a gente con la que he trabajado, siempre."
- Role-fit but not open (6: R039 R040 R056 R152 R068 R106), the "not looking" people hirers say they want: P5 Meetups 1 (R152, "meetups de ventas B2B"), Colegio 2, Eventos 2, Antiguos compañeros 3. P25 answers point to referrals: R040 "Casi nunca contesto a desconocidos. Si viene de parte de alguien de la asociación, entonces sí."; R056 "alguien del máster o con quien haya coincidido en un congreso"; R068 "Si me escribe un fisio de Coruña, contesto".
- Base rates, all 41 passive or discreet non-hirers, P5: LinkedIn 33, Antiguos compañeros 32, Grupos de WhatsApp 12, Colegio 10, Ferias y congresos 10, Eventos presenciales 9, Red de antiguos alumnos 7, Meetups 4, Comunidades online 3. P6: Antiguos compañeros 16, Eventos presenciales 6, Amigos y familia 5. 19 of 41 name some community, association, colegio or club in P7 (regex). Active seekers (69) by comparison: Meetups 9, Comunidades online 13.

### Inferences
- Niche technical meetups reach the active and junior population (see section 4), not the passive fit. For seniors the kit points to professional societies, congresses and ex-colleague referrals. [SPECULATION]
- The F1 experiment (A "sesión de contratación" vs B "quedada técnica con capa privada") is still worth running, but the kit predicts B's audience will look like R073 and R009, not R074. Add a C arm: "an ex-colleague or society peer asks you privately". [SPECULATION]

### Gaps
- n = 4 fitting passive or discreet candidates. Treat as cases, not rates.

## 3. The 18 hirers: in-house managers vs recruiters, needs and P18

### Takeaway
Only 10 of 18 are in-house hiring managers, and 3 of those (R017, R122, R176) list fundraising as their main challenge. Recruiters carry the "no reply" complaint (5 of 5 external ones say it literally) but pay the least. No hirer was asked about a per-meeting or per-hire price.

### Split (current employer from historial_laboral.json)
- In-house hiring managers (10): R017 CEO, R022 CTO, R023 CTO, R057 medical manager, R069 clinic owner, R075 data lead, R107 hotel director, R122 CEO, R172 sales director, R176 CEO.
- In-house talent acquisition (3): R156 (TA, US startup, remote), R157 (TA, Valencia software scale-up), R167 (talent sourcer, software company). R156 and R157 state no specific vacancy in P9 to P17.
- External recruiters or headhunters (5): R062 (ETT, "Empresa de trabajo temporal"), R151 (boutique headhunting of sales profiles), R170 (independent headhunter), R186 ("Consultora de selección internacional"), R198 (self-employed recruiter for industrial pymes).

### What each group asks for (P9, P11, P17)
- Managers want a specific scarce experienced profile and someone who can tell them who is quietly open: R069 P17 "Que me encontrara fisios con experiencia que estén pensando en cambiar, aunque no estén buscando activamente."; R172 P17 "encontrar comerciales con experiencia que estén pensando moverse"; R075 P17 "poder invitarles a algo sin que parezca que les quiero robar"; R107 P17 "Una bolsa de gente de hotel de aquí que esté disponible y que alguien de confianza me pueda recomendar." R023's P17 is a peer circle, not hiring: "Un círculo pequeño y estable de 6-8 CTOs". R022's P17 is empty. R017, R122, R176 P17 are about investors.
- External recruiters want reach and warm routes: R151 P17 "Que me diga quién de mi red conoce al candidato que busco y me ayude a pedir la presentación sin que parezca que voy de caza."; R198 P17 "que me lleve a los técnicos sin LinkedIn a través de quien sí los conoce."; R062 P17 "qué candidatos de mi zona están disponibles de verdad esta semana"; R170 P17 "quién podría moverse"; R186 P17 "me deje escribirles por donde de verdad contestan".
- In-house TA: R167 P17 "Que me diga qué desarrolladores de la zona conoce alguien de mi empresa"; R156 and R157 want peers and mentors for themselves.
- 0 of 18 ask for a hiring event in P17. 1 (R075) asks to "invitarles a algo".

### P18 "¿Pagarías por una herramienta así?" (options: No · Sí, hasta 10 €/mes · Sí, entre 10 y 30 €/mes · Sí, más de 30 €/mes · Solo si lo paga mi empresa)

| Group | n | No | Sí, hasta 10 €/mes | Sí, entre 10 y 30 €/mes | Sí, más de 30 €/mes | Solo si lo paga mi empresa |
|---|---|---|---|---|---|---|
| Hiring managers | 10 | 1 (R172) | 0 | 3 (R069 R122 R176) | 1 (R017) | 5 (R022 R023 R057 R075 R107) |
| In-house TA | 3 | 0 | 2 (R156 R167) | 0 | 0 | 1 (R157) |
| External recruiters | 5 | 2 (R062 R170) | 2 (R151 R186) | 1 (R198) | 0 | 0 |

(Source: b8_groups.py)

- P18 refers to the tool each person imagined in P17, as a monthly subscription. 3 of the 4 managers who would pay themselves (R017, R122, R176) imagined an investor tool, not a hiring tool. The only manager who would self-pay for a hiring tool is R069 (10 a 30 €/mes).
- Inbox load (P24): managers Más de 50 4, 21-50 5, 6-20 1; TA Más de 50 2, 21-50 1; external Más de 50 3, 21-50 2.

### Inferences
- G2 is confirmed and sharper: among in-house managers, 1 of 10 says "no contestan" literally (R075) and 1 of 10 would self-pay for a hiring tool (R069). The company-paid answer (5 of 10) is the real lever, but it is a budget question the kit cannot price. [SPECULATION]
- If the payer is the recruiter, the kit says they want network routing ("quién de mi red conoce"), which is a different product from a session. [SPECULATION]

## 4. The validator's format: niche meetup with a private "open to move / hiring" layer

### Takeaway
Meetups exist in the kit mainly for tech juniors in Madrid, Barcelona and Valencia. Exactly one hirer and one fitting candidate co-occur at a meetup: R075 with R073, the junior near-miss. The senior strict match does not attend meetups.

### Cited findings
- P5 "Meetups y quedadas": 29 of 200. With text mentions of meetup or quedada in P7, P8, P12 or P13: 38 of 200. (Source: b7_meetups.py)
- P5 Meetups by city: Madrid 9, Barcelona 7, Valencia 3, Bilbao 2, A Coruña 2, Santa Cruz de Tenerife 2, others 1. By area: Tecnología 10, Cultura 4, Salud 3, Ciencia 3, Retail 3, Marketing y RR. HH. 3, Finanzas 2, Derecho 1. City x area cells with 2 or more: Madrid tech 3, Barcelona tech 3, A Coruña retail 2.
- P5 Meetups by seniority: Junior 11, Intermedio 9, Senior 8, Mánager 1. By status: not open 13, active 9, passive 4, hirers 3 (R075, R167, R186).
- Union (P5 or text, 38) by city x area with 2 or more: Madrid tech R004 R021 R152; Valencia tech R009 R011 R157; Barcelona tech R168 R181 R183; Valencia health R074 R075 (R074 only because she rejects meetups); Madrid retail R005 R115; Madrid law R027 R030; A Coruña retail R111 R113.
- Co-occurrence check over all same-city hirer x open candidate pairs where both list Meetups in P5: 1 pair, R075 with R073. For the fitting pairs: R075 and R074 share no event channel in P5 (but have the events edge above); R151 and R153 both list "Eventos presenciales del sector"; R022 and R005, R057 and R058, R186 and R108 share none.
- The Valencia data meetup, as described from inside: R073 P8 "En el meetup de datos de Valencia, en cambio, son todos de marketing o de banca y lo mío les suena a chino."; R009 P13 "Fui a un meetup de datos en Valencia, sola. La charla bien, pero al final no hablé con nadie y me fui."; R157 P8 "en los meetups tech me ven como «el recruiter» y la gente se aparta un poco"; R075 P13 "Organicé una quedada de datos y salud con 15 personas y fue lo más útil del año."
- Barcelona, where the validator's format has the most material: R058 P8 "Los meetups de IA están llenos de gente de software que no sabe nada de biología" and P13 "Fui a un meetup de IA y salud que estuvo bien pero nadie estaba contratando."; R168 "Lo de los meetups funciona, pero voy poco."; R183 "meetups (regular)".

### Inferences
- The format solves the room problem for juniors and tech people, who already go. It does not bring the senior passive profile that hirers ask for: in the kit, seniors who fit ask for small dinners (R074 "comida de 4 o 5 personas", R187 "cena mensual de seis personas", R023 "círculo pequeño y estable de 6-8"). [SPECULATION]
- R157's line is a direct warning for the "hiring" layer: a visible recruiter makes people step back. The private layer is the right instinct; the venue is the open question. [SPECULATION]
- A small recurring senior dinner of 6 to 8 by niche and city, with the sealed "open to talk" layer, is the variant the kit supports best for the company side, but it supplies 1 match per city at most. [SPECULATION]

## 5. Re-check: who explicitly says good candidates do not reply

7 of 18 hirers, by regex on P9, P12, P13, P17, P25 then read (b8_groups.py and the inline regex run):

| id | Type | Verbatim |
|---|---|---|
| R062 | External (ETT) | P12 "Que los candidatos no contestan." P9 "la mitad no coge el teléfono" |
| R075 | Hiring manager | P12 "cuando escribo yo a un candidato piensa que soy una headhunter más y no contesta." |
| R151 | External (boutique) | P12 "Que los buenos AEs no contestan." P13 "Probé a mandar una plantilla a 60 AEs: contestaron cuatro." |
| R167 | In-house sourcer | P9 "Los buenos no están buscando, no contestan" P12 "escribo a 50 desarrolladores y me contestan cinco." |
| R170 | External (independent) | P12 "Que los candidatos buenos no cogen el teléfono a un número que no conocen" |
| R186 | External (international agency) | P9 "la gente bilingüe que vale ya tiene trabajo o no contesta." P12 "Escribir cuarenta mensajes y que contesten tres." |
| R198 | External (self-employed) | P9 "que no están en LinkedIn y si están no contestan." P12 "Que los técnicos no contestan" |

- By group: external recruiters 5 of 5, in-house TA 1 of 3, hiring managers 1 of 10.
- Close but not "no reply": R022 P12 "los buenos no están buscando, así que ni los ves" (cannot find them); R069 P12 "la gente con experiencia ya tiene su sitio" (they do not apply). The "11 of 18" in propuesta_v1 merges these with "no contestan"; the literal count is 7, and 9 if "not looking or not applying" is included.
- Same complaint from the candidate side, same regex (not exhaustive): R007, R051, R076, R088, R130, R190, R191 among others; the coded VOID list in section 1 is the better count (38).

## What this changes in the proposal [SPECULATION]
- F2 is confirmed by count: 1 strict same-city pair, 0 cities with 5. Either choose the candidate side (volume: 30 active people with unanswered applications) or reframe the company side as a demo of one high-value match (R075 with R074), not a session.
- F1 is confirmed by channel: the fitting passive seniors are reached through former colleagues and professional societies, not meetups.
- G1 and G2: the kit has no evidence for per-meeting pricing; in-house managers mostly say "company pays", recruiters pay up to 30 €/mes. Price must come from live interviews.
