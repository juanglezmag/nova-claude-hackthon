# Events pain x hidden intents: where they meet in the hackathon kit

Scope: the "Reinventing Networking in the AI Era" kit (200 simulated respondents built from real anonymized Spanish trajectories). Everything here is a hypothesis to test with real people. Counts come from `python3 -I` runs over the JSON files plus manual reading by one reader (classification is judgment, see Gaps). Interview sections are role-play and are labelled SIMULATED. The 10 discreet job seekers (R031 R052 R057 R083 R112 R129 R139 R155 + civil servants R071 R145) come from the prior note [datos_kit_y_entrevistas.md](../Búsqueda%20de%20empleo%20discreta/datos_kit_y_entrevistas.md) and were not re-verified.

Sources (relative to this file):
- [respuestas.json](../../kit_hackathon_networking/json/respuestas.json) (200 survey rows)
- [historial_laboral.json](../../kit_hackathon_networking/json/historial_laboral.json) (788 job stages, 222 flagged `actual = Sí`)
- [relaciones.json](../../kit_hackathon_networking/json/relaciones.json) (415 edges)
- [empresas.json](../../kit_hackathon_networking/json/empresas.json), [cuestionario.json](../../kit_hackathon_networking/json/cuestionario.json), [LEEME.md](../../kit_hackathon_networking/LEEME.md), [prompt_entrevista.txt](../../kit_hackathon_networking/prompt_entrevista.txt)

Summary table

