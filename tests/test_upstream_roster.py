import asyncio
import json
import sqlite3
from xml.etree import ElementTree

import pytest

from evals.offline import distractor_agents
from evals.selectors import roster_block_bytes


REQUEST = "Pause my dentist reminder with Dr. Kim."


def write_roster(upstream, names):
    path = upstream.data_dir / "execution_agents" / "roster.json"
    path.write_text(json.dumps(names), encoding="utf-8")


def extract_roster(prompt):
    body = prompt.split("<active_agents>", 1)[1].split("</active_agents>", 1)[0]
    nodes = ElementTree.fromstring(f"<active_agents>{body}</active_agents>")
    return body, [node.attrib["name"] for node in nodes]


@pytest.mark.parametrize(
    "count, helper_bytes",
    [(2, 57), (10, 281), (40, 1121), (500, 14001), (2000, 57001)],
)
def test_upstream_prompt_renders_every_roster_entry(upstream, count, helper_bytes):
    realistic = [agent["name"] for agent in distractor_agents(count)]
    helpers = [f"helper-{i:03d}" for i in range(count)]

    measured = {}
    for label, names in (("realistic", realistic), ("helper-NNN", helpers)):
        write_roster(upstream, names)
        [message] = upstream.interaction.prepare_message_with_history(REQUEST, "")
        body, actual = extract_roster(message["content"])

        # UPSTREAM BUG: fixed in commit 2
        assert actual == names
        measured[label] = len(body.encode("utf-8"))
        assert measured[label] == roster_block_bytes(names)

    # UPSTREAM BUG: fixed in commit 2
    assert measured["helper-NNN"] == helper_bytes
    print(
        f"{count:,} agents: {measured['realistic']:,} realistic bytes, "
        f"{measured['helper-NNN']:,} helper-NNN bytes"
    )


def test_upstream_prompt_is_blind_to_reminder_owner_rotation(upstream):
    owners = ("Dentist appointments", "Family calendar")
    write_roster(upstream, owners)
    kim, lee = (
        upstream.triggers.create_trigger(
            agent_name=owner,
            payload=f"Dentist with Dr. {doctor}",
            start_time="2026-03-02T09:00:00",
            timezone_name="America/Toronto",
        )
        for owner, doctor in zip(owners, ("Kim", "Lee"))
    )

    def owner_payloads():
        return tuple(
            [
                (row.id, row.payload, row.agent_name)
                for row in upstream.triggers.list_triggers(agent_name=owner)
            ]
            for owner in owners
        )

    assert owner_payloads() == (
        [(kim.id, kim.payload, owners[0])],
        [(lee.id, lee.payload, owners[1])],
    )
    [before] = upstream.interaction.prepare_message_with_history(REQUEST, "")

    # Ownership has no public reassignment API. Rotate the existing fixture rows
    # directly so only their owners change, keeping the trigger IDs and payloads.
    with sqlite3.connect(upstream.data_dir / "triggers.db") as connection:
        connection.executemany(
            "UPDATE triggers SET agent_name = ? WHERE id = ?",
            [(owners[1], kim.id), (owners[0], lee.id)],
        )
    assert owner_payloads() == (
        [(lee.id, lee.payload, owners[0])],
        [(kim.id, kim.payload, owners[1])],
    )
    [after] = upstream.interaction.prepare_message_with_history(REQUEST, "")

    # UPSTREAM BUG: fixed in commit 2
    assert before["content"].encode("utf-8") == after["content"].encode("utf-8")


def test_upstream_agent_callback_receives_same_full_roster(upstream, monkeypatch):
    names = [agent["name"] for agent in distractor_agents(40)]
    write_roster(upstream, names)
    runtime = upstream.interaction.InteractionAgentRuntime()
    prompts = []

    async def reply(**kwargs):
        prompts.append(kwargs["messages"][0]["content"])
        return {"choices": [{"message": {"content": "Acknowledged."}}]}

    monkeypatch.setattr(upstream.interaction, "request_chat_completion", reply)
    callback = f"[SUCCESS] {names[0]}: The draft is ready."
    assert asyncio.run(runtime.execute(REQUEST)).success
    assert asyncio.run(runtime.handle_agent_message(callback)).success
    user_prompt, callback_prompt = prompts
    assert f"<new_agent_message>\n{callback}\n</new_agent_message>" in callback_prompt
    user_roster = extract_roster(user_prompt)
    callback_roster = extract_roster(callback_prompt)
    # UPSTREAM BUG: fixed in commit 2
    assert callback_roster == user_roster
    # UPSTREAM BUG: fixed in commit 2
    assert callback_roster[1] == names


def test_upstream_distinct_names_share_one_log_file(upstream):
    names = ["Email Alice", "email-alice"]
    for name in names:
        upstream.roster.add_agent(name)
        upstream.logs.record_request(name, f"First request for {name}")

    upstream.roster.load()
    assert upstream.roster.get_agents() == names
    files = list((upstream.data_dir / "execution_agents").glob("*.log"))
    transcripts = [upstream.logs.load_transcript(name) for name in names]
    # UPSTREAM BUG: fixed in commit 2
    assert [path.name for path in files] == ["email-alice.log"]
    # UPSTREAM BUG: fixed in commit 2
    assert transcripts[0] == transcripts[1]
    # UPSTREAM BUG: fixed in commit 2
    assert all(f"First request for {name}" in transcripts[0] for name in names)
