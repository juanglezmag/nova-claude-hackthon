# Job fairs and hiring events: what seekers and hirers in the hackathon kit actually need

Scope: the Nova "networking profesional" kit, 200 respondents. Per [LEEME.md](../../kit_hackathon_networking/LEEME.md) the data is NOT real survey data: trajectories are real Spanish careers, anonymised (invented names and companies, shifted dates), but the answers are simulated "a partir de esa trayectoria y de los problemas de networking que vemos en Nova". LEEME itself says it is "un punto de partida para descubrir problemas, no una validación". Every count below is "X of N" from `python3 -I` scripts over the JSON files (scripts a1.py to a7.py in the session scratchpad); open-text pains are coded by one reader (me) after reading every seeker's p09, p12 and p13.

Sources (relative to this file): [respuestas.json](../../kit_hackathon_networking/json/respuestas.json) (200 rows), [historial_laboral.json](../../kit_hackathon_networking/json/historial_laboral.json) (788 stages), [relaciones.json](../../kit_hackathon_networking/json/relaciones.json) (415 edges), [cuestionario.json](../../kit_hackathon_networking/json/cuestionario.json), prior notes [datos_kit_y_entrevistas.md](../Búsqueda%20de%20empleo%20discreta/datos_kit_y_entrevistas.md) and [kit_eventos_y_cruce.md](../Eventos%20y%20búsqueda%20discreta%20nicho/kit_eventos_y_cruce.md).

Summary table

| Question | Answer from the data |
|---|---|
| Flawed premise check | The kit barely knows job fairs: 2 of 200 mention a job fair (foro/feria de empleo), both negative, both university fairs "todo consultoras". "Ferias y congresos" in P5 (51 of 200) are trade fairs and congresses, not hiring events. Students: 2 of 200; aged 18-24: 9 of 200. A "big job fair for students/grads" product has almost no evidence here. |
| Job seekers | 112 of 200 (P10 Cambiar de trabajo / sector / Volver al mercado, or P1 buscando). Of these: 69 employed-and-looking, 20 employed not flagged, 10 freelance, 7 unemployed, 5 civil servants, 1 student. 80 want to change job, 39 change sector. |
| Top seeker pains (of 112, multi-label) | Filtered by a label before anyone talks to them (49, incl. 16 age 45+); hidden market, jobs go by contacts they lack (41); applications and cold messages go unanswered (38); asking feels like begging (28); don't know what the employer really wants (15); recruiter/open-to-work inbound is irrelevant (16). |
| Hirers | 32 of 200 say they hire now or in 6 months, but only 18 state a talent need in text (8 are recruiters). The other 14 are looking for clients, investors or partners. |
| Hirer pains (of 18) | Good candidates are passive or do not reply 11; their messages drown in recruiter/AI spam 5; want to verify claims or real availability 4; want warm intros through someone they know 5. 17 of 18 get 21+ unsolicited messages/month. |
| Who pays (P18) | Seekers: 41 of 112 would pay themselves, 7 only if employer pays, 64 No. Talent hirers: 9 of 18 pay themselves, 6 company pays, 3 No. Hirers carry the payer; seekers mostly do not. |
| Past job channels | No channel field in the data. In text, 7 people say how they got a job: 6 via contacts/referrals, 1 via LinkedIn portfolio, 0 via job fairs, 0 via portals. "Antiguos compañeros" is the most useful channel (P6) for 63 of 200 and 45 of 112 seekers. |
| Co-located segment for a demo | Madrid tech + sales: 6 talent hirers (R022 R023 R151 R170 R172 R198) and 6 matching candidates (R004 R005 R006 R021 R097 R153). Valencia health-data: hirer R075 (+ TA R156, R157) and candidates R073, R074, R010, R011. Enough for a demo, not to "fill" an event. |
| Discretion | 10 of 200 genuine confidential job searchers (prior note, re-checked by regex: same 10 plus R045, whose case is business succession). |

## 1. How many want to change job or sector, are unemployed, students, employed-and-looking? By age, city, sector

