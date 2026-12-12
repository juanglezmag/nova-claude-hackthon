"""Ephemeral fair for a local walkthrough. Run from backend with python -m scripts.rehearsal."""
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


def main():
    # Keep these flags in this process only. Do not load a development or production .env.
    os.environ.update(MOCK_PARTS="all", DB_PATH=":memory:", PART3_STATE="", ANTHROPIC_API_KEY="",
                      ADMIN_TOKEN="", FAKE_NOVA="0", EVENTS="", SEED_MODE="sync", PAIR_CACHE="1",
                      FAKE_TURN_DELAY_MS="250", REPLAY_TURN_DELAY_MS="0",
                      ALLOWED_ORIGINS="http://127.0.0.1:3375", MCP_ALLOWED_HOSTS="127.0.0.1:8875")
    import uvicorn
    from app import main as api, people
    from app.platform import karumi, recruiters
    from app.platform.models import StandInfo
    from app.platform.store import store

    # Notifications and stand prep are separate from the mock agent pipeline.
    people.send_brief = lambda *_: False
    people.notify_match = lambda *_: None
    karumi.prepare_soon = lambda *_: None

    today = datetime.now(ZoneInfo("Europe/Madrid")).replace(hour=0, minute=0, second=0, microsecond=0)
    slug = api.DEFAULT_EVENT.id
    api.DEFAULT_EVENT = api.DEFAULT_EVENT.model_copy(update={
        "name": "Local rehearsal · Simulated agents", "starts": today.isoformat(),
        "ends": (today + timedelta(days=2)).isoformat(),
    })
    stands = {"R001": StandInfo(company="Demo One"), "R002": StandInfo(company="Demo Two")}
    store.events[slug] = store.events[slug].model_copy(update={
        "event": api.DEFAULT_EVENT, "stands": list(stands), "stand_info": stands,
    })
    print("Local simulation only. Use fictional profiles. Ctrl-C clears this event.", flush=True)
    print("Demo One recruiter code (this session only)", recruiters.new_code(slug, "Demo One"), flush=True)
    uvicorn.run(api.app, host="127.0.0.1", port=8875, access_log=False)


if __name__ == "__main__":
    main()
