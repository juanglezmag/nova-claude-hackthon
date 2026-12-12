# Who pays us and why: economics of job fairs and hiring events (Spain first)

Research date: 2026-12-12. Several university PDFs (UC3M, UB, UFV) returned 403 to direct fetch and curl, so their figures come from search-engine extracts of those PDFs, not from reading the document; marked "(search extract)". Vendor figures are marked [VENDOR]. Inferences are marked [SPECULATION] or listed under Inferences. Context for the discreet-intro model (headhunter fees, LinkedIn Premium, Nova Recruiter) is in `../Búsqueda de empleo discreta/modelo_negocio.md` and is not repeated here.

Summary table (payers, best evidence found):

| Payer | What they pay today | Price evidence | Fit for our matching layer |
|---|---|---|---|
| Companies at university fairs | Stand + optional extras (catalogue ad, small-group meetings) | UC3M 2024: stand €2,950 + VAT, catalogue €500, "encuentros con empresas" €375; UB 2025: €550 / €700; Unizar 2025: €1,150-1,500 (search extracts) | Strongest: already pay per fair, and UC3M already sells meetings as a paid extra |
| University career services (organizer) | Platform for jobs/fairs | JobTeaser says it is "free to your institution" [VENDOR]; contracts exist but amounts not public | Weak payer: budget-constrained, used to free tools |
| Public employment services (organizer) | Outsourced fair organisation via tender | Comunidad de Madrid disability job fair: XV ed. (2024) awarded €295,000 ex VAT; X ed. (2017) €440,000; XVII ed. budget reported €412,746.02 ex VAT (search extract, unverified) | Real budgets but slow procurement; we would be a subcontractor of the winning organiser |
| Large private/trade-fair events (Talent Arena, IFEMA) | Sponsorship, stands, event platform | Talent Arena 2026: 25,000 visitors, free entry; no stand price found | Good showcase, opaque pricing |
| Event-platform buyers (any organiser) | Brella, Swapcard, Grip, b2match licences | Swapcard from ~$610/yr, volume-based [VENDOR, aggregator]; b2match €690/yr or from €1,500 (conflicting aggregators); Brella and Grip quote-only | Proves organisers pay for matchmaking; we compete or plug in |
| Companies per hire | Success fees | Headhunters 15-35%; Jack & Jill 10% of first-year base [VENDOR] | High value, long attribution cycle, hard to prove at a fair |
| Candidates | Premium subscriptions | LinkedIn Premium Career ~€20-30/month (see previous notes) | Weak for fair-goers (students, free entry everywhere) |
| Nova | Its own events + Recruiter credits | No public credit prices; "~80 events/quarter" unverified | Best first customer/distribution channel |

## 1. Who organises job fairs in Spain, and how big are they?

### Takeaway
Four organiser types: universities/business schools (most frequent, 100-160 companies at the big ones), regional public employment services (large tendered fairs with six-figure budgets), trade-fair operators/tech events (Talent Arena: 25,000 visitors), and municipal/local fairs (small, tens of thousands of euros). Entry is free for candidates almost everywhere; companies and public budgets fund the events.