### Takeaway
112 of 200 are job seekers by a broad definition, overwhelmingly employed people wanting to move (69 employed-and-looking), not students or the unemployed (1 student and 7 unemployed among them). They are 25-44 (78 of 112), concentrated in Madrid (34 of 112).

### Cited Findings
Method: seeker = P10 contains "Cambiar de trabajo", "Cambiar de sector" or "Volver al mercado laboral", OR P1 is "Empleado/a y buscando cambio" or "Buscando empleo". (Source: [respuestas.json](../../kit_hackathon_networking/json/respuestas.json))
- Whole kit, P1: Empleado/a y buscando cambio 69; Empleado/a por cuenta ajena 60; Autónomo/a 41; Fundador/a o socio/a 14; Buscando empleo 7; Funcionario/a 7; Estudiando 2. No one is "En pausa". (Source: respuestas.json)
- P10: Cambiar de trabajo 80; Cambiar de sector 39; both 10; union 109; Volver al mercado laboral 3; Preparar entrevistas con alguien de dentro 41 (39 of them are seekers). (Source: respuestas.json)
- Seekers 112, by P1: Empleado/a y buscando cambio 69; Empleado/a por cuenta ajena 20; Autónomo/a 10; Buscando empleo 7; Funcionario/a 5; Estudiando 1. (Source: respuestas.json)
- Unemployed (P1 Buscando empleo), 7: R021 (25-34 Madrid, tech), R060 (25-34 Granada, agro), R073 (25-34 Valencia, bioinformatics), R086 (25-34 Bilbao, design), R162 (18-24 Sevilla, marketing), R196 (45-54 Madrid, retail buyer, dismissed), R197 (35-44 Barcelona, ex-shop manager). (Source: respuestas.json)
- Students and recent grads: Estudiando 2 (R188 Granada heritage, R189 Granada); 18-24 band 9 people (R009 R011 R089 R128 R162 R188 R189 R190 R195); Junior with 3 years or less of total experience 17. (Source: respuestas.json)
- Seekers by age (seekers / total in band): 18-24 6/9; 25-34 42/71; 35-44 36/62; 45-54 24/44; 55+ 4/14. Cambiar de sector by age: 25-34 16, 35-44 11, 45-54 10. (Source: respuestas.json)
- Seekers by city: Madrid 34/48; Barcelona 14/28; Valencia 11/22; Sevilla 11/16; Bilbao 7/12; Granada 4/8; Málaga 3/9; every other city 3 or fewer. Employed-and-looking alone: Madrid 23, Barcelona 7, Valencia 7. (Source: respuestas.json)
- Seekers by area: Cultura, medios y diseño 17/29; Industria y energía 15/23; Finanzas y seguros 12/20; Tecnología 11/24; Salud 8/17; Hostelería 8/17; Construcción 8/13; Derecho y consultoría 7/10; Sector público 6/10; others 5 or fewer. (Source: respuestas.json)
- Seekers by company type: Sector público 14/15 and Gran empresa 33/46 are the densest; Autónomo 12/44 the least. (Source: respuestas.json)
- Seekers by seniority: Senior 41, Intermedio 41, Junior 18, Mánager 11, Director/a 1, C-level 0. (Source: respuestas.json)
- Satisfaction with network (P14, 1-5): seekers average 2.35 vs 2.70 for the other 88. 48 of 112 seekers accept an interview (P19). (Source: respuestas.json)

### Inferences
- The kit's job seeker is a 25-44 employed professional trying to move or switch sector, not a student at a university job fair. A product aimed at "large job fairs" would be designed for a population the data barely contains. [SPECULATION]
- Large-company and public-sector staff are the densest seeker groups; they overlap with the discretion segment (section 7).

### Gaps
- Simulated answers: prevalence cannot be generalised to the Spanish labour market.
- "Seeker" is my definition; a narrower one (P1 only) gives 76 of 200.

## 2. Job-search pains in open text (max 6), with counts and quotes

### Takeaway
96 of the 112 seekers voice at least one job-search pain. The biggest is not "too few events" but being filtered by a label (age, no degree, years, wrong sector, foreign experience) before a human ever talks to them, followed by the hidden market (jobs go through contacts they lack) and silence after applying.

