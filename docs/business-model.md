# Beforehand: business model

How Beforehand makes money. Prices and volumes are **our hypotheses**: no organiser or company has validated them yet. Every market figure comes from a source linked at the end.

## One line

The candidate joins for free. The company with a stand pays **470 € per fair** to leave it with meetings already confirmed, with candidates its own agent has already interviewed. The fair's organiser sells it and keeps a share. The numbers here are the same as on the pitch slides (`docs/pitch/`, slide 4).

## 1. The pain that is already paid for

- A large Spanish university job fair brings together 150 to 225 companies and 1,300 to 7,400 attendees. UPV's Foro de Empleo 2025 had more than 215 companies, more than 7,400 attendees and about 41,700 CVs in one day.
- Each company pays **1,150 € to 1,500 € + VAT** per stand at expoTALENT (Universidad de Zaragoza 2025) and **3,000 €** at Forempleo (UC3M 2025), plus staff and travel.
- The day still goes on queues and on CVs nobody reads.
- That budget already exists. We do not ask for a new line in it: we make the existing spend pay off.

## 2. Who pays

| Side | What they get | Price |
|---|---|---|
| **Candidate** | An agent that talks to every company, a brief (why you fit, the first question to ask), and a meeting at the stand | **Free.** The scarce side: without candidates there is no fair. This is how Handshake and Hired work. |
| **Company with a stand** | Hiring and team agents that screen before the fair, and meetings confirmed with a double yes | **Pays** |
| **Organiser** | Stands worth more, figures per company for its exhibitor report, more companies that come back | **Keeps a share** |

## 3. Pricing (hypotheses)

1. **"Stand + Beforehand": 470 € per company per fair**, whatever the number of agents the company runs (hiring and teams). The launch product, sold by the organiser together with the stand. We keep 70 % and the organiser keeps 30 %.
   - It adds 16 % to 41 % to the stand price.
   - Exhibitors already pay add-ons of 50 to 400 $ per exhibitor for lead capture apps, so this is a familiar purchase.
2. **Per confirmed meeting: 15 € per meeting with a double yes, capped per fair.** Phase 2. The company pays only when something happens, and it is the thing we measure best.
3. **Annual company agent: 3,000 € a year.** For companies that go to many fairs: the agent keeps its roles, its culture and its history. This is the recurring part.
4. **Event licence for the organiser: a flat fee per fair.** For example, 5,000 € with every stand included, for organisers who prefer not to sell stand by stand.

## 4. Unit economics of one fair (estimate)

| Item | Value |
|---|---|
| Companies with a stand | 120 |
| Take-up | 50 % → 60 companies |
| Revenue | 60 × 470 € = **28,200 €** |
| Our share (70 %) | 19,740 € |
| Organiser share (30 %) | 8,460 € |
| Variable cost | ~0.20 € per candidate for Claude runs × 1,000 candidates ≈ **200 €** |
| Gross margin | **> 95 %** |

The cost per candidate is an estimate. It must be confirmed with the per-run token log (`/runs/{id}`). One fair pays for the platform.

## 5. Market

- **Market, high case (as on slide 4):** companies spend **up to 770 M€** a year on job fair stands and the staff time behind them, and our service is worth **up to 113 M€** a year: 2,400 fairs × 100 companies × 470 €. Both are our own high-case estimates.
- **Beachhead, Spain, bottom-up:** about 80 university job fairs a year × about 120 companies ≈ 9,600 company-fairs. At 470 €, about **4.5 M€ a year** from universities alone, before sector fairs such as IFEMA. Both inputs are our assumptions: we found no national count of university job fairs.
- **Global:** estimates for event networking and matchmaking software in 2025 range from **0.6 to 3.7 bn $**, growing about 11 % to 12 % a year. The spread comes from each publisher's definition of the market.
- **Expansion path:**
  1. Job fairs in Spain.
  2. Job fairs in Europe and the US. Handshake alone works with more than 1,500 universities.
  3. Conferences, investor events and accelerators: the same agent, a different mission.

## 6. Comparable models