### Cited Findings
- UC3M FOREMPLEO 2026 (31st edition): 158 companies and institutions, 6-7 October 2026, Leganés campus, free entry; sponsors Accenture, Airbus, BBVA, EY, Deloitte, KPMG, PwC, Santander, Seidor (no amounts); past editions "más de 14.000" in-person visits; digital tool limited to a QR CV generator — [UC3M press release](https://www.uc3m.es/ss/Satellite/UC3MInstitucional/es/Detalle/Comunicacion_C/1371486818782/1371215537949/FOREMPLEO_2026_abre_las_puertas_del_mercado_laboral:_158_empresas_conectan_en_la_UC3M_con_el_futur)
- Other university fairs with published company dossiers/tariffs: UB Fòrum d'Ocupació 2025, Universidad de Zaragoza ExpoTALENT 2025, UFV, UBU (XXIV Feria de Empleo 2026), UV, UPV, UCM (Foro Jurídico) — [UB tariffs](https://ub.edu/CarreresProfessionalsFEE/web/wp-content/uploads/2024/09/Tarifes-FO-2025-cat-esp.pdf); [Unizar dossier](https://universa.unizar.es/sites/universa/files/archivos/expoTALENT25/web%20empresas%202025/dossier%20ExpoTALENT25%202025.pdf); [UFV dossier](https://www.ufv.es/wp-content/uploads/2025/09/WEB_DOSSIER-FORO-DE-EMPLEO-UFV.pdf); [UBU 2026](https://www.ubu.es/sites/default/files/portal_page/files/informacion_entidades_participantes_XXIV_feria_de_empleo_ubu_2026.pdf); [UPV SIE](https://www.upv.es/entidades/sie/empresas-e-instituciones/)
- Talent Arena 2026 (Mobile World Capital, alongside MWC, Fira Montjuïc, 2-4 March 2026): 25,000 visitors (+25% vs 2025), 200+ speakers, 160+ activities; free registration; 2027 edition 1-3 March — [MWC press release](https://www.mwcbarcelona.com/articles/talent-arena-consolidates-its-position-as-europes-leading-digital-talent-meeting-point-with-25-000-visitors)
- Comunidad de Madrid regional job fair for people with disabilities: previous edition >100 companies, ~600 job offers, 9,143 visitors; next edition 27-28 Oct 2026 at La Nave de Madrid — [Comunidad de Madrid](https://www.comunidad.madrid/servicios/empleo/ferias-empleo)
- IFEMA lists a job-fair category but no 2026 Expoempleo was found; HR EXPO 2026 at IFEMA (18-19 Nov) targets HR buyers, not candidates — [IFEMA empleo](https://www.ifema.es/ferias/empleo); [Emprendedores](https://emprendedores.es/actualidad/hr-expo-2026-una-cita-imprescindible-para-hablar-del-futuro-del-trabajo-con-la-ia/)
- Extremadura EMPLEANDO 2026 (SEXPE): 1,500+ registered people, 78 offers, 567 CVs received — [Junta de Extremadura](https://www.juntaex.es/w/sexpe-2?inheritRedirect=true)

### Inferences
- The scale that matters for a pre-event matching layer is ~100-160 companies and several thousand candidates per fair (UC3M type). Big enough that candidates cannot visit everyone; small enough that an LLM pass over every candidate is cheap (see section 6).
- [SPECULATION] HR EXPO at IFEMA is a sales channel (where fair organisers and HR buyers meet), not a target event.

### Gaps
- No verified 2026 Expoempleo / Universia fair data; no figures for IE, ESADE, UAM, UPM, UPF foros this session.
- Number of job fairs per year in Spain: not found.

## 2. What companies pay at Spanish job fairs

### Takeaway
Stand prices range from ~€550 (UB) to ~€2,950 (UC3M) + VAT, with paid extras. UC3M already sells "encuentros con empresas" (small-group meetings with candidates) for €375 + VAT: there is a precedent for companies paying per curated contact on top of the stand.

### Cited Findings
- UC3M Forempleo 2024: stand reservation €2,950 + VAT, catalogue advertising €500 + VAT, "encuentros con empresas" €375 + VAT (search extract of application form) — [UC3M solicitud 2024](https://forempleo.uc3m.es/empresas2024/wp-content/uploads/sites/18/2024/04/Solicitud-participacion-F2024_completo.pdf)
- UB Fòrum d'Ocupació 2025: "colaborador" 1 m stand €550; "patrocinador" 2 m stand plus logo in communications €700; both + VAT (search extract) — [UB tariffs 2025](https://ub.edu/CarreresProfessionalsFEE/web/wp-content/uploads/2024/09/Tarifes-FO-2025-cat-esp.pdf)
- Universidad de Zaragoza ExpoTALENT 2025: €1,150 + VAT for 9 m² (4 meal vouchers) to €1,500 + VAT for 12 m² (search extract) — [Unizar dossier](https://universa.unizar.es/sites/universa/files/archivos/expoTALENT25/web%20empresas%202025/dossier%20ExpoTALENT25%202025.pdf)
- UPV: companies with a UPV chair (minimum €30,000 contribution) get 20% off the stand price (search extract) — [UPV SIE](https://www.upv.es/entidades/sie/?p=20517)
- Comparable EU reference: Aalto Talent Expo mini stand €990 + VAT — [Aalto](https://www.aalto.fi/en/talent-expo/stand-prices-and-fair-map-2026)

### Inferences
- [SPECULATION] Organiser revenue from stands at a UC3M-sized fair: 158 companies × €2,950 ≈ €466k gross if all paid list price (sponsors and discounts make the real figure lower). For a UB-sized fair, tens of thousands. This is the pot an add-on would be sold against.
- A €300-500 per company "pre-matched shortlist + brief" add-on sits at the same price point as UC3M's €375 meetings extra: easy to anchor.

### Gaps
- Sponsorship package prices (gold/silver) not found for any Spanish fair; UFV, UCM dossiers could not be read (403).
- No evidence of what share of companies buy extras.

## 3. Platforms organisers already pay for

### Takeaway
University career services mostly use JobTeaser (free for the institution, monetised on recruiters) or their own portals; event matchmaking platforms (Swapcard, Brella, Grip, b2match) are sold to organisers on annual or per-event licences scaled by attendee volume, with no public rate cards. None of the Spanish university fairs checked showed a matchmaking app; UC3M only offers a QR CV.

### Cited Findings
- JobTeaser: "is, and will remain, free to your institution and your talent" [VENDOR]; institution contract is a specific agreement; recruiter packs valid minimum one year — [JobTeaser help center](https://helpcenter.jobteaser.com/hc/en-gb/articles/24694078058140-JobTeaser-s-Premium-Offer-Evolving-to-meet-your-needs); [JobTeaser packs](https://jobteaser.com/en/corporate/our-packs); a Catalan public record shows a renewal of the JobTeaser contract (amount not seen) — [Gobierto](https://contratos.gobierto.es/contratos/7754173)
- Swapcard: annual subscriptions only, no per-event price, "Starting at $610 per year", final price depends on attendee volume; tiers mention 200 attendees/yr included and 10,000/yr limit; AI matchmaking included [VENDOR] — [Swapcard pricing](https://www.swapcard.com/pricing-plans). Unverified aggregator figure of €0.2-1.9 per attendee — [SourceForge](https://www.sourceforge.net/software/product/Swapcard)
- Brella: quote-based, tied to attendee count; Software Advice shows "Starting at $500/month" but also "pricing available upon request" (unverified) — [Software Advice](https://www.softwareadvice.com/virtual-event/brella-profile); [G2](https://www.g2.com/products/brella/pricing)
- Grip: negotiated per-event or annual contracts; its revenue calculator suggests organisers sell "price per meeting packages" to exhibitors; Grip claims meetings can raise event revenue up to 20% [VENDOR] — [Skift Meetings](https://meetings.skift.com/?p=75049); [Grip](https://www.grip.events/news/80-increase-in-demand-for-events-featuring-meetings-as-the-economic-downturn-forces-organizers-to-deliver-greater-roi)
- b2match: official page gives no prices; dedicated track for Enterprise Europe Network; aggregators conflict (Starter €690/yr per Software Advice; "from around €1,500" per Krowdbase); EEN partner organisers get "a significant discount" — [b2match pricing](https://b2match.com/pricing); [Software Advice](https://www.softwareadvice.com/virtual-event/b2match-profile/); [Krowdbase](https://www.krowdbase.com/software/b2match); [Ideal-ist guide](https://www.ideal-ist.eu/system/files/2026-04/HowTo_BrokerageEvents.pdf)

### Inferences
- The proven monetisation pattern in event matchmaking is B2B2B: organiser buys the platform, then resells meetings to exhibitors (Grip). For job fairs, "exhibitor" = hiring company. This is the cleanest "who pays us": the organiser (licence) and/or the company (per curated meeting), never the student.
- [SPECULATION] Spanish university fairs appear underserved by matchmaking tools (QR CV is the state of the art at the biggest one found), which is both opportunity and warning (low willingness or capacity to buy).

### Gaps
- No verified per-attendee or per-meeting list price for any of the four platforms.
- No evidence of Brella/Swapcard/Grip being used at a Spanish job fair specifically.
- Handshake and Graduateland pricing not researched (out of time budget).

## 4. Alternative payers

### Takeaway
Hiring companies are the strongest alternative payer (success fees of 10-35% are normal), but per-hire pricing is hard to attribute at a fair. Public funds pay for whole fairs through tenders (often co-financed by the European Social Fund). Candidates at fairs are students or the unemployed: weakest payer.

### Cited Findings
- Jack & Jill: 10% of first-year base salary, only on hire; full refund if the hire leaves within 3 months [VENDOR]; some 2026 reviews say US pricing moved to subscription ($199-249 per role/month), unconfirmed — [Jack & Jill pricing](https://web.jackandjill.ai/pricing); [Paraform review](https://www.paraform.com/insights/jack-and-jill-app-review) (competitor, not neutral)
- Headhunter 15-35%, LinkedIn Premium Career ~€20-30/month, Nova Recruiter usage credits: see `../Búsqueda de empleo discreta/modelo_negocio.md`, sections 1, 3 and 4.
- Public funding: Comunidad de Madrid's disability job fair XV (2024) awarded €295,000 ex VAT (€356,950 with VAT); X edition (2017) €440,000; XIII (2022) co-financed 50% by the European Social Fund 2014-2020 — [Comunidad de Madrid contracting portal (search extracts)](https://contratos-publicos.comunidad.madrid/contrato-publico/print/pdf/node/287072); [BOCM 2017](https://w3.bocm.es/boletin/CM_Orden_BOCM/2017/04/06/BOCM-20170406-23.PDF). XVII edition (2026): base budget €412,746.02 ex VAT, €499,422.68 with VAT, 6 months, bids until 27 Apr 2026 — search extract only, PDF unreadable — [contract 296264](https://contratos-publicos.comunidad.madrid/contrato-publico/print/pdf/node/296264); award in [TACP resolution 412/2026](https://www.comunidad.madrid/tacp/sites/default/files/resolucion_412-2026_expediente_382-2026.pdf)
- Municipal scale: Santa Úrsula 2025 fair planning/management lot ~€20,389 (budget) / €15,291.75 (likely award, unverified) — [Gobierto](https://contratos.gobierto.es/licitaciones/4689233); Cámara de Valencia tendered FP-PYME fairs 2026 — [Cámara Valencia pliego](https://www.camaravalencia.com/wp-content/uploads/2026/02/PLIEGO_CA_PARTICULARES_CONTRATACION_FERIAS_FP-PYME_2026-1.pdf)

### Inferences
- Payer ranking for the fair product [SPECULATION]: 1) hiring company per curated meeting/shortlist (fits Grip pattern and UC3M €375 precedent; fast feedback); 2) organiser licence per fair (university or private); 3) Nova, as its own events host and as a Recruiter credit sink ("unlock a matched intro" = credits); 4) public tenders via the winning organiser (big budgets, slow, needs inclusion/accessibility angle); 5) per-hire success fee (largest ticket, weakest attribution); 6) candidates (near zero).
- Public fairs for people with disabilities are a real budget line (~€300-500k each in Madrid) and pre-screening + brief reduces wasted trips for candidates with mobility constraints: a credible social-impact pitch. Validate with a human procurement expert before promising anything.

### Gaps
- Nova's credit prices and real event count (~80/quarter is a team note, unverified).
- No Spanish data on candidates paying for fair-related services.

## 5. Precedents of event-matchmaking monetisation

### Takeaway
Matchmaking platforms charge organisers by attendee volume (Swapcard, Brella, b2match) or enable organisers to sell meeting packages to exhibitors (Grip). Free EEN brokerage events run on b2match with organiser-paid licences, subsidised by EU network partner discounts.

### Cited Findings
- See section 3 citations (Swapcard, Brella, Grip, b2match).
- EEN brokerage events are free for participants and listed on the EEN site (e.g. GreenNet 2025) — [EEN](https://een.ec.europa.eu/events/greenet-brokerage-event-2025)

### Inferences
- Candidate-free, company-or-organiser-paid is the market norm; a model that charges candidates would contradict every precedent found.

### Gaps
- No public data on meetings booked per attendee or conversion of matchmaking meetings to deals/hires.

## 6. Unit economics sketch (single fair)

### Takeaway
At list prices supplied by the team, LLM cost for a UC3M-sized fair is in the hundreds of dollars, roughly 1% of what an add-on could earn. Cost is not the constraint; selling and attribution are.

### Cited Findings
- Model prices used (supplied by earlier team research, not re-verified here): Haiku 5.5 $0.10 / $0.50 per million input/output tokens; Sonnet 5.5 $2 / $10.
- Fair size anchor: 158 companies, "thousands" of candidates (UC3M 2026) — [UC3M](https://www.uc3m.es/ss/Satellite/UC3MInstitucional/es/Detalle/Comunicacion_C/1371486818782/1371215537949/FOREMPLEO_2026_abre_las_puertas_del_mercado_laboral:_158_empresas_conectan_en_la_UC3M_con_el_futur)
- Price anchors: UC3M stand €2,950, meetings extra €375 (section 2).

### Inferences
All [SPECULATION], assumptions stated:
- Assume 150 companies, 3,000 candidates. Cheap prefilter (embeddings/rules) reduces to top 10 companies per candidate, so 30,000 candidate-company pairs.
- Candidate profile parse with Haiku: 3k input + 0.5k output tokens ≈ $0.00055 each → ~$1.7 for 3,000.
- Sealed mediator per pair with Sonnet: 4k input + 1k output ≈ $0.018 per pair → ~$540 for 30,000 pairs.
- Company brief with Sonnet: 20k input + 3k output ≈ $0.07 each → ~$10 for 150.
- Total ≈ $550 per fair (≈ $0.18 per candidate). Prompt caching of the shared company context would lower it further.
- Revenue options per fair: €300/company add-on × 150 = €45,000; or organiser licence €3,000-10,000/fair; or €50 per accepted double-opt-in meeting × e.g. 2,000 meetings = €100,000. LLM cost stays ~0.5-1.5% of revenue in all three.
- Strongest option: company-paid per accepted meeting (double opt-in makes it a verifiable unit; matches Grip "meeting packages" and UC3M's €375 extra; cap on requests keeps quality). Tradeoff: needs enough adoption for both sides to opt in.
- Alternative: flat organiser licence per fair (simple to sell, predictable), weaker because university career services are used to free tools (JobTeaser).
- Weakest options: candidate-paid (free entry is universal, payers are students/unemployed) and per-hire success fee (hires happen weeks later, attribution disputes).

### Gaps
- Real token sizes depend on the prompts built in the hackathon; measure with the eval set.
- No data on how many companies at a fair would buy an add-on.