### Cited Findings
Method: I read p09, p12 and p13 for all 112 seekers and coded each manually (multi-label). Pains about networking in general (no time for evening events, geography) were not coded here; the prior events note counts them (34 of 200 "can't attend"). Lists of ids are in script a7.py. (Source: respuestas.json)

1. Filtered by a label before anyone talks to you, 49 of 112 (of which age 45+ explicitly: 16). Self-pay in P18: 15 of 49.
   - R130 p13: "Mandé el CV a todas las promotoras de Aragón, dos entrevistas y en las dos me dijeron que buscaban un perfil más junior. Más claro, agua."
   - R115 p09: "Las ofertas de oficinas piden grado y yo tengo FP aunque llevo 10 años con el producto."
   - R200 p12: "El edadismo, que nadie reconoce pero existe. Mandas mensajes, te dejan en visto y a los tres meses ves que han contratado a un junior."
2. Hidden market: vacancies are not published and go through contacts they lack, 41 of 112. Self-pay 12 of 41.
   - R003 p12: "Que en arquitectura no hay ofertas, hay 'conocer a alguien'. Y si no conoces a nadie en Madrid o fuera, estás vendida."
   - R191 p09: "Aquí las pocas empresas industriales se conocen todas y contratan por recomendación. Si no conoces a alguien dentro, ni te enteras de que hay vacante."
   - R179 p09: "los puestos buenos se cubren antes de publicarse, y a mi edad de los procesos abiertos ya no te llaman."
3. Applications and cold messages go unanswered, 38 of 112. Self-pay 16 of 38.
   - R073 p13: "Aplicar a ofertas: 40 candidaturas, 3 entrevistas, 0 ofertas."
   - R011 p12: "Cuando estaba parado mandé unas 150 candidaturas. Las entrevistas que salieron fue porque alguien me conocía."
   - R139 p13: "Mandé el CV a dos tier 1 por la web y nada. Ni respuesta."
4. Asking for help feels like begging, shame or "molestar", 28 of 112. Self-pay 10 of 28.
   - R196 p12: "Pedir ayuda. Escribir 'estoy buscando' me cuesta la vida."
   - R180 p12: "Me da corte presentarme en plan 'hola, quiero trabajar en tu fundación'."
   - R021 p12: "Que el networking parece pedir trabajo con otras palabras. Y la gente se da cuenta."
5. Don't know what the employer really wants; no feedback after failing, 15 of 112 (8 of 15 would pay themselves, the highest ratio of the six).
   - R114 p13: "En uno llegué a la final y me dijeron que me faltaba experiencia corporativa. Nadie me explicó qué significa eso exactamente."
   - R029 p13: "Uno salió mal porque no sabía nada de la empresa por dentro. Habría estado bien hablar antes con alguien de allí."
   - R006 p12: "Pides ayuda y te dicen 'pásame el CV y te refiero' y ya. No es eso, yo quiero entender qué hago mal."
6. Inbound from recruiters / "open to work" is irrelevant (same job, courses, scams, other countries), 16 of 112.
   - R028 p13: "Actualicé LinkedIn y puse que estaba abierto, me escriben headhunters para lo mismo que ya hago."
   - R052 p13: "puse lo de open to work. Me escriben sobre todo agencias para irme a Francia o a Noruega. No era eso."
   - R043 p13: "Me escriben para trabajos en remoto que parecen estafas o para cosas muy junior."
- 16 seekers have none of the six (mostly network-building or time complaints): R065 R074 R108 R124 R131 R132 R138 R140 R144 R145 R149 R164 R171 R183 R185 R198. (Source: respuestas.json)

### Inferences
- Pains 1, 3 and 5 are what an agent-based pre-screen could address: a human conversation that happens despite the label, a guaranteed answer, and a reason for a "no". Pain 2 (hidden market) argues for including employers who never publish. [SPECULATION]
- Pain 4 means the product should not make the seeker "ask"; a double opt-in where both sides already said yes removes the begging feeling. [SPECULATION]
- Pain 6 is a warning: candidates already discard generic recruiter outreach; an AI agent that pings them generically would join that pile.

