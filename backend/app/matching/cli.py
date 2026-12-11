"""Manual runs of the Part 3 matching functions. `python -m app.matching.cli shortlist R153`.

Cards are built without a key or the other parts: from the vault's public text and its `ask` items for the
demo cluster. This is a stand-in for people.* and agents.build_card, which are stubs on main. Subcommands
`judge` and `brief` are added by later tasks.
"""
from __future__ import annotations

import argparse
import sys

from app.contracts import AgentCard
from app.matching import vault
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.matching.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sl = sub.add_parser("shortlist", help="print the shortlist for one demo-cluster person")
    sl.add_argument("person_id")
    sl.add_argument("-k", type=int, default=5)
    sl.set_defaults(func=_shortlist)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
