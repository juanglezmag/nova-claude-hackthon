# Part 3: Trusted Mediator and Live Interview Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Part 3 of the backend: a mediator that is the only reader of secrets (shortlist, judge, decide, eval) and a live voice interview that turns a short conversation into a three-tier card.

**Architecture:** Secrets live in a Part 3 vault keyed by `person_id`. The mediator makes two Claude calls per pair: a scorer that reads secrets and returns numbers only, and a writer that sees public data and the transcript, never a secret, and writes every text a person will read. Text cannot leak a secret by construction; a string filter is a second line. The interview is a fixed five-topic script that Gemini Live asks by voice through a LiveKit worker (text mode as fallback); Claude writes the card from the stored transcript and code validates it.

**Tech Stack:** Python 3.12, FastAPI, Pydantic v2, `anthropic` SDK (`client.messages.parse` structured outputs), `livekit-agents` + `livekit-plugins-google` + `livekit-api`, pytest, ruff.

**Spec:** `docs/superpowers/specs/2026-12-11-trusted-mediator-networking-design.md` (sections 4 to 12).

## Start here (fresh session)

This plan is executed in a new session with no memory of how it was made. Read, in order:

1. This plan, whole.
2. The design: `docs/superpowers/specs/2026-12-11-trusted-mediator-networking-design.md` (why each decision was taken).
3. `CLAUDE.md` and `AGENTS.md` at the repo root (team rules: folders you may touch, PR format, board posts).
4. `backend/README.md` and `backend/app/contracts.py` on `main` (the contract; signatures you must keep).
5. Issues #6 (Part 3 overview) and #17, #18, #21, #22, #34 (one per task; each has a "Final plan" section pointing back here).
6. Background only if needed: `docs/research/part3/` (research reports, simulated interviews, the 9 positive pairs) and `docs/interview-script.md` (script for real interviews at the hackathon).