### Gaps
- Single-reader coding; borderline rows (for example R026 low reply rate counted as VOID, R153 counted as LABEL) could move.
- Pain counts depend on what people volunteered in open text; no structured question on job search pains exists.

## 3. Job fairs, sector events, university events: how many go, what they say

### Takeaway
Job fairs are nearly absent: 2 of 200 mention one, both negative. Sector events are common (112 of 200 use events, meetups or fairs) but they are trade fairs and congresses where people go to sell or meet peers, and seekers who used them for job hunting got contacts, not offers.

### Cited Findings
- Regex for job fairs (feria/foro de empleo, job fair, jornadas de empleo, empleabilidad) across all open fields: 2 of 200. R128 p13: "Fui a un foro de empleo de la uni y eran todo consultoras y empresas de automoción otra vez. No me sirvió de nada." R189 p13: "Ferias de empleo de la universidad: muchas consultoras y poca farma. Un congreso de estudiantes que estuvo bastante bien." (Source: respuestas.json)
- University career services, 4 more, all negative: R058 p12 "los eventos de carreras fuera de la academia que organiza la universidad son siempre las mismas tres charlas genéricas"; R059 p13 "Me apunté a la bolsa de empleo de la universidad pero solo salen becas"; R191 p13 "Dejar el CV en la bolsa de empleo de la universidad y mandarlo a empresas del polígono. No contestaron."; R162 p13 "Fui a una jornada de emprendimiento de la universidad y me fui a la media hora." (Source: respuestas.json)
- P5 channels, whole kit / seekers: any of Eventos del sector, Ferias y congresos, Meetups 112/200 vs 53/112; Ferias y congresos 51 vs 23; Eventos presenciales del sector 57 vs 26; Meetups 29 vs 13; Red de antiguos alumnos 35 vs 23; Colegio o asociación 50 vs 23. (Source: respuestas.json)
- P6 most useful channel, seekers: Antiguos compañeros 45 of 112; LinkedIn 13; Eventos del sector 10; Ferias y congresos 9; Red de antiguos alumnos 2. (Source: respuestas.json)
- Seekers with Ferias in P5 by area: Cultura 5, Industria 5, then 2 or fewer. (Source: respuestas.json)
- Positive fair-based job hunting, 2 cases: R060 p13 "Fui a una feria hortofrutícola con el CV impreso. Fue raro pero conseguí dos contactos. Mejor que 30 candidaturas online."; R097 p13 "La revisión de portfolio en la feria fue lo mejor del año." (Source: respuestas.json)
- Negative fair experiences from seekers: R139 p08 "En la feria son todo stands de empresas grandes que no te hacen ni caso si no vas a comprar."; R144 p13 "Fui a una feria inmobiliaria y solo había agencias."; R127 p13 "Un compañero me dijo de ir a una feria de eólica marina en Vigo y no fui por el turno." (Source: respuestas.json)
- Prior note (not re-verified here): 122 of 200 voice some complaint about in-person events; top sub-pains "wrong audience" 41 and "can't attend" 34. (Source: [kit_eventos_y_cruce.md](../Eventos%20y%20búsqueda%20discreta%20nicho/kit_eventos_y_cruce.md))

### Inferences
- The one job-fair complaint that repeats (R128, R189) is "the wrong employers were there" (consultoras), the same "wrong audience" pain the prior note found for events in general. A pre-screen that tells a candidate which exhibitors are worth visiting fits that, but the base is 2 people. [SPECULATION]
- The two positive cases (R060, R097) were a concrete, scheduled moment with a relevant counterpart (portfolio review, growers at the stand). That supports pre-arranged 1:1 slots over open stands. [SPECULATION]

### Gaps
- The survey never asks about job fairs directly; absence of mentions is weak evidence of absence.
- No data on fair attendance numbers, exhibitor fees or outcomes.

## 4. Hirers: how many, complaints, what they would pay for; seekers vs hirers WTP

