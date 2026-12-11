# Confidential job search in small sectors: evidence from the hackathon kit + simulated interviews

Scope: the "Reinventing Networking in the AI Era" kit (200 simulated respondents built from real anonymized Spanish trajectories). Everything below is a hypothesis to test with real people, not validation. Counts come from `python3 -I` runs over the JSON files; interview sections are role-play and are labelled SIMULATED.

Sources used throughout (relative to this file):
- [respuestas.json](../../kit_hackathon_networking/json/respuestas.json) (survey rows, 200)
- [historial_laboral.json](../../kit_hackathon_networking/json/historial_laboral.json) (788 job stages)
- [empresas.json](../../kit_hackathon_networking/json/empresas.json) (655 companies)
- [relaciones.json](../../kit_hackathon_networking/json/relaciones.json) (415 edges, treated as bidirectional)
- [LEEME.md](../../kit_hackathon_networking/LEEME.md) and [prompt_entrevista.txt](../../kit_hackathon_networking/prompt_entrevista.txt)

Summary table

| Question | Headline answer |
|---|---|
| Genuine discretion cases | 10 of 200 (8 "my employer must not find out" + 2 civil servants with conflict of interest). 1 borderline (R029). The 34-id keyword list had 20 false positives; a fresh sweep of the other 166 found 0 new cases. |
| Who they are | 5 Senior + 5 Mánager, 7 women, 7 "Empleado/a y buscando cambio", 5 in large companies, 3 in public sector. Spread over 7 areas and 7 cities: not one sector. |
| Willingness to pay | 6 of 10 would pay themselves (4 at 10-30 €/mes, 1 at >30) vs 75 of 190 for everyone else. 2 of 10 say No, 2 only if the company pays. |
| How small is their world | Inside the 200, 1 to 7 others share their area + city; 0 to 2 also share seniority. 5 of 10 are the only person with their exact sector label in the dataset. |
| Network path to targets | 21 distinct target companies; only 4 have any respondent currently inside. Only 2 of 10 seekers reach a current insider in 2 hops or less (R139 1-hop, R031 2-hop), both over weak, no-trust edges. |
| Leak risk | 3 of 10 have a current colleague among direct contacts (R112's only strong tie is a current colleague). For the other 7 the dataset cannot tell. |
| Supply | 32 of 200 hiring (20 now, 12 in 6 months), 109 of 200 offer "Presentar a gente de mi red", 8 recruiters (all hiring now). Few supply people sit at the seekers' targets. |
| Simulated interviews (R129, R031, R139, R071) | Concept (b) double-blind intro wins in 3 of 4; (a) meter is seen as a nice-to-have that fails for unique profiles; (c) paid insider call only lands with the lawyer. Key objections: the intermediary is the leak, the targets are often the current employer's clients, and civil servants need a conflict-of-interest filter, not anonymity. |

## 1. How many respondents have a genuine discretion problem, and who are they?

### Takeaway
After reading every open answer of the 34 flagged ids, 10 of 200 have a genuine confidential-search problem (8 whose employer must not find out, 2 public servants blocked by conflict of interest), plus 1 borderline. The problem cuts across sectors: what they share is a small local niche plus mid/senior seniority, not an industry.

### Cited Findings
Verification criteria: the person wants to explore a move AND says explicitly that the employer, their sector or counterparties must not find out (or that they cannot ask openly). "Sin que parezca que pido trabajo" (framing/shame) was not counted.

Verified, employer-secrecy (8):
- R031, abogado senior associate, Madrid, gran despacho. p12: "La discreción. No puedo ir diciendo por ahí que busco cambio porque mi despacho se entera en dos días, Madrid es muy pequeño para esto." p09: "Tengo muchos contactos de trabajo pero me cuesta usarlos para algo personal, no quiero que el cliente piense que me voy." p17: "Algo confidencial, que me conecte con personas que ya han hecho el cambio sin que mi nombre circule. Pagaría por eso." p20b: "Para buscar trabajo con discreción no voy a meter mis datos en una herramienta de esas." (Source: [respuestas.json](../../kit_hackathon_networking/json/respuestas.json))
- R052, anestesióloga, Madrid, hospital público. p17: "Algo discreto, que no se entere todo el hospital, donde pueda hablar con gente que ya ha hecho el cambio." (Source: respuestas.json)
- R057, medical manager oncología, Barcelona, farmacéutica grande, restructuring rumours. p17: "Para mí: saber con discreción qué empresas se están moviendo sin tener que ir preguntando." (Source: respuestas.json)
- R083, responsable de comunicación interna, Madrid, constructora grande. p02: "estoy mirando fuera con discreción." p08: "como busco con discreción, no puedo decir abiertamente que me quiero mover." p17: "Que me ayudara a buscar sin que se enterara mi empresa: ver qué puestos se mueven y quién de mi red conoce a alguien dentro." (Source: respuestas.json)
- R112, diseñador senior moda infantil, A Coruña, gran grupo de moda. p12: "Hay una especie de pacto de silencio: si se sabe que estás buscando fuera, malo. No puedo poner lo de abierto a trabajar porque lo ven mis jefes." p25: "La discreción. Si alguien de otra marca quiere hablar sin compromiso, contesto; si huele a que se va a enterar alguien de aquí, no." (Source: respuestas.json)
- R129, ingeniera de proyectos fotovoltaicos, Zaragoza, pyme. p09: "Cambiar de empresa sin que se entere la mía, en Zaragoza en renovables nos conocemos todos." p12: "Que todo es tan pequeño que no puedes preguntar abiertamente sin que le llegue a tu jefe." p17: "Que me dejara buscar contactos con discreción, sin que mi empresa lo vea, y me presentara a alguien de dentro de las empresas que me interesan." p25: "Que sea discreto. Si me escribe alguien que trabaja con mi jefe, me lo pienso mucho antes de contestar." (Source: respuestas.json)
- R139, responsable de calidad en operador aéreo, Sevilla, pyme. p12: "Que en Sevilla el sector es tan pequeño que si mueves ficha se entera todo el mundo." p17: "Que me pusiera en contacto con gente de dentro de las empresas que me interesan de forma discreta, y que se pudiera hacer en 15 minutos online." (Source: respuestas.json)
- R155, responsable de growth digital en aseguradora, Barcelona. p12: "no puedo decir abiertamente que busco porque en mi empresa me conocen todos." p13: "Publicar en LinkedIn me da reparo por lo mismo, por si lo ve mi jefa." p17: "abrirme la puerta sin que se entere medio sector." (Source: respuestas.json)

Verified, conflict-of-interest variant (2):
- R071, jefa de sección técnica, organismo de aguas, Valladolid, funcionaria. p12: "El conflicto de intereses: trabajo con empresas que licitan con nosotros y no puedo ir pidiendo trabajo a quien depende de mis informes." p17: "Que me conectara con gente del privado de mi sector que NO tenga relación con mi organismo, para evitar líos. Y con discreción." p25: "Ante todo, que no tenga nada que ver con el organismo." (Source: respuestas.json)
- R145, ingeniera naval inspectora de buques, Cádiz, funcionaria. p12: "como funcionaria la gente del sector privado me ve como «la que inspecciona» y se pone a la defensiva." p17: "Algo discreto para hablar con gente del sector privado sin que haya conflicto de intereses, tipo mentorías cruzadas." p25: "me lo miro con lupa por lo del conflicto de intereses." (Source: respuestas.json)

Borderline (not counted): R029, abogada regulatorio, Madrid, Big Four. Wants to go in-house "sin que parezca que huyo del despacho" (p09): reputational, no explicit secrecy. Kept as a comparison because she shares targets with R129. (Source: respuestas.json)

Adjacent, confidential but not a job search (not counted): R023 CTO wants "un círculo pequeño ... con confidencialidad de verdad"; R045 succession of her asesoría "de forma discreta"; R050 looking for a business partner ("No es algo que puedas preguntar en voz alta en el colegio"). Outside the 34 list, R040 (director financiero) wants "Un grupo de comparación anónimo". (Source: respuestas.json)

False positives in the 34-id list (20): R008, R017, R026, R038, R056, R062, R075, R076, R086, R101, R110, R127, R135, R140, R151, R152, R165, R179, R187, R196. Typical reasons: "sin que parezca que pido trabajo" (framing), shame about being unemployed (R196), or hiring/sales discretion (R075, R151). A regex sweep of the other 166 rows found two "small world" complaints without secrecy (R024 "el mundillo es pequeño"; R146 "el sector es tan pequeño") and no new genuine case. (Source: respuestas.json)

Breakdown of the 10 verified (counts, no percentages):
- area: Industria y energía 3; Salud 2; Derecho y consultoría 1; Sector público y tercer sector 1; Cultura, medios y diseño 1; Retail y moda 1; Finanzas y seguros 1.
- ciudad: Madrid 3; Barcelona 2; Valladolid, A Coruña, Zaragoza, Sevilla, Cádiz 1 each.
- seniority: Senior 5; Mánager 5 (no Junior, Intermedio, Director/a or C-level).
- tipo_empresa: Gran empresa (250+) 5; Sector público 3; Pyme (50-250) 2.
- p01: Empleado/a y buscando cambio 7; Funcionario/a 2; Empleado/a por cuenta ajena 1 (R057).
- genero: Mujer 7, Hombre 3. edad_rango: 35-44 5; 45-54 4; 55+ 1.
- p19 (accept interview): Sí 4 (R031, R071, R129, R139); No 6. R029 (borderline) also Sí.
- p20 uses AI: No 5; probado alguna vez 2; de vez en cuando 2; casi siempre 1.
(Source: respuestas.json)

Prevalence signals: all 10 verified mention discretion in p17; across the 200, only 13 do (the 10 plus R023, R040, R045). "Discreción" appears in p25 (what makes you answer) in 3 of 200 rows, all three verified (R031, R112, R129). (Source: respuestas.json)

### Inferences
- The problem is real but niche in this sample: 10 of 200, about the size of the recruiter population (8). A product that only serves this need would target a narrow segment; it is better framed as a mode inside a broader "talk to an insider before applying" product. [SPECULATION]
- The defining variable is local market size and seniority, not sector. 7 of 10 are outside Madrid/Barcelona or in a niche where "nos conocemos todos".
- Public servants are a distinct sub-segment: their risk is not their boss but counterparties (bidders, inspected companies). They need a conflict filter, not just anonymity.

### Gaps
- The sample is simulated; the 10-of-200 prevalence cannot be generalised to real Spanish workers.
- Classification is manual judgment by one reader; R029 and R057 could reasonably be moved in or out.

## 2. What do they want a tool to do (p17), willingness to pay (p18), goals (p10), targets (p26)?

### Takeaway
They want two things in this order: see who in their network has a door into specific target companies, and get introduced without their name circulating. They pay more than the rest of the sample, but 4 of 10 would not pay out of pocket, and 6 of 10 targets are companies where nobody in the dataset currently works.

### Cited Findings
- p17 themes among the 10: "presentarme a alguien de dentro de las empresas que me interesan" or equivalent (R129, R139, R083, R155, R112 "conecte con gente de otras marcas para hablar antes de mandar un CV"); "gente que ya ha hecho el cambio" (R031, R052); market intelligence "qué empresas se están moviendo" (R057, R083); conflict-free contacts (R071, R145). R139 adds a format constraint: "15 minutos online". (Source: respuestas.json)
- p18, verified 10: Sí 10-30 €/mes 4 (R052, R083, R112, R129); Sí >30 €/mes 1 (R031); Sí hasta 10 €/mes 1 (R071); Solo si lo paga mi empresa 2 (R057, R155); No 2 (R139, R145). Self-pay: 6 of 10. (Source: respuestas.json)
- p18, other 190: No 98; hasta 10 € 39; 10-30 € 31; solo si paga la empresa 17; >30 € 5. Self-pay: 75 of 190. Among the 62 others who are "Empleado/a y buscando cambio": self-pay 25 of 62 (16 at ≤10 €, 9 at 10-30 €, 0 at >30 €). (Source: respuestas.json)
- Note the contradiction "solo si lo paga mi empresa" for a tool meant to hide the search from that company (R057, R155). (Source: respuestas.json)
- p10, verified 10: Cambiar de trabajo 8; Preparar entrevistas con alguien de dentro 5; Encontrar mentor/a 3; Cambiar de sector 3; Ganar visibilidad 2; Aprender de gente de mi sector 2; Contratar talento 1 (R057). In the whole 200, "Preparar entrevistas con alguien de dentro" is chosen by 41 of 200. (Source: respuestas.json)
- p26 targets (22 mentions, 21 distinct companies; Solenta E023 is shared by R129 and R145; R029 names the same two as R129):
  - R031: Palteris E060 (fintech de inversión), Quolbudia E546 (servicer de carteras)
  - R052: Farmavía E019, Rersalia E557 (dispositivos médicos), Grupo Sanare E021 (hospitales privados)
  - R057: Plulcora E561 (biotech americana), Biolinde E020
  - R071: Trazalia Ingeniería E031 (consultora de ingeniería e infraestructuras), Celgena Consultores E410
  - R083: Talvora E047 (consultora de selección y headhunting), Dalsivia E471 (concesionarios)
  - R112: Crorgosol E605 (moda sostenible, Portugal), Tiendas Flolmaro E319, which is his own first employer (dependiente 2008-2011)
  - R129: Enercia E022 (gran eléctrica), Solenta E023 (renovables)
  - R139: Aerovant E026 (fabricante aeroespacial), Fafona E380, where she was a becaria in 2012-2013
  - R145: Astimar E028 (astillero), Solenta E023
  - R155: Pagaro E006, Rutalia E007, Durfulo E175
  (Sources: respuestas.json, [empresas.json](../../kit_hackathon_networking/json/empresas.json), [historial_laboral.json](../../kit_hackathon_networking/json/historial_laboral.json))
- Only 4 of the 21 targets have a respondent currently inside: E060 (R006), E019 (R056), E031 (R148), E026 (R138, R140). (Source: historial_laboral.json, actual = Sí)

### Inferences
- Willingness to pay is concentrated at 10-30 €/mes; only 1 of 10 goes above 30 € (the lawyer). That fits a subscription or per-intro price in that band, not a premium executive-search price. [SPECULATION]
- Two seekers name companies they already worked at (R112, R139): part of the "insider" demand can be served by their own alumni network, which a tool can surface from work history.

### Gaps
- p18 asks about "una herramienta así" for each person's own p17, so the price is not tied to a specific discretion feature.

## 3. Identifiability: how small is each person's world?

### Takeaway
Even inside a 200-person sample, most verified seekers share area + city with only 1 to 3 people and are unique once seniority or the exact sector is added. In real life the denominator is bigger, but the pattern (unique by sector + city + seniority) is exactly what makes "anonymous" profiles fragile.

### Cited Findings
Counts are "other respondents" (excluding the person), from respuestas.json; shared-employer counts from historial_laboral.json.

| id | area + city | + same seniority | exact sector label + city | anyone currently at same employer | ever at same employer | share any past employer |
|---|---|---|---|---|---|---|
| R031 Madrid, Derecho | 6 | 2 (R028, R029) | 2 (R029, R030) | 0 | 0 | 0 |
| R052 Madrid, Salud | 5 | 2 (R051, R066) | 2 (R051, R053) | 1 (R053) | 2 (R051, R053) | 2 |
| R057 Barcelona, Salud | 3 | 0 | 1 (R056) | 0 | 0 | 2 (R056 ex-Farmavía, R058 ex-farmacia) |
| R071 Valladolid, Sector público | 2 | 0 | 2 | 0 | 0 | 2 (ex-Grupo Nutralia) |
| R083 Madrid, Cultura/medios | 7 | 0 | 0 | 1 (R132) | 5 (R040, R063, R132, R133, R198) | 5 |
| R112 A Coruña, Retail y moda | 2 | 1 (R113) | 2 (R111, R113) | 1 (R111) | 6 (R089, R111, R115, R143, R188, R196) | 6 |
| R129 Zaragoza, Industria y energía | 1 (R130) | 1 (R130) | 0 | 0 | 0 | 0 |
| R139 Sevilla, Industria y energía | 2 (R138, R140) | 0 | 0 | 0 | 0 | 5 (all ex-Logiva) |
| R145 Cádiz, Industria y energía | 2 (R146, R147) | 1 (R147) | 0 | 0 | 0 | 0 |
| R155 Barcelona, Finanzas | 3 | 1 (R033) | 0 | 0 | 3 (R054, R170, R193 ex-Amparia) | 3 |
| R029 (borderline) Madrid, Derecho | 6 | 2 | 2 | 0 | 1 (R015) | 3 |

- R129's only area + city peer (R130, ingeniero de instalaciones eléctricas, Zaragoza) is already in her network (met at "Industria y energía en Zaragoza" events, cercanía Media, confianza Quizá). (Source: [relaciones.json](../../kit_hackathon_networking/json/relaciones.json))
- R139's two area + city peers (R138, R140) both work at Aerovant, one of her two targets. (Sources: respuestas.json, historial_laboral.json)
- Network degree: median 3, mean 4.15 across the 200. Verified: R071 1, R145 1, R112 2, R139 2, R057 4, R129 4, R031 6, R052 7, R155 7, R083 10. (Source: relaciones.json)

### Inferences
- An "anonymous" profile that shows sector + city + seniority would re-identify most of these people to anyone in their niche. A credible "how identifiable am I" meter has to coarsen at least one of those three dimensions, and the seeker's own words (accent, origin, niche speciality) leak too. [SPECULATION]
- Large-employer seekers (R083, R112) have many ex-colleagues of their current employer in the dataset: that is both a source of insiders and the main leak channel.

### Gaps
- The 200 are a sample, not the population: real-world anonymity sets are larger. The meter would need external labour-market counts (e.g. INE/EPA or LinkedIn-scale data) which are not in the kit.
- The exact `sector` label is very granular (often unique), so "0 others" partly reflects labelling, not true uniqueness.

## 4. Network paths to target companies, edge strength and leak risk

### Takeaway
The dataset network almost never connects a discreet seeker to their target: 2 of 10 reach a current insider within 2 hops, both over weak, no-trust edges, and the insiders reached are not in the relevant function. Where leak risk is measurable, it is concrete: 3 of 10 have a current colleague among direct contacts, and for R112 that colleague is his only strong tie.

### Cited Findings
Paths computed on relaciones.json (bidirectional) with current employment from historial_laboral.json (actual = Sí).
- R139 1-hop to R138 (ingeniero aeronáutico at Aerovant E026): "Compañeros/as de estudios", cercanía Débil, confianza No, último contacto hace 1-3 años. R138 offers "Presentar a gente de mi red" and mentoring "Entrar en ingeniería del gran fabricante viniendo de consultora". R138 does not work and has not worked at R139's employer (Flalmidia E381). Second insider R140 (also Aerovant) is 3 hops away (R139-R138-R156-R140). (Sources: relaciones.json, historial_laboral.json, respuestas.json)
- R031 2-hop to R006 (desarrollador backend at Palteris E060) via R037 (asociada de private equity at Parferel E137). Edge R031-R037: "Amigos/as o conocidos/as de la ciudad", Débil, confianza No, hace 1-3 años. Edge R037-R006: met at "Finanzas y seguros en Madrid" events, Débil, Quizá. R037 has no tie to Lexum (R031's employer); no respondent other than R031 works at Lexum. R006 is a backend developer, not a legal insider. (Sources: same)
- All others: no current insider within 2 hops. R052 reaches R056 (MSL at Farmavía) at 4 hops; R071 reaches R148 (Trazalia) at 4 hops via R037-R006-R156; R057, R083, R112, R129, R145, R155 have no respondent currently at any target. (Source: relaciones.json, historial_laboral.json)
- Ex-employees of targets as informants: R129 reaches R136 (ex-Solenta, operaria de producción) at 2 hops via recruiter R198, and R029 (ex-intern at Enercia's asesoría jurídica) at 3 hops via R198-R151. R083 reaches R157 (ex-Talvora, talent acquisition) at 3 hops. R145's only contact is a weak LinkedIn tie (R105, sumiller in Logroño, último contacto hace más de 3 años); the two ex-Astimar respondents are 6 hops away or unreachable. (Sources: same)
- Reach within 2 hops: R112 5 people, R139 3, R145 3, R071 12, versus 26 to 47 for the others. (Source: relaciones.json)
- Leak exposure among direct contacts (worked at the seeker's current employer, or knows someone currently there):
  - R112: R111 (patronista, Grupo Telar) is a current colleague: "Compañeros/as de trabajo ahora", cercanía Fuerte, confianza Sí, contacto este mes. His only other tie is a dormant LinkedIn contact.
  - R083: R132 (jefe de producción en obra, Cimenta Global) is a current colleague: Excompañeros/as edge, Media, Quizá.
  - R052: R053 is a current colleague at the same hospital (Débil, No); R051 is an ex-colleague there who also knows R053 (Media, Quizá); R067 also knows R053.
  - R031, R057, R071, R129, R139, R145, R155: no other respondent works at their current employer, so leak exposure cannot be measured in the dataset.
  (Sources: relaciones.json, historial_laboral.json)
- Recruiters as intermediaries: R198 (recruiter for pymes industriales) is R129's link to the ex-Solenta and ex-Enercia people, and R198 also worked at Cimenta Global, R083's current employer. (Sources: relaciones.json, historial_laboral.json)
- Two verified seekers know each other: R052 and R083 ("Amigos/as o conocidos/as de la ciudad", Media, confianza Sí). (Source: relaciones.json)
- Whole network: 291 of 415 edges are Débil, 123 Media, 1 Fuerte; confianza No 196, Quizá 155, Sí 64. (Source: relaciones.json)

### Inferences
- A path-finding product cannot rely on the seeker's existing graph for this segment: their trusted ties are either inside their employer (leak) or too few. The value is in reaching insiders through weak or brokered ties while controlling who learns what. [SPECULATION]
- Recruiters are natural brokers (R198 is the hub of R129's 2-3 hop paths) but can also be the leak (R198 knows R083's employer from the inside).
- The strongest "insider" signal in the data is shared past employment (R112, R139 targeting their own ex-employers), not current ties.

### Gaps
- The network only contains edges among the 200; real seekers' networks are much larger. "No path" here means "no path in the sample".
- We cannot see who the seekers' bosses are, so "knows the boss" is approximated as "works or worked at the same employer or knows someone who does".

## 5. Supply side: who could help, and what makes them answer?

### Takeaway
There is plenty of generic willingness to help (109 of 200 offer introductions, all 200 offer mentoring), but very little matched supply at the seekers' target companies. The supply people who do match answer messages that are concrete, short, from a shared context, and that do not look like a sales pitch.

### Cited Findings
- p23 across 200: No 130; No decido yo, pero influyo 38; Sí, ahora mismo 20; Sí, en los próximos 6 meses 12. p22 options: Mentoría 200; Presentar a gente de mi red 109; Revisar CV 60; Preparar entrevistas 53; Dar trabajo o encargos 35; Invertir 13. (Source: respuestas.json)
- Recruiters (rol_actual): R062, R151, R156, R157, R167, R170, R186, R198; all 8 answer p23 "Sí, ahora mismo". Three are direct contacts of verified seekers: R151 (headhunter de perfiles comerciales SaaS) with R031 (Media, confianza Sí); R170 (headhunter de directores comerciales, 55+) with R052 (Débil, Quizá); R198 with R129 (Recruiter y candidato/a, Débil, Quizá). None specialises in the seekers' fields. (Sources: respuestas.json, relaciones.json)
- Best-matched helpers per seeker (curated from rol_actual, p22, p22_tema_mentoria, p23, current employer):
  - R031: R047, responsable de cumplimiento normativo, Madrid, offers introductions, mentoring "Pasar de abogada de despacho a compliance in-house cambiando de ciudad pasados los 45"; p25 "Que se hayan leído lo que escribo y me pregunten algo concreto." Not connected to R031.
  - R052: R056 (MSL currently at target Farmavía; mentoring "Entrar en la industria como MSL viniendo de biotecnología y no de medicina"; p25 "que pregunte algo concreto, tipo cómo es un día de MSL"); R057 is hiring now ("Sí, ahora mismo") and is herself a discreet seeker. R052's hospital colleagues R051 and R053 offer introductions but are the leak channel.
  - R057: no respondent at her targets; R056 is an ex-Farmavía junior MSL in Barcelona.
  - R071: R148, ingeniera eléctrica senior currently at target Trazalia, p19 Sí, mentoring "hacerte oír siendo la única ingeniera en una obra o en una reunión de proyecto" (R071 asked for "Mujeres ingenieras que hayan pasado de lo público a lo privado"); p25 "Una ingeniera joven pidiendo consejo tiene respuesta segura". Caveat: R133 (consultora de asistencia técnica a la Administración) has p25 "Que no huela a licitación", the kind of counterpart R071 wants to avoid.
  - R083: direct contacts R082 (consultora de comunicación, confianza Sí) and R081 (comunicación en fundación, confianza No), both offer introductions.
  - R112: R113 (diseñadora con marca propia, A Coruña, hiring in 6 months, offers introductions); R114 (store manager moda premium, Madrid, hiring now).
  - R129: R130 (direct, Zaragoza, mentoring "Reciclarse a renovables pasados los 45", p25 "A todo el mundo le respondo algo"); R029 (ex-Enercia, offers introductions, 3 hops).
  - R139: R138 and R140 (both at target Aerovant, both offer "Presentar a gente de mi red").
  - R145: R146 (desarrollo de negocio offshore, Cádiz, ex-Astimar, offers introductions and "Dar trabajo o encargos"; p25 "me obligo a responder, aunque sea un «ahora no»"). Not connected.
  - R155: R017 (CEO startup de marketing, Barcelona, hiring now, offers introductions; p25 "Que venga de otro fundador o de alguien del ecosistema que conozco").
  (Sources: respuestas.json, historial_laboral.json, relaciones.json)
- p25 across 200 (regex themes, overlapping): concrete/short/"al grano" 45 of 200; introduced/recommended/shared context 29 of 200; no sales 22 of 200; personalised/"se lo ha currado" 14 of 200; discretion 3 of 200. Among the 10 verified: introduced/recommended 4, discretion 3. (Source: respuestas.json)

### Inferences
- The scarce resource is not willingness to help but matched insiders at specific companies. The kit suggests a "reverse" supply hook: ex-employees of target companies and people who themselves made the same move (R047 for R031, R148 for R071) are as valuable as current insiders.
- Seekers who want discretion also refuse to answer people tied to their boss (R129, R112): the same filter must apply on the supply side, or insiders will not trust the requests either.

### Gaps
- Topic matching was done with keyword patterns plus manual reading; a few matches (e.g. R081 for R129) are loose.

## 6. Simulated interviews (SIMULATED HYPOTHESES, not evidence)

### Takeaway
Four role-played interviews (R129, R031, R139, R071, the only 4 verified seekers with p19 = Sí) favour concept (b), double-blind intro via a trusted path, with a veto over the intermediary. Concept (a), the identifiability meter, is liked as reassurance but judged useless for unique profiles. Concept (c), paid insider calls, only convinced the lawyer. No healthcare seeker was eligible (R052, R057 have p19 = No), so R139 (aviation, industry) and R071 (public sector to engineering consultancy, Mánager) cover industry and seniority.

### Cited Findings
Method: prompt from [prompt_entrevista.txt](../../kit_hackathon_networking/prompt_entrevista.txt), playing each person strictly from their row in respuestas.json. Anything not in the row is marked [imagined]. Questions: last attempt, what happened, exact fear, who they would trust, anonymous intro, what would make them pay, then concepts (a) anonymous profile + "how identifiable am I" meter, (b) double-blind intro to an insider via a trusted path, (c) confidential "insider call" marketplace paid by the seeker.

#### R129 Marcela A., ingeniera FV, Zaragoza (SIMULATED)
- Last attempt: "Activé lo de open to work solo para recruiters y me escribieron tres consultoras de selección con ofertas de lo mismo que ya hago." (row p13). The jornadas worked somewhat; she met "una responsable de una promotora" at a battery-storage day (row p04).
- Exact fear: "que le llegue a tu jefe" (row p12). [imagined] "El problema no es LinkedIn, es que en Zaragoza en renovables la gente de las promotoras habla con mi jefe todas las semanas. Si pregunto en una, llega."
- Trust: people from her master and the women-in-energy LinkedIn group (row p04, p07). [imagined] "Alguien que no trabaje con mi empresa. Eso lo primero."
- Anonymous intro: yes, conditionally. Row p25: "Si me escribe alguien que trabaja con mi jefe, me lo pienso mucho antes de contestar."
- (a) Meter: [imagined] "Me haría gracia verlo, pero ya te digo yo el resultado: ingeniera fotovoltaica centroamericana en Zaragoza, somos una. En cuanto hable por teléfono con acento se acabó el anonimato." Objection: the meter cannot fix uniqueness.
- (b) Double-blind: preferred. [imagined] "Si me dices que hay alguien de desarrollo en Enercia que acepta hablar 20 minutos, y que el que nos conecta no tiene nada que ver con mi empresa, eso sí. Quiero poder vetar al intermediario." Objection: "¿Y quién me garantiza que la de Enercia no es cliente de mi ingeniería?" [imagined; whether Enercia or Solenta are her employer's clients is not in the data].
- (c) Paid insider call: [imagined] "Pagar 10-30 al mes, vale (row p18). Pagar a alguien por una llamada me parece raro, como comprar un favor; y si se sabe que pago, peor."
- What would make her pay: being introduced to someone inside her targets without her company seeing it (row p17).

#### R031 Thomas L., abogado litigación y arbitraje, Madrid (SIMULATED)
- Last attempt: "Hablé con dos headhunters del sector legal. Me dicen que mi perfil es bueno pero no me mandan nada concreto." (row p13)
- Exact fear: "mi despacho se entera en dos días" and "no quiero que el cliente piense que me voy" (row p12, p09). [imagined] "Mis contactos son mis clientes. Si un fondo piensa que me voy, deja de mandarme asuntos y eso sí se nota en el despacho."
- Trust: "Que venga de parte de alguien que conozco. Recomendado, siempre; y con discreción" (row p25).
- Anonymous intro: wants it, but row p20b: "Para buscar trabajo con discreción no voy a meter mis datos en una herramienta de esas." [imagined] "Si no meto mis datos, ¿cómo me encuentra a nadie? Esa es la contradicción que tenéis que resolver."
- (a) Meter: [imagined] "Abogado francés, más de 40, litigación de carteras para fondos, en Madrid. No necesito un medidor para saber que soy identificable." Rejects.
- (b) Double-blind: [imagined] "Interesante solo si el intermediario está obligado a la confidencialidad, como un abogado. Y si el que está al otro lado no es abogado interno de un cliente mío." Objection: in his niche the insiders at funds/servicers are his clients' counterparts.
- (c) Paid insider call: the only enthusiast. Row p17: "Pagaría por eso"; row p18: "Sí, más de 30 €/mes". [imagined] "Pagar por hora a un general counsel que ya dio el salto, con NDA, me parece lo normal. Prefiero pagar que deber un favor."
- Data reality check: his targets are Palteris (only insider in the dataset is a backend developer, 2 weak hops away) and Quolbudia (no respondent). The best helper in the kit, R047 (compliance in-house, ex-despacho), is not in his network. (Sources: historial_laboral.json, relaciones.json, respuestas.json)

#### R139 Rocío B., responsable de calidad, operador aéreo, Sevilla (SIMULATED)
- Last attempt: "Mandé el CV a dos tier 1 por la web y nada. Ni respuesta." (row p13)
- Exact fear: "si mueves ficha se entera todo el mundo" (row p12). [imagined] "El sector en Sevilla es una familia: auditores, proveedores, todo el mundo coincide en la feria."
- Trust: "Mujeres en calidad o aeronavegabilidad en las empresas grandes de Sevilla" (row p11).
- Interviewer used the network data: a former engineering classmate (R138) works at Aerovant. [imagined] "¿El de la carrera? Hace años que no hablo con él, no le escribiría para esto, me daría apuro y no sé con quién habla." (Edge: Débil, confianza No, hace 1-3 años, relaciones.json)
- (a) Meter: [imagined] "No tengo tiempo de jugar con perfiles. Con una niña de un año lo que necesito es que funcione en 15 minutos." Indifferent.
- (b) Double-blind: preferred, matching row p17 ("de forma discreta, y que se pudiera hacer en 15 minutos online"). [imagined] "Que la otra persona no sepa mi nombre hasta que las dos digamos que sí. Y online, al mediodía."
- (c) Paid call: rejects. Row p18: "No". [imagined] "No voy a pagar por algo que debería ser un café entre compañeras. Y mi empresa no me lo va a pagar para irme."
- What would make her pay: nothing stated; row p18 = No. Value for her is time, not money.

#### R071 Yolanda S., jefa de sección técnica, organismo de aguas, Valladolid (SIMULATED)
- Last attempt: "Reactivé LinkedIn y he contactado con 3 o 4 antiguos compañeros. Amables, pero nadie sabía de nada concreto." (row p13)
- Exact fear: not her boss but the conflict of interest: "trabajo con empresas que licitan con nosotros y no puedo ir pidiendo trabajo a quien depende de mis informes" (row p12). Row p21b: "Con el tema de las licitaciones, cualquier mensaje demasiado amable me pone en guardia."
- Trust: "gente del privado de mi sector que NO tenga relación con mi organismo" (row p17); "Mujeres ingenieras que hayan pasado de lo público a lo privado" (row p11).
- (a) Meter: [imagined] "Que me identifiquen me preocupa menos que quién me identifica. El medidor que necesito es de conflicto: ¿esta persona licita con nosotros?" Reframes the concept.
- (b) Double-blind: preferred with a hard filter. [imagined] "Si la herramienta excluye a cualquiera de una empresa que nos licita, la uso. Si no, no puedo." Self-contradiction worth noting: her own target Trazalia Ingeniería is a consultora de ingeniería e infraestructuras [imagined risk that it bids with her organismo; not in the data].
- (c) Paid call: [imagined] "Hasta 10 euros al mes, lo que puse (row p18). Pagar a una persona de una empresa del sector, aunque sea por una llamada, en mi puesto no lo veo nada claro." Objection: any payment flow with a potential bidder looks bad for a public employee. Validate with a human expert in public-sector incompatibilities before designing for this case.
- Data reality check: the kit has one insider at Trazalia, R148, a senior female engineer with p19 = Sí, but she is 4 hops away (via a weak LinkedIn tie to R037). (Sources: historial_laboral.json, relaciones.json)

Cross-interview objection log (SIMULATED):
| Objection | Who raised it | Concept hit |
|---|---|---|
| "I am unique; anonymity dies at the first call" | R129, R031 | (a) |
| "The intermediary is the leak; I need a veto over who brokers" | R129, R031, R139 | (b) |
| "The insider at my target may be my employer's client / my client" | R129, R031 | (b), (c) |
| "I will not put my data in a tool to search discreetly" | R031 (row p20b) | all |
| "Paying an individual feels like buying a favour / is a compliance risk" | R129, R071 | (c) |
| "No money, but time: 15 minutes online" | R139 | (c) |
| "Filter by conflict of interest, not by anonymity" | R071 (row p17) | (a), (b) |

### Inferences
- The killer feature implied by both data and interviews is a "who must NOT know" filter (current employer, its clients, bidders/inspected companies) applied to intermediaries and insiders, with mutual opt-in before names are revealed. [SPECULATION]
- The seeker-paid marketplace (c) fits high-income professionals used to billable advice (the lawyer) but not the median verified seeker; a subscription in the 10-30 €/mes band or employer-neutral pricing seems closer to stated p18. [SPECULATION]
- Trust in the tool itself is a precondition: R031's refusal to enter data means the product must show what it stores and who sees it before onboarding. [SPECULATION]

### Gaps
- Role-play by the same analyst who ran the counts risks confirmation bias; the [imagined] lines are hypotheses to test with real people in these niches (lawyers in Madrid, renewables engineers in Zaragoza, aerospace quality in Sevilla, civil servants).
- No healthcare seeker could be interviewed (R052 and R057 declined, p19 = No).
- Whether target companies are clients or bidders of the seekers' employers is not in the dataset; it was raised only as an imagined objection.
