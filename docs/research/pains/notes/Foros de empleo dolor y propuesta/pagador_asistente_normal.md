# Who pays for better meetings for the regular (non-premium) attendee of large events

Scope: Part A is web research (Spain/EU first, 2026-2027 editions). Part B is the Nova kit (200 simulated respondents; per LEEME "un punto de partida para descubrir problemas, no una validación"). Kit scripts: `python3 -I` b1.py to b9.py in `/private/tmp/claude-501/s/202865365645/scratchpad/loop5/` over [respuestas.json](../../kit_hackathon_networking/json/respuestas.json) and [relaciones.json](../../kit_hackathon_networking/json/relaciones.json).

Segments used in Part B:
- Regular = seniority Junior, Intermedio, Senior or Mánager, and P1 is not "Fundador/a o socio/a". That gives 180 of 200.
- Regular splits into jun_mid (Junior + Intermedio, 84) and sen_mgr (Senior + Mánager, 96).
- Exec/founder = C-level (10), Director/a (4) or founder at any level (6 more). That gives 20.

Summary table

| Question | Answer |
|---|---|
| Premise check | The kit's regular people do not ask for a better large-event experience. Asked what a tool should do (P17), 2 of 84 jun_mid and 0 of 96 sen_mgr mention guidance at an event; 105 of 180 want a direct introduction to a specific person, often "sin eventos". Only 2 of 200 name any large fair. Regular attendees of MWC/South Summit are not really in this dataset. |
| Price gap general vs premium | MWC27: Exhibition €890 vs Leaders Conference €2,177 (first tier with pre-qualified 1:1 meetings) vs VIP €5,499. DES 2026: Business €90 vs Premium VIP €400 (1 day) / €675 (3 days), which "permite desbloquear la plataforma de reuniones 1 to 1". South Summit 2027: Attendee €299 vs Investor €1,199. Web Summit 2027: General €950 vs VIP €1,950. Talent Arena: free. |
| Mid-tier networking upsell? | No standalone "networking pass" or "meetings add-on" found. Meetings are bundled into a higher pass (DES Premium VIP, MWC Leaders Conference). South Summit gives double-accept meeting scheduling to every pass in its app. |
| Sponsors / exhibitors | They already pay per lead licence: Smart City Expo (Fira Barcelona) €235-255 for 1 licence, €94-112 per extra. Matchmaking and lounge sponsorship at MWC/4YFN is quote-only. |
| Organiser economics [VENDOR] | Bizzabo: 83% of attendees say networking influences their decision to attend; 42% of organisers rate networking engagement low. Freeman: 51% say effective networking is reason enough to return. No NPS or repeat-rate figure tied to networking found. |
| Employers | Talent Arena is free for about 25,000 visitors, so employers and exhibitors carry the revenue. Their package prices are not public. |
| Kit: will regulars pay? | 68 of 180 would pay themselves (37 up to €10/month, 28 €10-30, 3 above €30), 16 only if their company pays, 96 No. jun_mid: 33 of 84 pay, almost all up to €10 (26). Exec/founders: 13 of 20 pay, 10 of them €10 or more. |
| Kit: two-sided within regulars? | Partly. jun_mid want people "one step ahead" (49 of 84), not executives (4 of 84). Those people are the sen_mgr. sen_mgr offer intros (63 of 96), interview prep (30) and CV review (30), but their own goals are a new job (40), clients (32) and learning (30); no one states a wish to help juniors. Demand is real; the senior side's motive is weak. |
| Verification of 41/71 | Not reproducible exactly: the earlier list was hand-coded and the ids were not saved. Regex proxies give 49 of 71 (loose: any event word in p08/p12/p13/p17; 23 of them self-pay, 5 hire) and 16 of 71 (strict: event word plus negative word in the same sentence; 9 self-pay, 2 hire). Same direction as 41/18/4: the 25-34 group feels the pain but rarely hires. |