### Takeaway
32 of 200 say they hire, but only 18 actually describe a talent need; the rest want clients, investors or partners. The 18 complain that the good candidates are passive and do not answer, and that their messages drown in identical recruiter/AI outreach. Hirers are the side with a payer: 15 of 18 would pay themselves or via their company, against 48 of 112 seekers.

### Cited Findings
- P23: No 130; No decido yo, pero influyo 38; Sí, ahora mismo 20; Sí, en los próximos 6 meses 12. All 17 with "Contratar talento" in P10 are among the 32. (Source: respuestas.json)
- Note the P23 wording: "¿Estás contratando (o subcontratando)...?". Reading p09/p11/p17 of the 32, 18 state a talent need: recruiters R062 R151 R156 R157 R167 R170 R186 R198 (all 8 recruiters in the kit) and hiring managers R017 (head of sales) R022 (backend seniors) R023 (ML) R057 (MSLs) R069 (fisio) R075 (bioinformáticos) R107 (hotel staff) R122 (CTO con equity) R172 (vendedores) R176 (director financiero). The other 14 (R018 R040 R045 R064 R094 R095 R113 R114 R118 R120 R121 R143 R195 R200) write about investors, clients, partners or a successor. (Source: respuestas.json)
- Hirer complaints, of the 18 (multi-label, my coding):
  - Good candidates are passive or do not reply, 11 (R022 R023 R062 R069 R075 R151 R167 R170 R172 R186 R198). R022 p12: "Para contratar dependes de LinkedIn y de headhunters carísimos. Y los buenos no están buscando, así que ni los ves." R069 p12: "cuando publico una oferta solo me escriben recién graduados y yo necesito a alguien con experiencia. Y la gente con experiencia ya tiene su sitio."
  - Message lost among identical recruiter/AI outreach, 5 (R062 R075 R151 R167 R198). R167 p12: "escribo a 50 desarrolladores y me contestan cinco. Como todo el mundo les manda lo mismo hecho con IA, cuesta un montón que te lean." R075 p12: "cuando escribo yo a un candidato piensa que soy una headhunter más y no contesta."
  - Want a warm intro through someone they know, 5 (R057 R107 R151 R167 R198). R167 p11: "acá un nombre recomendado vale más que cien mensajes."
  - Want to verify claims or real availability (pre-screen), 4 (R062 R151 R167 R186). R151 p17: "que distinga a los AEs que de verdad hacen números de los que solo lo ponen en el perfil." R062 p17: "Algo que me dijera qué candidatos de mi zona están disponibles de verdad esta semana y me ayudara a avisarles sin que parezca spam." R186 p12: "Escribir cuarenta mensajes y que contesten tres. Y que de esos tres alguno no hable el idioma que pone en el perfil."
  (Source: respuestas.json)
- Inbox load (P24), talent hirers: Más de 50 9, 21-50 8, 6-20 1. (Source: respuestas.json)
- Events: 14 of 18 talent hirers use events/meetups/fairs (P5); only 4 list Ferias y congresos. (Source: respuestas.json)
- Willingness to pay, P18 (no question asks what they would pay for specifically; P18 refers to "una herramienta así" as each person imagined it in P17):
  - Seekers (112): No 64; hasta 10 € 22; 10-30 € 18; >30 € 1; solo si paga mi empresa 7. Self-pay 41 of 112.
  - Talent hirers (18): solo si paga mi empresa 6; 10-30 € 4; hasta 10 € 4; >30 € 1; No 3. Self-pay 9 of 18, plus 6 company-paid.
  - All 32 P23-Sí: 10-30 € 9; No 8; company 6; hasta 10 € 6; >30 € 3. Self-pay 18 of 32. The other 168: self-pay 63 of 168.
  (Source: respuestas.json)
- What hirers describe as the ideal tool (P17) is network routing, not events: R151, R167, R198 all ask "quién de mi red conoce" the candidate, plus a filter for real skills. (Source: respuestas.json)