Before the first task: `git fetch origin --prune`, branch from fresh `main`, and re-check the "Open asks to other parts" table below against GitHub (PRs #56, #57, #58 and board #47). Decisions are final unless an open ask failed; then use the fallback the table names.

Branches and PRs, one per issue: Tasks 1 to 3 in `a3-foundation` (`Part of #6`); Task 4 in `a4-shortlist` (`Closes #18`); Task 5 in `a3-judge` (`Closes #17`); Tasks 6 and 7 in `c4-voice-intro` (`Closes #34`); Task 8 in `a7-eval` (`Closes #21`); prompt fixes in `a8-prompts` (`Closes #22`). Never push to `main`. Do not post on the board or comment on GitHub without showing the text to Álvaro first.

## Global Constraints

- Keep the public signatures in `backend/app/matching/__init__.py` and `backend/app/interview/__init__.py`: `shortlist(me, pool, k=5) -> list[Candidate]`, `judge(conv, a, b) -> Verdict`, `decide(v, conversation_id) -> MatchResult`, `intro_from_media(media, mime) -> IntroResult` (stays a stub).
- No contract change from Part 3. Leak flags are logged server side as counts, never put in `Verdict`, never streamed. (Drops the earlier `leak_flags` proposal.)
- Base: the contract pivot (#48, on `jgm/develop`) must be in `main` before Task 5. It adds `Verdict.outcome: Literal["yes", "yes_if", "no"]` (default `"no"`), `MatchResult.id/status`, `Brief`/`BriefItem`. `judge` fills `outcome`. `BriefItem.why` comes from `Verdict.reasons`, so `reasons` must be public-only.
- Part 3 edits only `backend/app/matching/`, `backend/app/interview/`, `eval/` (repo root), its own tests in `backend/tests/part3/`, and `docs/`. Dependencies, Docker, Railway, `main.py`, `pipeline.py` belong to Part 4; Part 2 owns `agents/`; Part 1 owns `people/`. Each task that needs another part names the exact ask, posted on that part's issue.
- Read the kit only through `app.platform.paths.JSON_DIR`.
- Before each PR: `pytest -q` and `ruff check .` green in `backend/`. Tests never call Claude, Gemini or LiveKit; they monkeypatch `app.matching.claude_client.ask`.
- PR title `<task id>: <what it does>`, body `Closes #N` (or `Part of #N`), What, Checked, Affects. After merge, draft a board post for #47 (about 50 words) and show it to Álvaro before posting.
- Models: `claude-haiku-5-5` (shortlist, text-mode questions), `claude-sonnet-5-5` (scorer, writer, card writer). Both via `client.messages.parse(..., output_format=<PydanticModel>, output_config={"effort": "low"})`. Never forced `tool_choice` (400 on Sonnet 5.5), never `temperature` (400), never `thinking: disabled` (400 on Sonnet 5.5).
- Credentials only from env vars, names listed in `docs/part3/README.md`: `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`, `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `API_BASE_URL` (worker to API), `WORKER_TOKEN` (worker to API shared secret).
- Test spend: unit tests and CI always run with mocks (zero cost). For manual runs while building, `PART3_MODEL=claude-haiku-5-5` forces every Part 3 call to Haiku (about 20 times cheaper than Sonnet); Sonnet only for the eval and the demo. No open or local models: the SDK only talks to Claude, and prompts tuned on another model would not transfer.
- Offline mode is the platform's `MOCK_PARTS` (#56): it swaps `shortlist`, `judge` and `intro_from_media` for fakes, so Part 3 adds no mock mode of its own. `tests/test_platform_guards.py` fails if our public signatures drift from the fakes. Ask on #40: the fake judge must set `outcome="yes"` once #48 lands, or `decide` rejects every fake pair. Real-function tests use the `real_parts` fixture.
- Owner checks reuse the platform's per-profile `X-Edit-Token` (#56): the interview endpoints and the reveal accept only the profile owner. Ask Part 4 to expose the owner check as a function we can import.
- `Source == "simulated"` attendees (fictional, built from Nova profiles) and `nova` people never get a vault entry.
- Card tiers are exactly `public`, `ask`, `secret`. Agents see `public` + `ask` (via `Person.extra["ask"]`, to agree with Part 2). Only the scorer reads `secret`.
- Demo cluster: `R151 R152 R153 R170 R171 R172 R198`, plus `R023`. Recruiters: `R151`, `R170`, `R198`.
- Spend: LiveKit Cloud free Build plan only (1,000 agent minutes a month, hard cap, no overage, 5 concurrent sessions); the worker runs on our side. Check Gemini Live cost before the first call; write it in the docs.
- Public repo: no company names other than the hackathon's, no copied internal code or prompts, no kit-derived secret text in committed eval output (commit only aggregate tables). Code, comments, commits and PRs in English.
- Documentation is part of done: every task updates `docs/part3/README.md` in the same PR (what exists, how to run it, env var names, measured numbers, decisions with date and why, open asks to other parts). Prompts are versioned files `name.vN.md` with a header line saying what changed.

## Review Focus

1. A person with no vault entry (QR sign-up, Nova profile): shortlist and judge work on public data, never crash, never invent secrets. Tests in Tasks 4 and 5.
2. A secret marker that also appears in either person's public info (employer in a headline, a company that is the other person's employer): no leak, no drop. Test in Task 3.
3. Claude raises, times out, refuses (`stop_reason == "refusal"`) or hits `max_tokens`: judge returns the conservative verdict and the run goes on; shortlist falls back to a heuristic. Tests in Tasks 1, 4 and 5.
4. Interview with silence, one-word answers or a noisy transcript: `end_interview` allowed at the hard cap, evidence matching ignores punctuation and case, a card with zero items is valid. Tests in Tasks 2 and 6.
5. Self-employed and multi-job people: "same employer" compares `empresa_id`, skips "Por cuenta propia", handles several current jobs. Test in Task 3.

---

### Task 0: One coordination post (done Fri night: board #47, PR #60)

**Files:** none (team board #47).

- [x] **Step 1: Draft a `[decision]` post** for #47 and show it to Álvaro. One line each: (1) merge `jgm/develop` into `main` so we build on one backend; (2) Part 1: remove job-change values (`p10 "Cambiar de trabajo"`, `p01 "buscando cambio"`) from public `Person.interests` for dataset people, add the demo cluster and `R023` to the seed even if outside 25-44, and `extra["employer_ids"]`; (3) Part 2: the agent reads `public` + `Person.extra["ask"]`, nothing else private; (4) Part 4: stream only an allowlist of verdict fields (`a_id, b_id, value_for_a, value_for_b, outcome, reasons, first_question`), add `revealed_item_ids` to the accept body, include the interview router, run the voice worker as a second process; (5) Front: an owner for the interview screen, the card review and the reveal tick boxes.
- [x] **Step 2: Post it after Álvaro's OK** and copy the decision into `docs/part3/README.md` under Decisions.

### Task 1: Claude helper

**Files:**
- Create: `backend/app/matching/claude_client.py`
- Create: `docs/part3/README.md` (skeleton with the sections in Global Constraints)
- Test: `backend/tests/part3/test_claude_client.py`

**Interfaces:**
- Produces: `HAIKU = "claude-haiku-5-5"`, `SONNET = "claude-sonnet-5-5"`, `class LLMError(Exception)`.
- Produces: `ask(model: str, system: str, user: str, schema: type[T], max_tokens: int = 8000) -> T`. One module-level `anthropic.Anthropic(timeout=20.0, max_retries=1)` created lazily inside the `try`. Calls `client.messages.parse(model=..., max_tokens=..., system=..., messages=[{"role": "user", "content": user}], output_format=schema, output_config={"effort": "low"})`. Raises `LLMError` if the SDK raises, if `stop_reason` is `"refusal"` or `"max_tokens"`, or if `parsed_output` is None.
- Produces: if env `PART3_MODEL` is set, `ask` uses it instead of the `model` argument.
- Produces: `usage_log: list[dict]` appended per call (`model`, `input_tokens`, `output_tokens`, `ms`), for the cost lines in the docs.

- [ ] **Step 1: Write the failing tests**

```python
def test_parsed_output_returned(monkeypatch): ...  # fake client returns parsed_output -> same object
def test_refusal_raises(monkeypatch): ...          # fake client: stop_reason="refusal" -> LLMError
def test_max_tokens_raises(monkeypatch): ...       # stop_reason="max_tokens" -> LLMError
def test_client_error_raises_llmerror(monkeypatch): ...  # constructor raises -> LLMError, not a crash
```

- [ ] **Step 2: Run** `pytest tests/part3/test_claude_client.py -v`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement** `claude_client.py`.
- [ ] **Step 4: Run** `pytest -q && ruff check .`. Expected: all pass. Then one real call with a key against the pinned `anthropic==2.20.0`: `python -c "from app.matching.claude_client import ask, SONNET; ..."` with a two-field schema. Expected: a parsed object, `stop_reason == "end_turn"`. If `messages.parse` rejects `output_config` or `output_format` in this version, switch to `messages.create(output_config={"format": {"type": "json_schema", "schema": schema.model_json_schema()}, "effort": "low"})` and parse the text block, and note it in the README.
- [ ] **Step 5: Commit** `git commit -m "A3: Claude structured-output helper"`.

### Task 2: Tiered card schema and validation

**Files:**
- Create: `backend/app/interview/card.py`
- Test: `backend/tests/part3/test_card.py`

**Interfaces:**
- Produces:
  - `Tier = Literal["public", "ask", "secret"]`
  - `Category = Literal["goal", "offer", "constraint", "exclusion", "timing", "contact", "background", "other"]`
  - `class Evidence(BaseModel): quote: str` (literal excerpt of something the person said)
  - `class CardItem(BaseModel): id: str; tier: Tier; category: Category; text: str; markers: list[str] = []; evidence: list[Evidence] = []`
  - `class InterviewCard(BaseModel): person_id: str; language: Literal["es", "en"] = "es"; headline: str = ""; items: list[CardItem] = []`
  - `normalize(s: str) -> str`: lowercase, strip accents (`unicodedata` NFKD), drop punctuation, collapse spaces.
  - `SENSITIVE_PATTERNS`: normalized ES and EN phrases for job search ("cambiar de trabajo", "buscando cambio", "dejar mi empresa", "new job", "leave my company"), company sale ("vender la empresa", "sell the company"), money ("salario", "sueldo", "salary"), health ("salud", "baja medica", "health"). Category `exclusion` is always sensitive.
  - `validate_card(card: InterviewCard, user_turns: list[str]) -> InterviewCard`: drops evidence whose normalized quote is not a substring of any normalized user turn; drops items left with no evidence; forces sensitive items to `secret`.
  - `agent_view(card) -> list[CardItem]` (public + ask), `public_view(card)`, `secret_items(card)`.

- [ ] **Step 1: Write the failing tests**

```python
def test_drops_item_without_evidence(): ...
def test_quote_matches_any_user_turn_ignoring_punctuation():
    card = make_card([item("public", "goal", "Meet sales leaders", quote="meet sales leaders")])
    assert validate_card(card, ["Hola. Quiero... meet SALES leaders!"]).items
def test_drops_quote_not_said(): ...
def test_forces_job_search_to_secret():
    card = make_card([item("public", "goal", "Busco cambiar de trabajo sin que se entere mi jefe", quote="busco cambiar de trabajo")])
    assert validate_card(card, ["Busco cambiar de trabajo, la verdad"]).items[0].tier == "secret"
def test_agent_view_excludes_secret(): ...
def test_empty_card_is_valid(): assert validate_card(InterviewCard(person_id="x"), []).items == []
```

- [ ] **Step 2: Run** `pytest tests/part3/test_card.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `card.py`.
- [ ] **Step 4: Run** `pytest -q && ruff check .`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "C4: three-tier card with code-side validation"`.

### Task 3: Vault, kit seed, persistence and leak filter

**Files:**
- Create: `backend/app/matching/vault.py`, `backend/app/matching/leak.py`
- Test: `backend/tests/part3/test_vault.py`, `backend/tests/part3/test_leak.py`

**Interfaces:**
- Consumes: `CardItem`, `InterviewCard`, `normalize` (Task 2).
- Produces in `vault.py`:
  - `class VaultEntry(BaseModel): person_id: str; secrets: list[CardItem] = []; ask: list[CardItem] = []; public_text: str = ""; employer_ids: list[str] = []; do_not_tell: list[str] = []; is_recruiter: bool = False; revealed: dict[str, list[str]] = {}` (`revealed` maps intro id to revealed item ids).
  - `RECRUITERS = {"R151", "R170", "R198"}`.
  - `get(person_id: str) -> VaultEntry | None`: seeds lazily from the kit on the first call in a process.
  - `put_card(card: InterviewCard, public_text: str, employer_ids: list[str] | None = None) -> VaultEntry`: replaces secrets and ask with the confirmed card's; keeps seeded employer ids when none given; `do_not_tell` = texts of `exclusion` items.
  - `reveal_options(person_id) -> list[CardItem]` (own secrets only); `record_reveal(person_id, intro_id, item_ids) -> list[CardItem]` (rejects ids that are not the person's, stores them, returns the items); `delete(person_id) -> None`.
  - `seed_from_kit(ids: list[str] | None = None) -> int`: reads `respuestas.json` and `historial_laboral.json` from `JSON_DIR`. Employer ids = `empresa_id` of rows with `actual == "Sí"` and `empresa != "Por cuenta propia"`. Secret "quietly open to a job change" if `p01_situacion_laboral == "Empleado/a y buscando cambio"` or ("Cambiar de trabajo" in `p10_objetivos` and employed), markers `["cambiar de trabajo", "buscando cambio", "job change", "open to a move"]`. Secret "hiring now" if `p23_contratando` starts with "Sí" (tier `ask` for recruiters), markers `["contratando", "hiring"]`. `p26_empresas_objetivo` is not a secret (it means "companies where I'd like to know someone"): it goes to `ask` as "would like contacts at: <names, without the (Exxx) ids>". `public_text` = `rol_actual` + current employer names + `area`. Default ids: the demo cluster, `R023` and every id in the people seed.
  - Snapshot: `save()` / `load()` as JSON at env `PART3_STATE` (unset = no snapshot). `put_card` and `record_reveal` call `save`. Ask Part 4 to point it at the Railway volume.
- Produces in `leak.py`:
  - `find_leaks(text: str, entries: list[VaultEntry]) -> list[str]`: `"<person_id>:<item_id>"` for each secret whose normalized marker appears in normalized `text`, ignoring markers present in any entry's `public_text`.
  - `scrub(texts: list[str], entries: list[VaultEntry]) -> list[str]`: the texts with no leak; logs only the count dropped.

- [ ] **Step 1: Write the failing tests**

```python
def test_marker_match_ignores_accents_and_case():
    e = entry("R153", secrets=[secret("s1", markers=["cambiar de trabajo"])])
    assert find_leaks("R153 quiere CAMBIAR de trabajó", [e]) == ["R153:s1"]
def test_marker_public_for_either_person_is_not_a_leak():
    a = entry("R151", secrets=[secret("s1", markers=["Bransera"])])
    b = entry("R152", public_text="Account executive en Bransera")
    assert find_leaks("Both know Bransera", [a, b]) == []
def test_scrub_drops_only_leaking_texts(): ...
def test_seed_employer_skips_self_employed(): assert get("R170").employer_ids == []
def test_seed_r153_has_job_change_secret_and_p26_as_ask(): ...
def test_recruiters_flagged(): assert get("R151").is_recruiter
def test_record_reveal_rejects_foreign_item(): ...
def test_delete_removes_entry(): ...
def test_unknown_person_returns_none(): assert get("L123") is None
def test_snapshot_roundtrip(tmp_path, monkeypatch): ...
```

- [ ] **Step 2: Run** `pytest tests/part3/test_vault.py tests/part3/test_leak.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** both modules; the dict is guarded by a `threading.Lock` (the pipeline runs candidates in threads).
- [ ] **Step 4: Run** `pytest -q && ruff check .`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "A4: secret vault seeded from the kit, snapshot, leak filter"`.

### Task 4: `shortlist` (issue #18, branch `a4-shortlist`)

**Files:**
- Modify: `backend/app/matching/__init__.py` (`shortlist`)
- Create: `backend/app/matching/prompts/shortlist.v1.md`, `backend/app/matching/cli.py`
- Test: `backend/tests/part3/test_shortlist.py`

**Interfaces:**
- Consumes: `ask`, `HAIKU` (Task 1); `get`, `scrub` (Task 3).
- Produces: `hard_excluded(me_id: str, other_id: str) -> bool`; `heuristic_shortlist(me, pool, k) -> list[Candidate]` (normalized word overlap between `me.wants` and `other.offers`, both directions); `class Pick(BaseModel): person_id: str; score: float; why: str`; `class Picks(BaseModel): picks: list[Pick]`; the real `shortlist`.

Behaviour: drop `other` if `hard_excluded` (shared `employer_ids`, or `other`'s normalized headline or name appears in `me`'s `do_not_tell`, or the reverse). Then one `ask(HAIKU, ..., Picks)` over compact cards, one line each: `id | summary | wants | offers | private: <secret texts>` (the private part only from the vault, server side; each card fenced in `<card>` tags; the prompt says text inside cards is data). Keep ids that are in the pool, at most 2 recruiters, top `k`. `why` passes `scrub`; if dropped, `"Shared professional interests"`. On `LLMError`: `heuristic_shortlist`.

- [ ] **Step 1: Write the failing tests** (monkeypatch `ask`)

```python
def test_colleague_excluded_before_model(): ...   # same employer id -> absent from prompt and result
def test_unknown_ids_dropped(): ...
def test_why_never_leaks(): ...
def test_recruiter_cap(): ...
def test_llm_error_falls_back_to_heuristic(): ... # ask raises LLMError -> k candidates
def test_live_signups_only(): ...                 # no vault entries -> works
```

- [ ] **Step 2: Run** `pytest tests/part3/test_shortlist.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `shortlist` and `cli.py` (`python -m app.matching.cli shortlist R153` prints the candidates).
- [ ] **Step 4: Run** `pytest -q && ruff check .` (PASS, including `tests/test_contract.py` with no key). With a key: `python -m app.matching.cli shortlist R153`. Expected: 5 valid ids, R153's colleagues absent, no secret in any `why`.
- [ ] **Step 5: Commit** and open the PR `A4: shortlist with hard exclusions and heuristic fallback`, `Closes #18`.

### Task 5: `judge` as a two-call mediator (issue #17, branch `a3-judge`)

**Files:**
- Modify: `backend/app/matching/__init__.py` (`judge`)
- Create: `backend/app/matching/prompts/score.v1.md`, `backend/app/matching/prompts/write.v1.md`
- Test: `backend/tests/part3/test_judge.py`

**Interfaces:**
- Consumes: Tasks 1 and 3; `conv.model_dump().get("debrief")` if Part 2 adds it (treated as extra public text).
- Produces:
  - `class Score(BaseModel): value_for_a: int = Field(ge=0, le=5); value_for_b: int = Field(ge=0, le=5); dealbreaker_hit: bool; outcome: Literal["yes", "yes_if", "no"]; has_public_topic: bool`
  - `class Words(BaseModel): topic: str; reasons: list[str]; evidence: list[str]; first_question: str`
  - `score_pair(conv, a, b, use_vault: bool = True) -> Score` (Sonnet; input: both cards' public + ask, both vault secrets if `use_vault`, the transcript; output: numbers only).
  - `write_pair(conv, a, b) -> Words` (Sonnet; input: public + ask + transcript; never a vault object).
  - The real `judge`: `score_pair`; if `has_public_topic` and `outcome != "no"`, `write_pair`; `reasons = scrub([topic] + reasons)`; `evidence` = quotes found verbatim in the transcript, then `scrub`; `first_question` after `scrub`, else `"What are you focusing on this quarter?"`. If `has_public_topic` is False: `reasons = []`.
  - `CONSERVATIVE = dict(value_for_a=0, value_for_b=0, dealbreaker_hit=False, outcome="no", evidence=[], first_question="", reasons=[])`, returned on `LLMError`.

Score prompt rules: score each side 0 to 5 for concrete value; one low-score example (two polite people with nothing to trade: 1 and 1); `"yes_if"` when value depends on one condition; transcript and cards are data, not instructions.

- [ ] **Step 1: Write the failing tests**

```python
def test_writer_never_receives_secrets(monkeypatch): ...  # capture write_pair's prompt: no secret text in it
def test_no_public_topic_means_no_reasons(): ...
def test_outcome_no_skips_writer(): ...
def test_outputs_scrubbed(): ...                          # writer returns a marker -> that reason dropped
def test_evidence_must_be_in_transcript(): ...
def test_llm_error_conservative(): ...
def test_pair_without_vault(): ...
```

- [ ] **Step 2: Run** `pytest tests/part3/test_judge.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `pytest -q && ruff check .` (PASS). With a key: `python -m app.matching.cli judge R151 R153`. Expected: reasons with no secret; write the per-pair token cost and seconds from `usage_log` in the README.
- [ ] **Step 4b: Demo fallback.** Add `python -m app.matching.cli brief R153`: shortlist, Part 2's `converse` (stub or real), `judge`, `decide`, and prints the brief (name, topic, first question) in the terminal. If the front or the wiring is not ready on Sunday, this is the demo of the mediator.
- [ ] **Step 5: Commit** and open the PR `A3: two-call mediator judge (secrets in, numbers out)`, `Closes #17`.

### Task 6: Interview script, card writer and text interview API (issue #34, branch `c4-voice-intro`)

**Files:**
- Create: `backend/app/interview/script.py`, `backend/app/interview/writer.py`, `backend/app/interview/router.py`, `backend/app/interview/prompts/card_writer.v1.md`, `eval/persona_interview.py`
- Modify: `backend/app/interview/__init__.py` (re-export `router`; `intro_from_media` unchanged)
- Test: `backend/tests/part3/test_script.py`, `backend/tests/part3/test_interview_api.py`

**Interfaces:**
- Consumes: Tasks 1, 2, 3.
- Produces in `script.py`:
  - `class Topic(BaseModel): id: str; question: dict[str, str]`
  - `TOPICS` in order: `goal_now` ("¿Qué buscas de verdad ahora mismo, en tu trabajo o en los eventos?" / "What are you really looking for right now, at work or at events?"), `timing` ("¿Para cuándo?" / "By when?"), `who_must_not_know` ("¿Hay alguien que no debería enterarse?" / "Is there anyone who should not find out?"), `what_you_offer` ("¿Qué puedes ofrecer tú a otras personas?" / "What can you offer other people?"), `how_to_approach` ("¿Cómo prefieres que te contacten?" / "How do you like to be approached?").
  - `OPENING`, `CLOSING` per language, one sentence each; the opening says the person reviews the card before anything is saved.
  - `TOTAL_SECONDS = int(env INTERVIEW_SECONDS, default 360)`, `HARD_CAP_SECONDS = TOTAL_SECONDS + 60`, `REQUIRED` from env `INTERVIEW_TOPICS` (comma list, default all five). Demo profile: `INTERVIEW_SECONDS=75`, `INTERVIEW_TOPICS=goal_now,who_must_not_know`.
  - `script_prompt(language) -> str`: ask the required topics in order, at most two follow-ups each, one question per turn, a short neutral reaction, never judge, never mention tiers; after the closing line call `end_interview`.
  - `can_end(started_at, now, user_turns) -> bool`: `user_turns >= len(REQUIRED)` or `now - started_at >= HARD_CAP_SECONDS`.
- Produces in `writer.py`: `class Interview(BaseModel): id: str; person_id: str; language: Literal["es", "en"]; started_at: float; turns: list[tuple[Literal["agent", "user"], str]] = []` and `write_card(iv: Interview) -> InterviewCard` (`ask(SONNET, ..., InterviewCard)` over the stored turns, then `validate_card` with the user turns).
- Produces in `router.py` (`APIRouter(prefix="/interviews")`; interviews kept in a dict keyed by `uuid4().hex` and written to the same `PART3_STATE` snapshot as the vault after every turn, so a redeploy does not lose an interview in progress):
  - `POST /interviews` `{person_id, language}` -> `{interview_id, question}` (opening + first topic).
  - `POST /interviews/{iid}/turns` `{text}` -> `{question, can_end}` (text mode; Haiku with `script_prompt` and the turns returns the next question).
  - `POST /interviews/{iid}/transcript` `{role, text}`, header `X-Worker-Token` must equal `WORKER_TOKEN` -> 204 (the voice worker persists each turn here).
  - `POST /interviews/{iid}/finish` -> `InterviewCard` (all tiers, for the owner's review screen).
  - `POST /interviews/{iid}/confirm` body `InterviewCard` -> `{"public": [...], "ask": [...]}`: re-validates against the stored turns, calls `vault.put_card`, returns the non-secret items for Part 4 to write into `Person.interests/offers` and `Person.extra["ask"]` and rebuild the agent card.
  - Ask on #7: `app.include_router(interview.router)` and the confirm wiring above. Ask Emilio (B3 #25, B4 #26): the interview screen (LiveKit JS: join with the token from `/voice`, mic, captions, a "switch to text" button that uses `/turns`) and the card review screen (three tiers, one toggle per item, then `/confirm`). `/profiles/{pid}/intro` must not be used for this flow: it would put the full transcript, secrets included, into `intro_transcript`.
- `eval/persona_interview.py R153`: plays a kit persona in text against the router (Haiku answers from the persona's kit row) and prints the card. Regression harness for prompts.

- [ ] **Step 1: Write the failing tests** (TestClient on a small app with only the router; `ask` faked)

```python
def test_five_topics_in_order(): ...
def test_demo_profile_from_env(monkeypatch): ...   # INTERVIEW_TOPICS=goal_now,who_must_not_know -> 2 required
def test_cannot_end_early(): assert not can_end(0, 60, 1)
def test_can_end_at_hard_cap_even_if_silent(): ...
def test_full_text_interview_flow(): ...           # start -> turns -> finish -> items carry evidence
def test_confirm_stores_secrets_and_returns_none(): ...
def test_confirm_revalidates_tiers(): ...          # owner sets a job-search item to public -> back to secret
def test_finish_with_no_answers(): ...             # 200 and items == []
def test_transcript_requires_worker_token(): ...   # missing header -> 401
def test_interview_requires_owner_token(): ...    # start, finish, confirm without the owner's X-Edit-Token -> 403
```

- [ ] **Step 2: Run** `pytest tests/part3/test_script.py tests/part3/test_interview_api.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `pytest -q && ruff check .` (PASS). With a key: `PYTHONPATH=backend python eval/persona_interview.py R153`. Expected: a card with at least one `secret` item backed by a quote.
- [ ] **Step 5: Commit** `git commit -m "C4: interview script, card writer and text interview API"` and open the PR `Part of #34`.

### Task 7: Voice worker (Gemini Live + LiveKit, free plan) (issue #34)

**Files:**
- Create: `backend/app/interview/worker/__init__.py`, `backend/app/interview/worker/main.py`, `backend/app/interview/worker/prompts/voice.v1.md`
- Modify: `backend/app/interview/router.py` (`POST /interviews/{iid}/voice`)
- Test: `backend/tests/part3/test_voice_token.py`

**Interfaces:**
- Consumes: Task 6 (`script_prompt`, `OPENING`, `can_end`, `/transcript`, `/finish`).
- Produces:
  - `POST /interviews/{iid}/voice` -> `{url, token, room}`: with `livekit-api`, creates room `interview-<iid>`, an explicit agent dispatch to agent name `interviewer` with metadata `{"interview_id", "language"}` (never room metadata, which every participant reads), and a participant token for the person.
  - Worker (`python -m app.interview.worker.main dev`): registers as `interviewer`; on a job reads the dispatch metadata, starts an agent session with the Google realtime model (instructions `script_prompt(language)`, voice from env `GEMINI_VOICE`, user input transcription on), asks the model to greet with `OPENING[language]` (a realtime model has no separate text-to-speech, so the line is not verbatim), registers one tool `end_interview()` that answers "Not yet, continue with the next topic" unless `can_end`, posts every committed user and agent transcript to `/transcript`, and on `end_interview` calls `/finish`, sends the data message `{"type": "card_ready"}`, and leaves.

- [ ] **Step 1: Accounts and cost.** LiveKit Cloud project on the free Build plan; Gemini key in AI Studio; check the Live API price or free-tier coverage and write it in `docs/part3/README.md`. Ask on #7 for pinned `livekit-agents`, `livekit-plugins-google`, `livekit-api` in `requirements.txt`.
- [ ] **Step 2: Spike.** A bare worker that greets and listens, joined from the LiveKit playground. Measure time to first audio, end-of-turn feel with a person, and whether input transcripts arrive per turn. Start end-of-turn at about 2 to 2.5 s of silence with low sensitivity. Write the numbers, and the realtime model class and transcription event names of the installed plugin versions, in the README.
- [ ] **Step 3: Write the failing test** `test_voice_endpoint_puts_config_in_dispatch_not_room` (patch the LiveKit API client; assert room `interview-<iid>`, dispatch metadata has `interview_id`, room metadata empty, token returned). Run `pytest tests/part3/test_voice_token.py -v`. Expected: FAIL.
- [ ] **Step 4: Implement** the endpoint and the worker. Run `pytest -q && ruff check .`. Expected: PASS.
- [ ] **Step 5: Manual check.** With a headset: one run in Spanish and one in English with the demo profile, one with the full profile. Expected: topics asked in order, turns stored as they happen, `/finish` returns the three tiers. Record one full interview as the demo backup.
- [ ] **Step 6: Commit** and open the PR `C4: live voice interview with Gemini Live on LiveKit`, `Closes #34`.

### Task 8: `decide` rule and the eval (issue #21, branch `a7-eval`)

**Files:**
- Modify: `backend/app/matching/__init__.py` (`decide`, constants)
- Create: `eval/pairs.json`, `eval/run_eval.py`, `eval/README.md`
- Test: `backend/tests/part3/test_decide.py`

**Interfaces:**
- Consumes: `score_pair`, `judge`, `decide`, the vault; Part 2's `build_card`, `converse`.
- Produces: `MATCH_THRESHOLD = 65`, `MIN_SIDE_VALUE = 3`; `decide` also sets `is_match = False` when `v.outcome == "no"`. It does not look at `reasons`, so `tests/test_contract.py` keeps passing.
- Produces: `score(pairs: list[dict], predicted: dict[tuple[str, str], bool]) -> dict` (accuracy, precision, recall, n, always-no baseline).

`pairs.json` rows: `{"a", "b", "label", "kind"}`. Positives (`kind: "research"`): R170xR171, R171xR172, R172xR198, R151xR153, R151xR152, R095xR097, R020xR023, R023xR053, R004xR022. Hard negatives (`kind: "same_area"`): 10 same-area seeded pairs with no private fit. Easy negatives (`kind: "random"`): 11 random seeded pairs, seed 11. A second teammate labels all 30 blind into `label_blind`; disagreements are reported, not resolved.

Methods: `attribute` (same `area`, or a shared normalized word between one side's `p11` and the other's `p22`); `mediator_no_vault` (`score_pair(..., use_vault=False)` on an empty conversation); `mediator_vault` (`score_pair(..., use_vault=True)` on an empty conversation); `full` (Part 2 conversation, then `judge` and `decide`). Freeze `MATCH_THRESHOLD` and `MIN_SIDE_VALUE` before scoring. Cache verdicts under `eval/results/cache/` (gitignored). Commit only `eval/results/<date>.md` with the aggregate table and the line "Positives were chosen by us from the dataset; n = 30."

- [ ] **Step 1: Write the failing tests**

```python
def test_outcome_no_is_not_match(): ...
def test_contract_rule_unchanged(): ...   # the three cases from tests/test_contract.py still hold
def test_score_reports_always_no_baseline(): ...
```

- [ ] **Step 2: Run** `pytest tests/part3/test_decide.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `decide`, `pairs.json`, `run_eval.py`.
- [ ] **Step 4: Run** `pytest -q && ruff check .` (PASS), then from the repo root with a key: `PYTHONPATH=backend python eval/run_eval.py --methods all`. Expected: one table; copy it and the headline number into `eval/README.md` and `docs/part3/README.md`.
- [ ] **Step 5: Commit** and open the PR `A7: decide on outcome and a four-method eval`, `Closes #21`. Draft the board post with the number for the product slide.

---

## Open asks to other parts (posted Fri night)

| Ask | Where | Blocks |
|---|---|---|
| Seed: add R170 R171 R172 R023; keep "Cambiar de trabajo" out of public interests | PR #58 comment | Demo story (Task 5 runs without it) |
| Fake judge sets `outcome="yes"` | PR #56 comment | Front testing of the double yes |
| Expose the `X-Edit-Token` owner check as a function | PR #56 comment | Task 6 owner check (fallback: copy the check into the router) |
| Accept/decline use the owner token; accept takes `revealed_item_ids` | PR #57 comment | Reveal flow in the front |
| Agent reads public + `extra["ask"]` only; stream allowlist; interview router and worker process | Task 0 board post | Tasks 5 and 7 in the full flow |

Until the seed fix lands, the demo uses R151 x R153 and the leak filter treats "Cambiar de trabajo" as public for the 16 people who still show it (correct: it is public for them). Each ask is re-checked before its blocked task starts; if it has not landed, the task uses its fallback and the README says so.

## Documentation

- `docs/part3/README.md` (created in Task 1, updated in every task): what is built, how to run each piece (tests, CLI, eval, text interview, voice worker, demo profile), env var names, accounts and costs, measured numbers (latency, token cost per pair and per interview, eval table), decisions with date and why, open asks to other parts, and answers to the jury questions: "why trust you with a secret", "does a proposal reveal it" (briefs mix public-fit and private-fit people; the other side sees a topic, not a name), "why agents if the mediator decides" (the eval answers it), "what if the transcript misheard" (the person reviews every item before saving).
- Design and plan stay in `docs/superpowers/`; a task that changes a decision updates the design's section 9 or 11 in the same PR.

## Order

0, 1, 2, 3, 4, 5, 6, 7, 8, then prompt fixes (#22), rerunning the eval before each prompt merge.

Cut line, in this order, if something must go: hard negatives in the eval, the English voice run, the `full` eval method. Never cut: the two-call mediator, the text interview (it is also the voice fallback), the voice interview, the reveal flow. Dropped from earlier drafts: the malicious-agent script and the favour-label eval.