| Company | Who pays | How | What it tells us |
|---|---|---|---|
| Brella, Grip, Swapcard | Organiser | Annual licence plus volume of attendees and exhibitors (Swapcard). Sponsor packages with a cap on leads (Grip). No public prices. | Selling to the organiser is a proven channel. Swapcard has just launched hosted-buyer "smart meetings": the closest product to ours. |
| Handshake | Companies (enterprise plans) and universities through fair fees | Students and basic company accounts free. Campus fairs cost companies 385 to 475 $. | The same split as ours: free candidate, paying company. |
| Hired | Company | 15 % of the first-year salary per hire, or 1 % a month for 24 months. A 10 % offer in 2023-24. Agencies charge 15 % to 25 %. | Pay-on-success can be defended, but a hire is hard for us to measure. A confirmed meeting is easy to measure. |
| Lead capture apps | Exhibitor, sold through the organiser | 50 $ opt-in, 250 $ per exhibitor per event, 350 to 400 $ per licence, about 10 $ per scan | Exhibitors already buy add-ons on top of the stand for qualified contacts. |

## 7. Why we win

- **Proven channel.** Organisers already buy matchmaking. We add agents that interview, and a meeting confirmed at the stand.
- **Nova as a partner.** Nova brings the talent network outside the room and its recruiting customers. This could be a revenue-share or channel deal.
- **It gets harder to copy over time.** Each fair enriches each company's agent, so a returning company does not start from zero.

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| The price (470 €) is not validated | 3 interviews with university careers services and 3 with companies that attend fairs, before setting a price |
| The organiser will not give up margin | A 30 % share, or a flat licence |
| Privacy and trust | Explicit consent, tiers of what is shared, and a double yes before anything private is revealed. Part of the product, not an add-on. |
| Model cost grows with long conversations | The per-run token log and a cap on turns per conversation. Re-measure before setting prices. |

## 9. Pitch line (30 s)

> "A stand at Forempleo costs 3,000 €, and the company spends the day in a queue of CVs. For 470 € more, its agent interviews every candidate before the fair and leaves with meetings both sides have confirmed. The candidate pays nothing. The organiser sells it as an add-on and keeps 30 %. One fair pays for the platform."

## Open questions for the team

- **Price:** is 470 € the right anchor, or should we lead with the per-meeting fee?
- **Nova:** a channel partner, or a data partner with a revenue share?
- **Validation:** who among our contacts runs a careers service or attends fairs as a company?

## Sources

- expoTALENT 2025, Universidad de Zaragoza (stand prices): https://universa.unizar.es/sites/universa/files/archivos/expoTALENT25/web%20empresas%202025/dossier%20ExpoTALENT25%202025.pdf
- Forempleo 2025, UC3M (exhibitor price): https://forempleo.uc3m.es/empresas2025/wp-content/uploads/sites/20/2025/04/Dossier_Forempleo_2025.pdf
- UNIR virtual fair (free stands): https://www.unir.net/estudia-con-nosotros/bolsa-de-empleo-coie/feria-virtual-empleo/inscripcion-empresas/
- Foro de Empleo UPV 2026 magazine (2025 figures): https://www.upv.es/entidades/sie/wp-content/uploads/2026/04/REVISTA-FORO-2026.pdf
- Universidad de Navarra fair report 2025: https://www.unav.edu/documents/d/practicas-y-empleo/informe-feria-2025
- Swapcard pricing: https://www.swapcard.com/pricing-plans
- Swapcard hosted buyer and smart meetings: https://www.swapcard.com/blog/swapcard-unveils-hosted-buyer-smart-meetings-exhibitor-marketplace
- Grip sponsorship and monetisation: https://www.grip.events/sponsorship-and-monetization
- Brella pricing on G2: https://www.g2.com/products/brella/pricing
- Handshake business model: https://joinhandshake.co.uk/blog/careers-services/about-handshake-discover-our-business-model-and-why-we-are-trusted-by-over-1500-universities-worldwide
- CSUN career fair fees: https://www.csun.edu/career/recruit-matadors/services-fees
- Hired billing (TechCrunch): https://techcrunch.com/?p=909976
- Hired 10 % success fee offer: https://employerhelpcenter.hired.com/en/support/solutions/articles/12000096229-hired-limited-time-offer-10-success-fee-ends-january-31-2024-
- Event lead capture cost 2026: https://wavecnct.com/blogs/event-lead-capture-cost
- Whova lead retrieval: https://whova.com/trade-show-app-lead-retrieval/lead-retrieval-app/
- Verified Market Research, event networking and matchmaking: https://www.verifiedmarketresearch.com/product/event-networking-and-matchmaking-platform-market/
- Wise Guy Reports, event networking and matchmaking: https://www.wiseguyreports.com/reports/event-networking-and-matchmaking-platform-market
- pmarketresearch, event networking and matchmaking: https://pmarketresearch.com/worldwide-event-networking-and-matchmaking-platform-market-research