### Inferences
- Who pays: the company/recruiter side. Seekers mostly say No (64 of 112), and the 7 seekers who would only use it if their employer pays are a contradiction for a job-change tool. [SPECULATION]
- Why a company would use it: to reach passive, pre-qualified people who will actually answer, without looking like "una headhunter más". That is a double opt-in pitch, and it matches 11 of 18 hirers' main complaint. [SPECULATION]
- Why a person would use it: to get a real conversation past the label filter, an answer instead of silence, and insider context before the interview (pains 1, 3, 5). [SPECULATION]

### Gaps
- No price question tied to a hiring event or per-hire fee; P18 is a monthly-subscription framing.
- 18 is a small base; no percentages should be quoted for it.

## 5. Which channels got them their past jobs

### Takeaway
The data has no "how did you get this job" field. Where people say it in text, contacts and referrals win (6 of 7 mentions), and no one credits a job fair or a job portal. Hirers say the same about how they fill roles.

### Cited Findings
- historial_laboral.json has persona, empresa, puesto, dates and "actual", no acquisition channel. (Source: [historial_laboral.json](../../kit_hackathon_networking/json/historial_laboral.json), [cuestionario.json](../../kit_hackathon_networking/json/cuestionario.json))
- Explicit "how I got a job" mentions (regex for me recomendó / me llamó / por un conocido / salió por / boca a boca, then read): referral or contact 6 (R001 "un antiguo jefe que me recomendó para el puesto que tengo ahora"; R056 "el puesto actual me llegó porque una excompañera del máster me recomendó"; R131 exjefe recommended him; R142 "Lo único que funcionó fue un conocido que me recomendó para este trabajo"; R166 "los trabajos siempre me han salido por alguien conocido"; R011 interviews came "porque alguien me conocía"); LinkedIn portfolio 1 (R097). Job fairs 0; portals 0 (R142 "Mandar CV por portales, muy poco resultado"). (Source: respuestas.json)
- Hirers' side: R062 p13 on candidates "pedir a los que ya están trabajando que traigan a algún conocido. Eso último es lo único que funciona"; R107 p13 "Lo que funciona es el boca a boca de mis antiguos compañeros"; R198 p13 "Con candidatos lo que funciona es el teléfono y pedir referencias a los que ya he colocado". (Source: respuestas.json)
- P6 proxy: Antiguos compañeros is the most useful channel for 63 of 200 (45 of 112 seekers); Ferias y congresos 22 of 200. (Source: respuestas.json)

### Inferences
- An event product competes with referrals, the channel that works. The agent layer is most credible if it imitates a referral (someone vouches, both sides opted in) rather than a stand. [SPECULATION]

### Gaps
- 7 mentions is anecdotal; the kit cannot quantify channel shares.

## 6. A city/sector where both sides co-exist; candidate ids for a demo

### Takeaway
Only Madrid and Valencia have both talent hirers and matching seekers in the same field, and the numbers are demo-sized: about 6 hirers and 6 candidates in Madrid tech and sales, 1 hirer plus 2 TA managers and 4 candidates in Valencia health-data. Nothing in the kit fills a large event.