| Question | Headline answer |
|---|---|
| How many complain about events | 122 of 200 voice at least one negative experience with in-person gatherings (incl. not being able to attend) in p08/p12/p13/p17. 57 of 200 put it in their main frustration (p12) or tool wish (p17), a regex proxy for "central". The ~52-hit regex was not too noisy, it was too narrow. |
| Top sub-pains (multi-label, of the 122) | Wrong audience 41; can't attend (schedule, kids, shifts, distance, cost) 34; shy / outsider / don't know how to approach 33; same people and cliques 23; everyone selling 22; nothing comes out / no follow-up 20; format (too big, lecture not conversation, can't choose) 14. |
| Densest pain + pay + hire | Not the 25-34 target. 25-34: 41 of 71 complain, but only 18 of those pay themselves and 4 hire. Founders: 8 of 14 complain, 7 pay, 7 hire. Mánager/C-level/Director: 24 of 33 complain, 11 pay, 12 hire. |
| Hidden intents beyond job change | 19 more people (29 with the 10 discreet seekers) have a goal they would not say out loud at an event: confidential hiring of passive candidates 6, going solo with a partner while employed 4, business succession or sale 3, employer being sold / restructuring 2 extra, unemployment or career-break stigma 4, anonymous peer comparison 1 extra. 19 of the 29 use events (p05); 17 of the 29 complain about events. |
| Pairwise test, Madrid (31 event-goers) | 9 mutual matches by my reading. 6 of the 9 are cross-area, so a same-area matcher misses them; it would propose 42 same-area pairs and only 3 of those are in the 9. 7 of the 9 depend on at least one private signal. 5 of the 9 pairs have no edge in relaciones.json. |
| Sharpest niche | Madrid "sales and talent" evening: 7 event-goers (headhunters, recruiters, AEs, sales directors), 5 complain about events, 4 hire, 4 pay themselves, and 5 of the 9 mutual matches sit inside these 7. Best for the demo. Second: colegio/association events for mid-senior people with a hidden transition (8 people, scattered across cities). |
| Simulated interviews (R181, R104, R095) | All 3 would read a pre-event brief. None would hand over the "private" part blindly: they want to choose what the other side's agent sees. Trust comes from a known referrer (another winery, the Cámara, another indie dev) and from proof the match read their actual work. Main objection: the counterpart they need (importers, publishers, local designers) is not on the platform. |

## 1. Pain 1: how many genuinely complain about events, and about what?

### Takeaway
Event pain is widespread in the kit: 122 of 200 say something negative about in-person gatherings, 57 of 200 make it central. The top complaint is not "same people" but "wrong audience": the people they need are not in the room. That favours a pre-event "who is here for you" brief over generic icebreakers.

### Cited Findings
Method: I read p08, p12, p13 and p17 (with p07 for context) for every row that a broad regex flagged (122 rows with event words in p08/p12/p13/p17, then a second sweep of the remaining 78 for words like cena, cerveza, horario, mismos, vergüenza, encuentros). A row counts if it contains a complaint about in-person events, meetups, fairs, congresses, colegio/association gatherings, breakfasts or afterworks, including "I can't go". Positive-only or neutral mentions were excluded (R048, R117, R122, R133, R165, R187, R195, R178, R024, R056 among others). Sub-pains are multi-label. (Source: [respuestas.json](../../kit_hackathon_networking/json/respuestas.json))

Counts:
- 122 of 200 genuine complainers; 81 of them list Eventos presenciales / Meetups / Ferias in p05, 89 if Colegio o asociación is included. Across the 200, 112 use at least one of Eventos / Meetups / Ferias. (Source: respuestas.json)
- 57 of 200 have the complaint in p12 or p17 (regex proxy for "this is my main problem"). (Source: respuestas.json)
- Event types named inside the complaints (regex over the 122, overlapping): jornadas/charlas/ponencias 34, colegio/asociación/cámara 24, ferias 20, meetups 20, afterwork/desayuno/cena/cóctel 18, congresos/foros 12. (Source: respuestas.json)
- 7 of 200 explicitly want to avoid events altogether and be matched 1:1 instead: R005, R012, R014, R074, R106, R138, R185. (Source: respuestas.json)

Sub-pains, counts of the 122 and strongest lines (all from respuestas.json):
- Wrong audience, 41. R012 (Málaga, 45-54, freelance tech) p12: "Los eventos de tecnología de Málaga son muy grandes y muy de startups. Tengo 50 años y no busco inversores, busco clientes." R153 (Madrid AE) p12: "Voy a un afterwork y soy el abuelo." R124 (Almería) p13: "todos eran inversores y consultores; de campo, solo yo." R019 p12: "Los eventos tech parecen pensados para chavales de 25: música alta, cerveza y todo el mundo hablando de lo mismo." R058 p13: "Fui a un meetup de IA y salud que estuvo bien pero nadie estaba contratando."
- Can't attend (schedule, children, shifts, distance, cost), 34. R014 p12: "ir a un meetup un jueves a las siete es imposible." R121 p12: "con mi horario de restaurante, de 12 a 12, no puedo ir a ningún evento." R109 p12: "Los eventos interesantes son en Madrid y para ir tienes que pagar 200 euros de avión." R123 p12: "Todo el networking del sector es en ferias, catas y cenas de proveedores a las 9 de la noche."
- Shy / outsider / don't know how to approach, 33 (includes language, accent and gender exclusion). R005 p13: "Fui a un meetup una vez. Me quedé en una esquina con la cerveza y me fui a la hora." R150 p13: "llegué a la puerta y me di la vuelta. Me sentí fatal". R089 p17: "Que me presentara a gente concreta en los eventos, tipo 'esta persona también trabaja en mediación cultural, habla con ella'. Me quitaría mucha vergüenza." R149 p12: "siempre te presentan como «la chica de diseño»."
- Same people / cliques, 23. R146 p08: "En los congresos siempre están los mismos cuatro astilleros y las mismas ingenierías. Ya no sé a quién más presentarme." R129 p08: "se forman corrillos de gente que ya se conoce, de las mismas cuatro empresas." R157 p08: "somos los mismos 40 de recursos humanos de Valencia." R138 p08: "Vas a una jornada y te encuentras a tu propio jefe. Muy endogámico."
- Everyone selling (vendors, disguised recruiting, pitching), 22. R155 p08: "Charla de 20 minutos y luego 40 de stands." R041 p12: "La sensación de que todo el mundo en un evento está ahí para vender, yo incluida. Me agota." R017 p08: "los eventos de inversión acaban siendo una cola para hablar dos minutos con un fondo." R015 p12: "o es un evento de reclutamiento disfrazado".
- Nothing comes out / no follow-up, 20. R040 (director financiero, hiring) p12: "los eventos acaban siendo un desfile de tarjetas. Pocas veces sales con algo útil." R030 p13: "Lo malo es el seguimiento: hablas un rato con alguien y luego se pierde." and p17: "Que después de un evento me recordara con quién hablé y de qué, y me sugiriera cuándo y cómo volver a escribirle." R072 p13: "conecté en LinkedIn con 10 o 12 personas. Hablar de verdad, con una."
- Format (too big, lecture not conversation, no choice of who you meet), 14. R160 p08: "En las ferias estás de pie en el stand y hablas con quien pasa, no eliges." R156 p13: "había 80 personas y hablé con dos."

What worked, for contrast: small formats. R007 "Lo que mejor ha funcionado fue un evento pequeño, de unas 20 personas"; R016 "Small dinners work much better for me"; R075 "Organicé una quedada de datos y salud con 15 personas y fue lo más útil del año"; R023 "quedar uno a uno con gente que conozco de hace años". (Source: respuestas.json)

### Inferences
- "Wrong audience" (41) plus "format: can't choose" (14) plus "same people" (23) are all versions of "I don't know who in this room is worth my time". That is exactly what an agent-to-agent pre-brief fixes. "Can't attend" (34) is not fixed by a brief and argues for async or 1:1 follow-ups as part of the product. [SPECULATION]
- "No follow-up" (20) is a cheap second feature (post-event reminder of who and why), explicitly requested by R030.
- The 7 "no events" people are a warning: for part of the market the event is the cost, not the venue.

### Gaps
- Single-reader manual classification; borderline rows (R021, R097, R135, R162, R185) could move. The "core 57" relies on a regex over p12/p17, not on reading intensity.
- The survey has no direct question on events; prevalence depends on people volunteering it in open answers, so it is likely under-counted for some and over-weighted for verbose respondents.

## 2. Segments: who has the highest density of event pain, willingness to pay and hiring power?

### Takeaway
The pain is everywhere, but money and hiring power sit with founders, C-level and managers, not with the 25-34 crowd the team targets. Among the 122 complainers, 55 would pay themselves (vs 26 of the other 78) and 21 are hiring (vs 11). The best triple overlap is small: 11 people complain, pay themselves and hire now or within 6 months.

### Cited Findings
All from respuestas.json, format "total in kit | complain | pay themselves among complainers | hire (Sí) among complainers".
- Age: 25-34: 71 | 41 | 18 | 4. 35-44: 62 | 40 | 21 | 8. 45-54: 44 | 24 | 13 | 5. 55+: 14 | 10 | 2 | 4. 18-24: 9 | 7 | 1 | 0.
- Seniority: Senior 79 | 49 | 22 | 6. Intermedio 56 | 30 | 17 | 2. Junior 32 | 19 | 5 | 1. Mánager 19 | 15 | 5 | 5. C-level 10 | 7 | 5 | 6. Director/a 4 | 2 | 1 | 1.
- p01: Empleado/a y buscando cambio 69 | 40 | 21 | 1. Empleado/a por cuenta ajena 60 | 40 | 12 | 7. Autónomo/a 41 | 23 | 14 | 5. Fundador/a o socio/a 14 | 8 | 7 | 7. Buscando empleo 7 | 5 | 0 | 0. Funcionario/a 7 | 4 | 1 | 1.
- Area (small bases): Cultura, medios y diseño 29 | 18 | 8 | 3. Tecnología 24 | 16 | 9 | 1. Finanzas y seguros 20 | 15 | 5 | 1. Industria y energía 23 | 14 | 3 | 1. Hostelería 17 | 10 | 5 | 3. Salud 17 | 8 | 2 | 3. Marketing y RR. HH. 11 | 6 | 4 | 4. Construcción 13 | 7 | 5 | 1.
- City: Madrid 31 of 48 complain; Barcelona 21 of 28; Valencia 12 of 22; Sevilla 10 of 16; Bilbao 9 of 12. Madrid also has the most event-goers: 31 of the 112.
- Tipo de empresa: Gran empresa 32 of 46 complain (20 central), the highest density among large groups, but only 2 of the 32 hire.
- Triple overlap (complain + pay themselves + hire Sí): 11 of 200, R017, R094, R095, R114, R118, R120, R143, R156, R176, R198, R200. 6 of the 11 are founders or C-level.
- Event-goers overall (112): 81 complain, 55 would pay, 27 hire. Tech 25-34 event-goers: only 6 people (R010, R021, R022, R152, R181, R183), 4 complain, 3 pay, 1 hires.
- Event types by segment: Ferias y congresos is p06 (most useful channel) for 22 people, concentrated in agro (R104, R123, R124, R195), industry (R146, R163, R165), culture/games (R092, R095, R098) and law/finance/health seniors (R031, R047, R052). Meetups are p06 for 8, mostly tech and design. Colegio/asociación is p06 for 9, mostly 45+.

### Inferences
- The 25-34 target feels the pain (41 of 71) but is the wrong payer: 4 of those 41 hire. A sponsor/company-pays model fits better than per-user fees here, which matches the team's plan; the kit supports that the "buyers" in the room are founders, managers and recruiters. [SPECULATION]
- Large-company employees complain most densely but cannot pay or hire; they overlap with the discretion segment (5 of the 10 discreet seekers are in Gran empresa per the prior note).

### Gaps
- p18 is stated willingness to pay for "a tool like this" as each respondent imagined it, not for an event brief.
- Small bases by area (2 to 29); do not quote area percentages.

## 3. Hidden intents beyond job change: what goals would people not announce at an event?

### Takeaway
Besides the 10 discreet job seekers, 19 more respondents carry a goal they would keep quiet at an event, for a total of 29 of 200. The most event-relevant are hirers who want to approach passive candidates "without looking like I'm poaching" (6) and employees planning to go solo with a partner (4). 19 of the 29 use events and 17 of the 29 complain about them.

### Cited Findings
Raw p10 counts (objective, not necessarily hidden): Cambiar de trabajo 80, Cambiar de sector 39 (17 event-goers, 12 in Madrid), Encontrar cofundador/a o socios 21 (12 event-goers), Contratar talento 17 (14 event-goers), Levantar inversión 12 (all 12 event-goers), Volver al mercado laboral 3. (Source: respuestas.json)

Manually verified hidden-intent groups (explicit = the text says it must stay quiet; implicit = the situation makes it sensitive):
- Confidential hiring of passive candidates, 6: R075 explicit, p17 "poder invitarles a algo sin que parezca que les quiero robar"; R151 explicit, p17 "me ayude a pedir la presentación sin que parezca que voy de caza"; R172 p17 "encontrar comerciales con experiencia que estén pensando moverse"; R023 p11 "gente senior de ML que se esté pensando moverse"; R022 p11 "backends senior que estén hartos de corporación"; R167 p09 "Los buenos no están buscando". All 6 use events. (Source: respuestas.json)
- Going solo with a partner while employed, 4: R050 explicit, p12 "No sé dónde se conoce a un futuro socio. No es algo que puedas preguntar en voz alta en el colegio."; R102, R121, R144 implicit (employed, planning own business, looking for a socio). 2 use events (R102, R121), R050 uses the colegio. (Source: respuestas.json)
- Business succession or sale, 3: R045 explicit, p12 "para estas cosas hace falta mucha discreción" and p17 "posibles sucesores de forma discreta"; R093 and R194 implicit (looking for someone young to take over clients / the business). 1 uses events (R194), R045 uses the colegio. (Source: respuestas.json)
- Employer being sold or restructured, preparing a quiet exit, 3 (R057 already in the 10): R171 p02 "Los socios se jubilan y probablemente se venda"; R127 p02 "Hay rumores de prejubilaciones". (Source: respuestas.json)
- Unemployment or career-break stigma, 4: R196 p09 "me cuesta muchísimo decir en voz alta que me han despedido"; R197 p12 "No le he contado a casi nadie que estoy en paro"; R110 p09 "Mi currículum tiene un agujero de cinco años"; R191 p12 "Me da vergüenza explicar que soy ingeniero y estoy de administrativo". None of the 4 use events. (Source: respuestas.json)
- Anonymous peer comparison, 2 (R023 already counted): R040 p17 "Un grupo de comparación anónimo entre directores financieros de pymes parecidas ... Sin vendedores." (Source: respuestas.json)
- Latent, not counted: R198 (freelance recruiter) p02 "Si sale un HRBP bueno en industria me lo pensaría, no lo voy a negar"; R153 (employed AE, not flagged as seeking) wants to "Saltar a un SaaS más tech". (Source: respuestas.json)
- Raising money (12) is mostly public; only R016 (after a failure) and R176 ("sin perder el control") carry a sensitive angle. Not counted as hidden.

Union: 29 of 200 (10 discreet seekers + 19). 19 of 29 list Eventos/Meetups/Ferias in p05. 17 of 29 complain about events; 14 of 29 do both (R023, R031, R040, R052, R057, R071, R075, R102, R121, R129, R139, R155, R171, R194). (Source: respuestas.json)

### Inferences
- The overlap Pain 1 x Pain 2 is 14 of 200 people who go to events, complain about them and carry a goal they would not say in the room. Small, but they are disproportionately the hirers and decision makers (R023, R040, R075, R171, R172 class).
- The hiring side is the more monetisable hidden intent: hirers want to reach people who are quietly open, and quietly open people want to be found without announcing it. That is the two-sided match a private agent layer enables and a public badge ("open to work") cannot. [SPECULATION]
- Stigma cases do not go to events; they are not this product's audience.

### Gaps
- "Would not announce" is inferred from text for the implicit cases; only 6 of the 19 say it explicitly (R075, R151, R050, R045, R196, R197).
- Hidden intents could exist in rows that never write them; the kit cannot show what people did not say.

## 4. Pairwise test: Madrid event, hidden goal of one side vs offer of the other

### Takeaway
Among the 31 Madrid event-goers I found 9 mutually beneficial pairs. 6 of the 9 are cross-area and would be missed by a same-area matcher; that matcher would propose 42 pairs of which only 3 are in my list. 7 of the 9 need at least one private signal (quietly open to move, employer being sold, confidential hiring).

### Cited Findings
Setup: attendees = Madrid residents with Eventos presenciales, Meetups or Ferias in p05: 31 of 200 (Madrid is the city with most event-goers; Barcelona 19, Valencia 13). 465 possible pairs. Mutual = each side's p10/p11 need is served by the other's p22/p23/current employer/p22b mentoring topic. Current employer from historial_laboral.json `actual = Sí`; existing ties from relaciones.json. (Sources: respuestas.json, historial_laboral.json, relaciones.json)

The 9 mutual pairs (area A / area B; existing edge):
1. R170 x R171 (Marketing y RR. HH. / Derecho y consultoría; edge "Amigos/conocidos de la ciudad", Media, confianza Quizá).
2. R171 x R172 (Derecho / Industria y energía; no edge).
3. R172 x R198 (Industria / Marketing y RR. HH.; no edge).
4. R151 x R153 (Marketing y RR. HH. / Tecnología; no edge).
5. R151 x R152 (Marketing y RR. HH. / Tecnología; no edge).
6. R095 x R097 (both Cultura, medios y diseño; edge Débil, Quizá).
7. R020 x R023 (Ciencia e investigación / Salud; no edge).
8. R023 x R053 (both Salud; edge Media, Sí: already connected).
9. R004 x R022 (both Tecnología; edge Débil, No).

Same-area public baseline: 42 of the 465 pairs share area (9 share the exact sector label); 3 of those 42 are in the 9 above (pairs 6, 8, 9). (Source: respuestas.json)

Five concrete pairs and why:
- R170 x R171. R171 (directora comercial, 55+) p02 "Los socios se jubilan y probablemente se venda" and p11 wants "Gerentes de pymes de 20 a 100 personas que no tienen director comercial". R170 (headhunter of commercial directors, 55+, hiring now) p11 "Dueños y gerentes de pymes que necesiten un director comercial ... Y algún headhunter de mi quinta con quien repartir encargos"; mentoring topic "Reinventarse pasados los 55". R171 is a candidate or a partner for R170; R170 is the door to the pymes R171 needs. They already know each other (Media) but the trigger, her firm's sale, is private. (Source: respuestas.json, relaciones.json)
- R171 x R172. R172 (director de ventas, hiring now) p09 "Montar un equipo comercial desde cero para una marca que nadie conoce todavía". R171's mentoring topic p22b: "Montar un equipo comercial en una pyme que nunca lo ha tenido", and p09 she needs "los primeros clientes sin el paraguas de una empresa". R172 can be her first client; she gives him the know-how he lacks. Different areas, no edge. (Source: respuestas.json)
- R172 x R198. R172 p17 "encontrar comerciales con experiencia que estén pensando moverse" (confidential hiring). R198 (freelance recruiter, hiring for clients) p11 wants "Gerentes y directores de planta de pymes industriales de Madrid" as clients, and privately p02 "Si sale un HRBP bueno en industria me lo pensaría". Client for her, sourcing for him. No edge. (Source: respuestas.json)
- R151 x R153. R153 (AE, 35-44, employed, not flagged as seeking) p09 "Saltar a un SaaS más tech con un ticket más alto" and p11 "algún recruiter interno de scale-ups que me diga sinceramente si mi perfil encaja". R151 (headhunter of SaaS AEs, hiring now) p12 "los buenos AEs no contestan" and p17 "sin que parezca que voy de caza". Candidate for R151, honest market read for R153. No edge. (Source: respuestas.json)
- R095 x R097. R097 works at Estudio Cadelo (E283) and is "Empleado/a y buscando cambio": p02 "Quiero un puesto a jornada completa en un estudio más grande". R095 lists Estudio Cadelo in p26, wants founders of studios that signed with a publisher, and will hire in 6 months (p23). She can tell him how her studio works with publishers; he is a hiring founder who could take her on or refer her. A sector matcher pairs them, but cannot surface that she wants out, which she cannot say in front of her own studio. (Source: respuestas.json, historial_laboral.json)

Other: R151 x R152: R152 (AE at Bransera, E107) wants a mentor to grow; R151's mentoring topic is "Pasar de SDR a AE sin carrera y prepararse el role play" and R151 lists Bransera in p26. R022 (CTO) also works at Bransera, so R151's interest in "heads of sales" there makes the conversation sensitive for R152. (Source: respuestas.json, historial_laboral.json)

Single-sided insider matches worth noting (not counted as mutual): R038 targets Parferel (E137) where R037 works; R036 also targets Parferel and offers "Preparar un caso de LBO" mentoring, which is exactly what R038 asks for. R026 targets Enercia (E022), where R022 used to work. (Source: respuestas.json, historial_laboral.json)

### Inferences
- The value of the private agent layer shows up in the cross-area pairs: the sales/talent cluster (R151, R152, R153, R170, R171, R172, R198) produces 5 of the 9 mutual pairs, and none of them share an area label.
- Precision argument for the pitch: a public matcher in this room would surface 42 pairs with 3 hits; the hidden-goal matcher surfaces 9 with 9 (by construction of my reading). Treat this as illustrative, not as a measured precision. [SPECULATION]
- 4 of the 9 pairs already have an edge but low trust (Quizá/No). The brief's job is not only discovery but giving a reason to talk.

### Gaps
- "Mutual" is one reader's judgment, not an algorithm; a second reader should redo it blind.
- relaciones.json only covers ties inside the 200; absence of an edge does not mean they are strangers in real life.
- The kit has no attendance data for a specific event; "attendee" is a proxy from p05 + city.

## 5. Candidate niches ranked

### Takeaway
The sharpest niche for the demo is a Madrid "sales and talent" evening (7 people, 5 mutual pairs among them, 4 hirers). The most defensible business niche is professional association / colegio events for mid-senior people with a hidden transition, but it is spread across cities and harder to demo.

### Cited Findings
All counts from respuestas.json; "pay" = would pay themselves (p18 Sí); "hire" = p23 Sí now or within 6 months.

| Niche | People in kit | Complain about events | Pay / company pays / hire | Pain intensity (evidence) | Likely payer | Demo-ability with kit data |
|---|---|---|---|---|---|---|
| A. Madrid sales and talent evening (headhunters, recruiters, AEs, sales directors) | 7: R151 R152 R153 R170 R171 R172 R198 | 5 | 4 / 0 / 4 | Medium: R153 "soy el abuelo"; R170 "en los foros de dirección comercial ya hay más headhunters que directores"; R198 "me ven como 'la de recursos humanos que viene a vender algo'" | Recruiters/headhunters (4 hire now) and the hiring companies; R151/R170 earn per placement | High: 5 mutual pairs among 7, 4 accept interview (p19). 14 sales/talent roles in all of Spain if the demo needs more |
| B. Colegio / association events, mid-senior with a hidden transition (succession, partner, quiet exit) | 50 colegio users; 8 with a hidden intent (R031 R040 R045 R050 R057 R071 R083 R171) | 28 of 50; 6 of 8 | 21 / 7 / 9 (of 50) | High for the 8: R050 "No es algo que puedas preguntar en voz alta en el colegio"; R045 "hace falta mucha discreción" | The colegio or association (membership value) [SPECULATION] | Low-medium: the 8 are in 6 cities, few pairs meet in one room |
| C. Trade fairs in industry, agro, retail, construction (exhibitors and visitors) | 18 Ferias users in those areas | 14 | 6 / 3 / 2 | High per person: R104 "te pasas tres días sirviendo copas a gente que solo quiere beber gratis"; R160 "no eliges"; R163 "en las misiones comerciales te montan agenda con gente que no siempre encaja" | Fair organiser or exhibitors [SPECULATION] | Low: the counterpart (importers, buyers) is not in the kit |
| D. Health and science congresses (clinicians moving to industry, health-tech hirers) | 13 event-goers in Salud + Ciencia | 10 | 4 / 5 / 4 | Medium-high: R052 "la gente de la industria se acerca a vender su producto"; R053 "llenos de consultores y de gente vendiendo" | Pharma sponsor, but that is the conflict the attendees complain about | Medium: R023 x R053 and R020 x R023 pairs; 2 discreet seekers (R052, R057) |
| E. The team's target: 25-34 event-goers in Madrid + Barcelona | 20 (only 6 are tech 25-34) | 15 | 9 / 4 / 3 | Medium: SHY and SAME dominate (R005, R027, R181) | Sponsors only; the attendees rarely hire | Medium: pairs are mostly peer-to-peer, few hirers |

Founders/C-level event-goers (14: R016 R017 R018 R022 R023 R094 R095 R120 R122 R143 R176 R177 R178 R195) are the best payers in the kit (11 pay themselves, 11 hire) and could be the "buyer" side of niche A or E. (Source: respuestas.json)

### Inferences
- A is the demo; B is the business hypothesis to validate with real colegios. Combining A's mechanics (hirers + quietly open candidates in one room) with B's channel (associations already run the events) is the sharpest intersection of the two pains. [SPECULATION]
- E keeps the team's audience but weakens the "sponsors pay" story unless hirers or recruiters are deliberately mixed in.

### Gaps
- No real event data, ticket prices or sponsor budgets in the kit; payer column is inference.
- Niche A is 7 people: a demo, not a market size.

## 6. Simulated interviews (SIMULATED: Claude role-playing rows with prompt_entrevista.txt)

### Takeaway
SIMULATED. All three would read a pre-event brief; none would let an agent share private goals without controlling what the other side sees. Trust comes from a known referrer and from evidence that the match looked at their real work. The blocking objection is supply: the counterpart they need is not on the platform.

### Cited Findings
Selection: p19 = Sí and event-goers. Tech 25-34: R181 (UX, Barcelona, p06 Meetups). Industry/trade fair: R104 (export, family winery, Logroño, p06 Ferias). Founder: R095 (indie studio, Madrid, p06 Ferias; also in pair 6). Each was role-played strictly from its row; lines marked [imagined] go beyond the row. (Source: respuestas.json, prompt_entrevista.txt)

R181, UX designer, 25-34, Barcelona (SIMULATED)
- Private goals to an agent? Would share "I want local designers, not other Brits" freely. Salary is the private bit (p11 "I have no idea if I'm being paid fairly"): "I'd tell the agent, but I don't want it opening with that to a stranger." [imagined]
- Read a brief before a meetup? Yes, it maps to her p08 ("first beer and then everyone goes back to their bubble"): "If it tells me who to talk to after the first beer, brilliant."
- Trust? p25: someone who "mention[s] something I actually designed" or writes in slow, simple Spanish. Objection 1: if the brief reads like the AI DMs in p21 ("praising my 'impressive journey'"), it goes to archive. Objection 2: language level must be part of the match, or she gets paired with people she cannot follow (p12). Pays up to 10 EUR/month, does not hire.

R104, export manager, family winery, Logroño (SIMULATED)
- Private goals? Would share target markets and the type of importer. Would not let her agent reveal which importers they already sell to: p08 "nadie te cuenta a qué importador le vende. Se comparte poco." Her own private goal, leaving the law practice for the wine (p02 "me da vértigo"), "no tiene por qué saberlo nadie en una feria." [imagined]
- Read a brief before a fair? Strong yes, it is her p17 ("qué importadores trabajan con bodegas parecidas a la nuestra y quién de mi entorno los conoce"). Would pay 10-30 EUR/month (p18).
- Trust? p25: "Que venga de otra bodega o de alguien de la Cámara." Objection 1: sounds like the export agencies that sold her fair agendas: "Tres reuniones y ninguna venta" (p13); she now archives those messages unread (p21). Objection 2: "¿Los importadores van a tener agente? Si solo lo usamos las bodegas, es otra lista de expositores." [imagined]

R095, cofounder of an indie studio, Madrid (SIMULATED)
- Private goals? Would tell the agent they have six months of runway (p02) but "ni loco" let it reach a publisher's agent: "Si saben que vamos con la lengua fuera, nos aprietan." [imagined] Wants a switch for what is shareable.
- Read a brief before a fair? Yes: p17 asks for publishers that fit "y quién lleva el scouting en cada uno"; his stand brought "de publishers solo vinieron dos" (p13).
- Trust? The match must show it read the game: p21 "Uno nos felicitó por un juego de plataformas y el nuestro no lo es." Referrals from other indie devs work (p25). Objection 1: publishers will not use it unless the fair makes them. [imagined] Objection 2: pays up to 10 EUR/month; the payer must be the fair or a sponsor. On the R097 angle: happy to talk to someone from Estudio Cadelo, "y si es buena y nos sale la ronda, la contratamos." [imagined]

Recorded objections across the three (SIMULATED):
1. "The other side isn't there": importers, publishers, local designers (all 3).
2. Disclosure control: share with my agent, not automatically with theirs (all 3).
3. AI-sounding briefs or intros get archived (R181, R104, R095 all mention template messages in p21).
4. Only referrals from a known source are trusted (R104 Cámara/bodega, R095 indie devs).
5. Willingness to pay is low (10 or 10-30 EUR); payer must be organiser or sponsor.

### Inferences
- The interviews support the "organiser or sponsor pays and brings both sides" model and argue for a per-field disclosure control in the agent ("my agent knows, your agent only learns X if we both match"). [SPECULATION]
- None of the three is a discreet job seeker; the hidden-goal angle surfaced as competitive secrecy (R104) and negotiating weakness (R095), a broader framing than job change.

### Gaps
- Role-play cannot validate demand; every [imagined] line is a hypothesis.
- No interview was run with a hirer from niche A (R151, R170, R171 accept interviews and would be the next three to test).