Bottom line [SPECULATION]: the regular attendee is a user but a weak payer (€10/month at best, 96 of 180 say No, and free organiser apps exist). The payers are organisers and exhibitors or employers. Organisers already charge €310-1,287 more for meeting access (the gap from DES Business €90 to Premium VIP €400-675, and from MWC Exhibition €890 to Leaders Conference €2,177). They could sell an agent-curated meetings tier to regular attendees or bundle it to raise satisfaction. Exhibitors and employers already pay per badge scan, and a consented, pre-qualified meeting is worth more than a scan.

## A1. Ticket tiering at large events: price gap and networking upsells

### Takeaway
Premium tiers cost 2x to 7.5x the general pass. In every case where the benefits are itemised, the extra is meeting access: matchmaking, a 1:1 platform, lounges. No event sells meetings as a separate add-on. DES is the clearest case: its 1:1 meeting platform sits behind a mid-tier pass, not an executive one.

### Cited Findings
- MWC27 (1-4 Mar 2027), with VAT included / excluded:
  - Exhibition €890 / €809.
  - Leaders Conference €2,177 / €1,979.
  - VIP €5,499 / €4,999.

  Implied VAT is 10%, worth checking. [MWC VIP pass](https://www.mwcbarcelona.com/passes/vip); [MWC Leaders Conference](https://www.mwcbarcelona.com/passes/leaders-conference)
- MWC Leaders Conference lists "Personalised meeting recommendations: Receive pre-qualified one-to-one meetings with senior executives matched to your goals", plus Leaders Lounge, "MWC Meeting Hub access", "Enhanced profile visibility in the MWC App" and "Curated networking with speakers". I verified this on the page myself. The page says "Lock in this rate before prices rise", so these may be early rates. [MWC Leaders Conference](https://www.mwcbarcelona.com/passes/leaders-conference)
- 4YFN 2027 VIP Pass is €1,299 incl. VAT. It includes a VIP Lounge, meeting scheduling via the MWC App, 4YFN Night and Talent Arena access. The general 4YFN price was not found. [4YFN VIP](https://www.4yfn.com/passes/vip-pass)
- South Summit Madrid 2027 (2-4 Jun), pre-sale / regular price:
  - Attendee €165 / €299.
  - Startup €220 / €399.
  - Corporate €522 / €949.
  - Investor €660 / €1,199.

  The app lets all attendees schedule meetings with double acceptance. [South Summit ticketing](https://www.southsummit.io/e/madrid/en/content/ticketing)
- South Summit private gatherings are "Exclusive for VIP and INVESTOR Pass ticket holders". [South Summit social](https://www.southsummit.io/e/madrid/content/social-summit)
- Web Summit Lisbon 2027: General €950 (€1,595 also shown on the page), VIP €1,950, Chairperson €25,000. Per-tier networking benefits are not itemised. [Web Summit ticket guide](https://websummit.com/ticket-guide)
- DES 2026 (Málaga, 9-11 Jun), from a sponsored media-partner article (the official page returned 403):
  - Business Pass: "Su precio es de 90 euros durante los tres días." The price is garbled in the page source; read as 90.
  - Premium VIP: "permite desbloquear la plataforma de reuniones 1 to 1, la sala VIP Lounge y The Scale Up! World Summit", and "Su precio es de 400 euros (un día) o 675 euros (tres días)". The article pitches it as "Ideal si tu perfil es ejecutivo y persigues oportunidades de negocio y reuniones con inversores".
  - Honour Pass: €1,500.

  I verified all three on the page myself. [Xataka, DES 2026](https://www.xataka.com/xataka/des-2026-9-11-junio-os-esperamos-malaga-mayor-evento-b2b-dedicado-a-ia-a-tecnologia)
- Talent Arena 2026 (2-4 Mar, Fira Montjuïc) was free with registration (from a search snippet). [Barcelona Activa](https://www.barcelonactiva.cat/-/barcelona-hosts-talent-arena-2026-the-key-event-for-digital-talent/1.1)

### Inferences
- [SPECULATION] Organisers already price "better meetings" as a premium feature. The regular attendee pays for the crowd but not the tooling. The DES gap (€310 to €585) and the MWC Exhibition-to-Leaders gap (€1,287) are upper bounds for the value of meeting access, because those passes also include lounges and content.
- [SPECULATION] An agent-curated meetings tier fits as an organiser-sold mid-tier between general and VIP. A standalone attendee app does not fit as well.

### Gaps
- No South Summit VIP or Executive price.
- No 4YFN general price, and no DES 2027 prices.
- Web Summit tier benefits are not itemised.
- No public "networking pass" or "matchmaking add-on" price at any event checked.

## A2. Sponsors and exhibitors paying for attendee engagement

### Takeaway
Exhibitors pay per licence to capture leads, and Spanish prices are public. Networking-zone and matchmaking sponsorships exist at MWC and 4YFN, but prices are quote-only.

### Cited Findings
- Smart City Expo (Fira Barcelona) lead retrieval, early bird / regular (VAT not stated):
  - 1 licence €235 / €255.
  - 3 licences €468 / €510.
  - Extra licence €94 / €112.
  - Device rental €124 / €133.

  [Smart City Expo lead retrieval](https://www.smartcityexpo.com/lead-retrieval)
- TM Forum DTW lead retrieval: $320 per licence on your own phone, $190 per extra licence, $490 for a handheld. [TM Forum](https://dtwa.tmforum.org/exhibitor-manual/lead-retrieval/)
- Pretix charges organisers €25 per exhibitor that scans. [Pretix](https://pretix.eu/about/en/lead)
- 4YFN27 sponsorship offers "exclusive networking events and tailored activations" with no public prices. [4YFN get involved](https://www.4yfn.com/get-involved-4yfn27)
- MWC Customised Programmes offer "networking opportunities and audience generation" with no prices. [MWC](https://mwcbarcelona.com/customised-programmes)
- Historical only: the 2017 4YFN deck listed "VIP Lounge Partner" and "Afterwork Networking Drinks Partner" packages, with Gold at €100,000 and Bronze at €20,000. [4YFN 2017 deck](https://gsma.force.com/4yfnoem/s/Deck_4YFN2017_Partnership.pdf?v=2)
- [VENDOR] Bizzabo: 84% of sponsors say attendee networking matters to their goals; only 30% consistently identify high-quality leads. [Bizzabo](https://bizzabo.com/blog/future-of-event-networking)

### Inferences
- [SPECULATION] A pre-qualified, double-opt-in meeting with a regular attendee is worth more to an exhibitor than a €100-250 badge scan, so per-meeting or per-qualified-lead pricing to exhibitors is plausible.
- [SPECULATION] Risk: paid "boosted" requests clash with the attendee-side cap and the sealed mediator. The paid placement must not bypass consent or the cap, or the product joins the spam that the kit's regulars already complain about (see B3).

### Gaps
- No 2025-2026 public price for sponsored matchmaking from Brella, Grip or Swapcard.
- No hosted-buyer price for a Spanish tech event.
- No lounge sponsorship price newer than 2017.

## A3. Organiser economics: satisfaction, repeat attendance, retention as a lever

### Takeaway
Vendor surveys say networking drives the decision to attend and to return, and organisers admit networking engagement is weak. No source ties a hard NPS or repeat-rate number to networking, and none gives organiser spend on matchmaking.

### Cited Findings
- [VENDOR] Freeman, July 2025: "51% of attendees say effective networking is reason enough to return to an event". This is from a search snippet; the press release returned 403. [GlobeNewswire](https://www.globenewswire.com/news-release/2025/07/23/3120447/0/en/New-Freeman-Trends-Report-Reveals-Meaningful-Networking-is-Key-to-Event-Growth.html); [Freeman report PDF](https://www.freeman.com/wp-content/uploads/2025/07/Freeman-Trends-Report-Summer-2025-Networking.pdf)
- PCMA, citing Freeman: networking matters more to younger generations. [PCMA](https://www.pcma.org/why-your-approach-to-networking-is-not-meeting-attendees-needs/)
- [VENDOR] Bizzabo 2025 Event Networking Report (300+ respondents):
  - 83% of attendees say networking influences their decision to attend.
  - 87% of organisers rate networking "very important".
  - 42% of organisers rate attendee networking engagement low or very low.
  - 34% of attendees say follow-up leads to no meaningful outcome.
  - 27% cite poor matchmaking as a top challenge.
  - 52% use AI or automation for networking.

  [Bizzabo](https://bizzabo.com/blog/future-of-event-networking)
- [VENDOR] Cvent: 40% of planners expect attendance to fall 10% or more in 2026 versus 2025. [Cvent](https://cvent.com/en/blog/events/event-statistics)
- UFI 37th Global Barometer (June 2026): 27% of companies expect revenue growth above 5%, 38% expect stable revenue, and AI is mostly still in testing. [UFI 37](https://clcvecta.nl/media/omofgn0k/ufi-barometer-37-edition.pdf)

### Inferences
- [SPECULATION] Retention is a plausible lever. If 51% would return for good networking and 42% of organisers see low engagement, the organiser is the natural buyer of "better meetings for the regular crowd", because regulars are the bulk of ticket volume. This needs a repeat-rate figure to become a business case.

### Gaps
- No CEIR data retrieved.
- No NPS or repeat-attendance figure tied to networking.
- No organiser spend on event apps or matchmaking.
- Bizzabo sub-sample sizes are not public.

## A4. Employers paying to meet regular attendees (talent)

### Takeaway
Talent Arena is free for visitors and co-located with MWC, so employers and exhibitors fund it. Their package prices are not public.

### Cited Findings
- About 25,000 visitors at Talent Arena 2026, up 25%. [MWC article](https://www.mwcbarcelona.com/articles/talent-arena-consolidates-its-position-as-europes-leading-digital-talent-meeting-point-with-25-000-visitors)
- Talent Arena 2027 runs 1-3 March, co-located with MWC and 4YFN. [Mobile World Capital](https://mobileworldcapital.com/?p=35602)
- Visitor access was free with registration. [Barcelona Activa](https://www.barcelonactiva.cat/-/barcelona-hosts-talent-arena-2026-the-key-event-for-digital-talent/1.1)

### Inferences
- [SPECULATION] At a free talent event, the employer is the only payer. A consented, pre-qualified intro ("this candidate fits and opted in") is a sellable unit. But the kit warns the talent side is thin (B5): employers want senior profiles, while regular complainers are junior.

### Gaps
- No Talent Arena exhibitor or employer prices (official site unreachable).
- No Spanish employer-branding budget benchmarks for events.

## A5. Free tools regular attendees already use, and why it matters for pricing

### Takeaway
Attendees pay nothing for networking tools today. Organisers buy the event apps, and Luma is free for hosts. A paid attendee product competes with a free app the organiser already provides, plus LinkedIn.

### Cited Findings
- Luma Free is "Free, forever", with a 5% fee on paid tickets. Luma Plus is $59/month billed annually. [Luma pricing](https://luma.com/pricing)
- [VENDOR] Swapcard sells to organisers, "starting at $520 /year with 500 attendees included"; its AI meeting generator is an add-on. G2 shows a different figure ($610 for 200 attendees). [Swapcard starter](https://swapcard.com/starter-plan); [Swapcard pricing](https://www.swapcard.com/pricing)
- Brella and Grip do not publish prices. [G2 Brella](https://www.g2.com/products/brella/pricing); [G2 Grip](https://www.g2.com/products/grip-events/pricing)
- The South Summit app gives every attendee double-accept meeting requests. [South Summit](https://www.southsummit.io/e/madrid/en/content/ticketing)

### Inferences
- [SPECULATION] Direct attendee pricing caps at freemium or a few euros, which matches the kit (B4: 37 of 68 regular self-payers choose up to €10/month). The money is in the organiser upsell gap (A1) and exhibitor or employer per-meeting fees (A2, A4).

### Gaps
- Whova and LinkedIn event-feature pricing not checked.

## B1. Kit: event attendance, regular vs senior

### Takeaway
Regulars use events less than execs: 95 of 180 list any of Eventos, Meetups or Ferias, against 17 of 20 execs. Within regulars, juniors go to meetups and seniors go to congresses and professional associations. Almost none name a large tech event.

### Cited Findings (source: respuestas.json, b2.py, b7.py)

P5 channel use:

| Channel | jun_mid (84) | sen_mgr (96) | exec/founder (20) |
|---|---|---|---|
| Eventos presenciales del sector | 20 | 21 | 16 |
| Meetups y quedadas | 19 | 9 | 1 |
| Ferias y congresos | 16 | 29 | 6 |
| Colegio o asociación profesional | 7 | 37 | 6 |
| Any of Eventos, Meetups or Ferias | 45 | 50 | 17 |

- P6 most useful channel: Antiguos compañeros is first for regulars (59 of 180), then Amigos y familia 20, Ferias y congresos 20, LinkedIn 18, Eventos presenciales del sector 13.
- The 45 regulars who list Ferias y congresos are spread across areas: Cultura 8, Industria 8, Hostelería 7, Agro 5, Tecnología 3. These are trade fairs, not MWC-type tech events.
- A regex for MWC, South Summit, 4YFN, Web Summit, DES, Talent Arena, Fitur, Alimentaria, Smart City, IFEMA, Fira, Biospain, Fruit Attraction and Expo across all answers finds 2 of 200 (R092, R165, both "Expo").
- Hours per month on networking (P16), median: jun_mid 4, sen_mgr 3, exec 9. Useful connections in the last 3 months (P3), median: jun_mid 3, sen_mgr 2, exec 5.
- Satisfaction with network (P14, mean): jun_mid 2.26, sen_mgr 2.60, exec 3.05.

### Inferences
- [SPECULATION] The kit describes regulars of local sector events, colegios and trade fairs, not of MWC or South Summit. Pitch claims about "regular MWC attendees" cannot lean on this dataset.

### Gaps
- No question on which events, how many per year, or ticket spend.

## B2. Kit: event complaints, and verification of the earlier 41 of 71

### Takeaway
Regulars complain about events, but mostly that they cannot or will not go (schedule, kids, distance, cost, language) or that the wrong people are in the room. Only 2 regulars ask a tool to guide them inside an event.

### Cited Findings (b5.py, b6.py, b8.py)
- Strict proxy (event word plus a negative word in the same sentence of p08, p12, p13 or p17): 51 of 200; regular 47 of 180 (jun_mid 20, sen_mgr 27); exec 4 of 20.
- Central proxy (event word in p12 or p17): regular 56 of 180, exec 6 of 20.
- Loose proxy (any event word in the four fields): regular 125 of 180; 25-34 49 of 71.
- Earlier figure from [kit_eventos_y_cruce.md](../Eventos%20y%20búsqueda%20discreta%20nicho/kit_eventos_y_cruce.md): 41 of 71 aged 25-34 complain, 18 of them self-pay, 4 hire. It came from manual reading and the id list was not saved, so it cannot be reproduced exactly. My proxies bracket it:
  - Strict: 16 of 71, of whom 9 self-pay and 2 hire.
  - Loose: 49 of 71, of whom 23 self-pay and 5 hire.

  The conclusion holds: high pain, low hiring.
- Quotes, can't or won't attend:
  - R014: "ir a un meetup un jueves a las siete es imposible."
  - R052: "Los eventos de networking son por la tarde-noche y después de una guardia no voy."
  - R168: "el networking presencial siempre es por la tarde y con dos críos no llego."
  - R109: "Los eventos interesantes son en Madrid y para ir tienes que pagar 200 euros de avión."
  - R152: "los eventos son caros o son a las 19h cuando todavía estoy currando"
- Quotes, wrong room or wrong fit:
  - R053: "los meetups de salud digital en Madrid están llenos de consultores y de gente vendiendo"
  - R134: "los eventos de logística en Valencia son para directores y gente de multinacional."
  - R019: "Los eventos tech parecen pensados para chavales de 25"
  - R005: "en los eventos parece que todos se conocen de la universidad."
- Quotes, rejecting the big-event format:
  - R005 p17: "de una en una, no en un evento de 200 personas."
  - R106 p17: "organice cafés uno a uno, sin eventos masivos."
  - R074 p17: "formato pequeño, tipo comida de 4 o 5 personas, no eventos enormes."
- Quotes, asking for help inside or after an event (rare):
  - R089 p17: "Que me presentara a gente concreta en los eventos, tipo 'esta persona también trabaja en mediación cultural, habla con ella'."
  - R030 p17: "Que después de un evento me recordara con quién hablé y de qué".

### Inferences
- [SPECULATION] For a large-event product, the relevant pain is "wrong people in the room" and "I don't know who to talk to". The dominant kit pain, "I can't go", argues for meetings outside the event, which is a different product.

### Gaps
- All proxies are regex-based. No complaint list was hand-coded this round.

## B3. Kit: what regulars want (P10, P11, P17, P25)

### Takeaway
Regulars want a specific introduction to someone one step ahead in their field, or an insider at a target company, ideally 1:1. They do not want executives or investors. sen_mgr also want clients, and they reply to referrals and concrete asks.

### Cited Findings (b2.py, b4.py, b7.py, b8.py; regex coding of open text)

P10 objectives:

| Objective | jun_mid (84) | sen_mgr (96) | exec/founder (20) |
|---|---|---|---|
| Encontrar mentor/a | 42 | 17 | 3 |
| Cambiar de trabajo | 39 | 40 | |
| Aprender de gente de mi sector | 27 | 30 | |
| Conocer gente en mi ciudad | 25 | 26 | |
| Preparar entrevistas con alguien de dentro | 23 | 18 | |
| Conseguir clientes | | 32 | |
| Levantar inversión | | | 10 |
| Contratar talento | | | 8 |

P11, who they want to meet (regex):

| Target | jun_mid (84) | sen_mgr (96) | exec/founder (20) |
|---|---|---|---|
| Someone one step ahead ("con unos años más", "que haya hecho el salto", "cómo entró") | 49 | 22 | 5 |
| Insider at a company or sector | 24 | 16 | 1 |
| Peers | 15 | 9 | |
| Executive, investor or founder | 4 | 8 | 10 |

- Example P11 quotes:
  - R009: "Analistas o data scientists de Valencia con unos años más que yo".
  - R128: "Alguien de 30 y pocos que trabaje en proyectos de hidrógeno o eólica marina en Galicia y que hace 5 años estuviera como yo."
  - R006: "Ingenieros que trabajen o hayan trabajado en grandes tecnológicas en Madrid o Barcelona, mejor si han sido entrevistadores. Con una hora me vale."

P17, what an ideal tool would do (regex):

| Feature | jun_mid (84) | sen_mgr (96) | exec/founder (20) |
|---|---|---|---|
| Introduce or match me with a specific person | 50 | 55 | 10 |
| Small or 1:1 format, no big events | 5 | 13 | |
| Alert me to opportunities, jobs or clients | | 17 | |
| Guidance inside an event | 2 | 0 | |

P25, what makes them reply to a stranger (regex):

| Reason | jun_mid (84) | sen_mgr (96) | exec/founder (20) |
|---|---|---|---|
| Specific, concrete ask | 20 | 24 | |
| Same sector, city or community | | 20 | |
| Referral or mutual contact | | 15 | |
| Not AI, not sales | 16 | 15 | 7 |

- Inbox load (P24): most regulars receive 1-5 messages a month (92 of 180) and only 21 receive 21 or more. Execs: 13 of 20 receive 21 or more.
- AI-written messages (P21): 8 of 20 execs say "Casi todos" of the messages they receive look AI-written.

### Inferences
- [SPECULATION] The request cap protects execs, who are flooded. For regulars the real value is pre-qualification and the brief: a concrete, referenced ask is what makes sen_mgr reply.

### Gaps
- Regex coding is single-pass and unvalidated by hand; counts are indicative.

## B4. Kit: willingness to pay (P18, exact options)

### Takeaway
Regulars split: 68 of 180 would pay themselves, mostly up to €10/month; 96 say No; 16 would only use it if their company pays. Juniors pay little. Seniors and managers pay a bit more and are the main "company pays" group. Execs are the strongest self-payers.

### Cited Findings (b2.py, b5.py, b9.py)

P18 "¿Pagarías por una herramienta así?", counts by option:

| Group | No | Up to €10/month | €10-30/month | More than €30/month | Only if my company pays |
|---|---|---|---|---|---|
| jun_mid (84) | 50 | 26 | 6 | 1 | 1 |
| sen_mgr (96) | 46 | 11 | 22 | 2 | 15 |
| exec/founder (20) | 4 | 3 | 7 | 3 | 3 |
| Regular employees and others (139) | 76 | 28 | 18 | 1 | 16 |
| Regular freelancers (41) | 20 | 9 | 10 | 2 | 0 |
| jun_mid aged 25-34 (56) | 30 | 21 | 4 | 0 | 1 |

Event-goers only:

| Group | No | Up to €10/month | €10-30/month | More than €30/month | Only if my company pays |
|---|---|---|---|---|---|
| jun_mid (45) | 21 | 18 | 4 | 1 | 1 |
| sen_mgr (50) | 17 | 7 | 11 | 2 | 13 |

- Among regular event complainers (strict proxy, 47): 21 self-pay, 5 company-pays, 2 hire.
- P18 asks about "una herramienta así", meaning the tool each person imagined in P17, framed as a monthly subscription. No per-event or per-meeting price exists in the kit.

### Inferences
- [SPECULATION] "Only if my company pays" clusters in sen_mgr (15 of 96) and in event-going sen_mgr (13 of 50). An employer paying for its staff's meetings at a congress is a second B2B route next to the organiser, for example bundled with the ticket the company already buys.
- [SPECULATION] At most about €10 per month or per event can be charged directly to junior regulars.

### Gaps
- No per-event price question. Simulated answers.

## B5. Kit: who regulars want to meet vs who wants to meet them (two-sidedness)

### Takeaway
It is two-sided on paper but asymmetric in motive. Juniors want seniors one step ahead, and seniors are reachable (low inbox) and tick "I can help". But seniors' own goals point elsewhere (a job, clients, learning). Hardly anyone above juniors asks to meet juniors. The give side needs a reason: reciprocity, visibility, clients, or an employer or organiser paying.

### Cited Findings (b4.py, b7.py)
- Demand: 49 of 84 jun_mid want someone one step ahead; 23 want "Preparar entrevistas con alguien de dentro"; 42 want a mentor.
- Stated supply (P22, tick-box):

  | Offer | sen_mgr (96) | jun_mid (84) |
  |---|---|---|
  | Presentar a gente de mi red | 63 | 34 |
  | Preparar entrevistas | 30 | 20 |
  | Revisar CV, portfolio o perfil | 30 | 26 |

  Every one of the 200 ticks "Mentoría en mi campo", so that option carries no signal.
- Who asks for juniors or young profiles in P11: 9 of 200 mention them. Only R021 and R190 (both juniors themselves) mean employers who hire juniors. The others want "notarios jóvenes", "fundadores jóvenes" or young colleagues as partners or clients.
- A regex for giving-back language among sen_mgr (devolver, ayudar a otros, mentorizar, me piden consejo) found no genuine case; the 5 hits are false positives.
- Existing ties (relaciones.json, 415 edges):

  | Pair | Edges | Trust to ask for help |
  |---|---|---|
  | jun_mid with sen_mgr | 169 | 23 |
  | sen_mgr with sen_mgr | 88 | 15 |
  | jun_mid with jun_mid | 80 | 12 |
  | exec with sen_mgr | 43 | 7 |
  | exec with jun_mid | 31 | 7 |
  | exec with exec | 4 | 0 |

- Most common tie type: "Se conocieron en eventos o comunidades del sector", 121 of 415.
- Hiring: 16 of 180 regulars hire now or within 6 months (P23), against 16 of 20 execs. Earlier note [datos_kit.md](datos_kit.md): only 18 of 200 state a real talent need, and 12 of 16 hirers want experienced or senior profiles ([kit_vuelta2.md](kit_vuelta2.md)).

### Inferences
- [SPECULATION] The regular crowd is self-sufficient on the matching side: juniors want sen_mgr, sen_mgr are mostly regulars, and the graph already links them, often through events. No exec supply is needed. The weak point is the senior side's incentive. The product must give sen_mgr something: clients or visibility (32 of 96 want clients), peer learning, or a capped, pre-briefed request that costs them 20 minutes.
- [SPECULATION] This argues against charging the junior side and for having the organiser or the employer pay for the time of both sides.

### Gaps
- Willingness to give is a tick-box (P22), not observed behaviour.
- No question asks seniors whether they would accept meeting requests from juniors.