### Cited Findings
- City counts, seekers / talent hirers: Madrid 34/6; Valencia 11/4; Barcelona 14/2; Sevilla 11/1; Málaga 3/1; Murcia 2/1; A Coruña 1/1; Palma 0/1; Santa Cruz de Tenerife 0/1. City + area cells with both sides have at most 3 seekers and 3 hirers each. (Source: respuestas.json)
- Madrid demo set (current employer from historial_laboral.json, ties from relaciones.json):
  - Hirers: R022 CTO at Bransera (wants "backends senior que estén hartos de corporación"); R023 CTO at Tuldovia (ML in regulated settings); R151 headhunter of SaaS AEs; R170 headhunter of sales directors; R172 sales director (car salespeople); R198 recruiter for industrial pymes.
  - Candidates: R004 backend Java, Junior, Empleado/a y buscando cambio, p19 Sí; R005 backend Intermedio, buscando cambio, p19 No; R006 backend Intermedio at Palteris, buscando cambio, p19 Sí ("Pasar las entrevistas de las grandes"); R021 full stack, unemployed, first job, p19 Sí; R097 game programmer at Estudio Cadelo, p19 Sí; R153 AE, wants "un SaaS más tech", p19 No.
  - Pairs: R022 with R004 / R005 / R006 / R021; R151 with R153 (also in the prior note's pair list). Existing ties: R004-R022 and R021-R022 "Se conocieron en eventos", Débil, confianza No; R022-R153 same; R005-R151 Débil, Quizá; R021-R151 Media, Sí. Caveat: R022 asks for seniors; R004 and R021 are Junior, R005 and R006 Intermedio.
  (Sources: respuestas.json, historial_laboral.json, relaciones.json)
- Valencia demo set: hirer R075 (data science lead at Cellelia: "Bioinformáticos y data scientists de salud en Valencia (aunque no estén buscando)"); TA managers R156, R157. Candidates: R073 (unemployed, bioinformatics, p19 Sí: "40 candidaturas, 3 entrevistas, 0 ofertas"); R074 (principal clinical data scientist, wants to move to applied AI in trials in Valencia, p19 Sí); R010, R011 (data analysts at Nubeca, p19 No). Existing ties: R010-R075 Débil, Quizá; R074-R075 Débil, No; R073 has no tie to R075. (Sources: same)
- Other single matches across cities: R057 (Barcelona, hires MSLs, wants "gente joven buena que quiera entrar como MSL y no tenga a nadie que la recomiende") with clinicians wanting industry R051, R052 (Madrid), R054 (Valencia). (Source: respuestas.json)

### Inferences
- R075 with R073 is the cleanest story for a demo: a hirer who says good people are not looking, and an unemployed candidate in the same niche and city whose 40 applications yielded nothing, with no tie between them. [SPECULATION]
- For an MVP judged on "real use of the data", a pre-event matching run over Madrid + Valencia (hirers' p11/p17 vs seekers' p09/p11/rol_actual) is feasible; claiming a full job fair is not. [SPECULATION]

### Gaps
- Matches are my reading of free text, not an algorithm; seniority fit is loose.
- The kit has no attendance data for any specific event.

## 7. Evidence about secrecy/discretion in job search

### Takeaway
Discretion is a real but small need: 10 of 200 genuine confidential job searchers, all mid/senior, 7 of them employed-and-looking. It is relevant to a sealed-mediator design but cannot be the main market by itself.

### Cited Findings
- Re-check: regex for discre / sin que se entere / que no se entere / lo ven mis jefes / si se sabe que across all P-fields returns 11 ids: R031 R045 R052 R057 R071 R083 R112 R129 R139 R145 R155. R045 is business succession, not job search; the other 10 equal the prior note's verified list (8 employer-secrecy + 2 civil servants with conflict of interest). (Sources: respuestas.json, [datos_kit_y_entrevistas.md](../Búsqueda%20de%20empleo%20discreta/datos_kit_y_entrevistas.md))
- Quotes: R031 p12 "No puedo ir diciendo por ahí que busco cambio porque mi despacho se entera en dos días, Madrid es muy pequeño para esto."; R112 p12 "No puedo poner lo de abierto a trabajar porque lo ven mis jefes."; R129 p12 "no puedes preguntar abiertamente sin que le llegue a tu jefe." (Source: respuestas.json)
- Hirer-side secrecy: R075 p17 "poder invitarles a algo sin que parezca que les quiero robar"; R151 p17 "sin que parezca que voy de caza". (Source: respuestas.json)
- Prior note, not re-verified: 6 of the 10 would pay themselves; only 2 of 10 reach an insider at a target company within 2 hops in the kit network. (Source: datos_kit_y_entrevistas.md)

### Inferences
- A physical fair is the worst place for these 10 ("si mueves ficha se entera todo el mundo", R139). Double opt-in with sealed goals is the mechanism that would let them attend; without it, they stay away. [SPECULATION]
- The two-sided version (passive candidate wants to be found quietly; hirer wants to approach without "poaching") is the stronger pitch than secrecy alone. [SPECULATION]

### Gaps
- 10 cases in simulated data; no external validation of prevalence.
