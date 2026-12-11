"""Manual runs of the Part 3 matching functions.

`python -m app.matching.cli shortlist R153` builds cards from the vault's public text and `ask` items (no key needed).
`judge A B` and `brief R153` need ANTHROPIC_API_KEY (PART3_MODEL=claude-haiku-5-5 for cheap runs); their cards come
from Part 1's attendees through Part 2's build_card, and a person not found there gets a card from the vault's public text.
"""
from __future__ import annotations

import argparse
import sys
import time

from app import agents, matching, people
from app.contracts import AgentCard
from app.matching import claude_client, vault
from app.matching.shortlisting import shortlist


def vault_card(person_id: str) -> AgentCard | None:
    e = vault.get(person_id)
    if e is None:
        return None
    return AgentCard(
        person_id=person_id, summary=e.public_text,
        wants=[i.text for i in e.ask if i.category == "goal"], offers=[i.text for i in e.ask if i.category == "offer"],
    )


def _shortlist(args: argparse.Namespace) -> int:
    me = vault_card(args.person_id)
    if me is None:
        print(f"no vault entry for {args.person_id}", file=sys.stderr)
        return 1
    pool = [c for c in (vault_card(i) for i in vault.DEMO_IDS) if c is not None]
    print(f"shortlist for {args.person_id} (pool {len(pool)}, k {args.k})")
    for c in shortlist(me, pool, args.k):
        print(f"{c.person_id}\t{c.prefilter_score:.2f}\t{c.why}")
    return 0


def _card(pid: str, attendees: list | None = None) -> tuple[str, AgentCard]:
    """(display name, card) for a person id."""
    for p in attendees if attendees is not None else people.load_event_attendees("nova-claude-hackathon"):
        if p.id == pid:
            return p.display_name, agents.build_card(p)
    entry = vault.get(pid)
    return pid, AgentCard(person_id=pid, summary=(entry.public_text if entry else "") or pid, wants=[], offers=[])


def _judge(a_id: str, b_id: str):
    attendees = people.load_event_attendees("nova-claude-hackathon")
    (_, a), (_, b) = _card(a_id, attendees), _card(b_id, attendees)
    return matching.judge(agents.converse(a, b), a, b)


def cmd_judge(args) -> int:
    start, used = time.monotonic(), len(claude_client.usage_log)
    v = _judge(args.a, args.b)
    calls = claude_client.usage_log[used:]
    print(v.model_dump_json(indent=2))
    print(f"calls={len(calls)} input_tokens={sum(c['input_tokens'] for c in calls)} "
          f"output_tokens={sum(c['output_tokens'] for c in calls)} seconds={time.monotonic() - start:.1f}")
    return 0


def cmd_brief(args) -> int:
    attendees = people.load_event_attendees("nova-claude-hackathon")
    name, me = _card(args.person, attendees)
    cards = [_card(pid, attendees) for pid in vault.DEMO_IDS if pid != args.person]
    pool = [c for _, c in cards]
    names = {c.person_id: n for n, c in cards}
    shown = 0
    for cand in matching.shortlist(me, pool):
        other = next((c for c in pool if c.person_id == cand.person_id), None)
        if other is None:
            continue
        v = matching.judge(agents.converse(me, other), me, other)
        result = matching.decide(v, conversation_id="cli")
        if result.is_match:
            shown += 1
            print(f"{names.get(other.person_id, other.person_id)} | {v.reasons[0] if v.reasons else '-'} | {v.first_question}")
    if not shown:
        print(f"No matches for {name}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.matching.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sl = sub.add_parser("shortlist", help="print the shortlist for one demo-cluster person")
    sl.add_argument("person_id")
    sl.add_argument("-k", type=int, default=5)
    sl.set_defaults(func=_shortlist)
    j = sub.add_parser("judge", help="converse and judge one pair")
    j.add_argument("a")
    j.add_argument("b")
    j.set_defaults(func=cmd_judge)
    b = sub.add_parser("brief", help="shortlist, converse, judge, decide for one person")
    b.add_argument("person")
    b.set_defaults(func=cmd_brief)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
