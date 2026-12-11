import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree

import pytest

from evals.offline import distractor_agents


REQUEST = "Pause my dentist reminder with Dr. Kim."


def write_legacy_roster(upstream, names):
    path = upstream.data_dir / "execution_agents" / "roster.json"
    path.write_text(json.dumps(names), encoding="utf-8")
    return path


def extract_roster(prompt):
    body = prompt.split("<active_agents>", 1)[1].split("</active_agents>", 1)[0]
    block = f"<active_agents>{body}</active_agents>"
    return block, ElementTree.fromstring(block)


@pytest.mark.parametrize("count", [2, 10, 40, 500, 2000])
def test_bounded_prompt_t02_t03(upstream, count):
    names = [agent["name"] for agent in distractor_agents(count)]
    write_legacy_roster(upstream, names)

    [message] = upstream.interaction.prepare_message_with_history(REQUEST, "")
    block, nodes = extract_roster(message["content"])
    agents = nodes.findall("agent")
    assert len(agents) == min(8, count)
    assert len(block.encode("utf-8")) <= 2048
    assert nodes.find("more").attrib == {"count": str(count - len(agents))}
    assert nodes.find("more").text == "search_agents"
    assert set(upstream.roster.get_agents()) == set(names)


def test_reminder_rotation_changes_routing_evidence(upstream):
    owners = ("Dentist appointments", "Family calendar")
    write_legacy_roster(upstream, owners)
    kim, lee = (
        upstream.triggers.create_trigger(
            agent_name=owner, payload=f"Dentist with Dr. {doctor}",
            start_time="2026-03-02T09:00:00", timezone_name="America/Toronto",
        )
        for owner, doctor in zip(owners, ("Kim", "Lee"))
    )

    def ranked_owner():
        [message] = upstream.interaction.prepare_message_with_history(REQUEST, "")
        block, nodes = extract_roster(message["content"])
        first = nodes.find("agent")
        assert first.attrib["reminder"] == kim.payload
        return block, first.attrib["name"]

    before, owner_before = ranked_owner()
    with sqlite3.connect(upstream.data_dir / "triggers.db") as connection:
        connection.executemany(
            "UPDATE triggers SET agent_name = ? WHERE id = ?",
            [(owners[1], kim.id), (owners[0], lee.id)],
        )
    after, owner_after = ranked_owner()
    assert before != after
    assert (owner_before, owner_after) == owners


def test_legacy_collision_is_marked_without_deleting_or_renaming_agents(upstream):
    names = ["Email Alice", "email-alice", "Ottawa lease"]
    path = write_legacy_roster(upstream, names)
    for name in names:
        upstream.logs.record_request(name, f"First request for {name}")
        upstream.triggers.create_trigger(agent_name=name, payload=f"Reminder for {name}")
    restarted = type(upstream.roster)(path)
    entries = restarted.get_entries()
    assert [entry.name for entry in entries] == names
    assert [entry.ambiguous for entry in entries] == [True, True, False]
    assert [entry.purpose for entry in entries] == ["", "", "First request for Ottawa lease"]
    assert all(entry.created_at is None for entry in entries)
    assert all(len(upstream.triggers.list_triggers(agent_name=name)) == 1 for name in names)
    assert sorted(log.name for log in path.parent.glob("*.log")) == ["email-alice.log", "ottawa-lease.log"]
    [message] = upstream.interaction.prepare_message_with_history("Email Alice", "")
    _, nodes = extract_roster(message["content"])
    assert {node.attrib["name"] for node in nodes.findall("agent") if node.attrib.get("history") == "ambiguous"} == set(names[:2])

    creation = restarted.create("Email--Alice", "This would collide")
    assert creation.entry.name == "Email Alice"
    assert creation.alternative == "Email--Alice 2"
    assert restarted.get_agents() == names


def test_reservations_and_writes_are_atomic_across_directory_instances(upstream):
    path = write_legacy_roster(upstream, ["Email Alice", "Ottawa lease"])
    directories = [type(upstream.roster)(path) for _ in range(8)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        alternatives = list(pool.map(
            lambda directory: directory.create("email-alice", "A different task").alternative,
            directories,
        ))
    assert set(alternatives) == {f"email-alice {number}" for number in range(2, 10)}
    assert upstream.roster.get_agents() == ["Email Alice", "Ottawa lease"]
    with ThreadPoolExecutor(max_workers=8) as pool:
        entries = list(pool.map(
            lambda args: args[0].create(args[1], "A confirmed different task"),
            zip(directories, alternatives),
        ))
    assert all(entry.alternative is None for entry in entries)
    assert set(upstream.roster.get_agents()) == {"Email Alice", "Ottawa lease", *alternatives}


def test_long_xml_sensitive_name_keeps_exact_dispatch_handle_t15(upstream):
    exact = 'Élodie & "Alice" <email> ' + "winter planning " * 10 + "\t"
    write_legacy_roster(upstream, [exact])
    [message] = upstream.interaction.prepare_message_with_history("winter planning", "")
    block, nodes = extract_roster(message["content"])
    agent = nodes.find("agent")
    assert agent.attrib["name"] == exact
    assert 0 < len(agent.attrib["display"]) <= 64
    assert agent.attrib["display"].endswith("…")
    assert len(block.encode("utf-8")) <= 2048
    result = upstream.tools.handle_tool_call("search_agents", {"query": "winter planning"})
    assert result.payload["agents"][0]["name"] == exact
    assert len(json.dumps(result.payload).encode("utf-8")) <= 1024


def test_matching_reminder_lookup_is_bounded_by_distinct_owners_and_read_only(upstream):
    for index in range(40):
        upstream.triggers.create_trigger(
            agent_name=f"Agent {index}", payload="Dentist with Dr. Kim"
        )
    upstream.triggers.create_trigger(agent_name="Agent 0", payload="Second dentist reminder")
    upstream.triggers.create_trigger(
        agent_name="Inactive", payload="Dentist with Dr. Kim", status="completed"
    )
    path = upstream.data_dir / "triggers.db"
    before = path.read_bytes()

    matches = upstream.triggers.find_reminder_matches({"dentist", "kim"})
    assert len(matches) == len({match.owner for match in matches}) == 32
    assert matches[0].owner == "Agent 0"
    assert all(match.payload == "Dentist with Dr. Kim" and match.score == 2 for match in matches)
    assert path.read_bytes() == before


@pytest.mark.parametrize("surface", ["roster", "search"])
def test_one_agent_exposes_all_matching_reminder_count_and_two_excerpts(upstream, surface):
    name = "Family calendar"
    upstream.roster.create(name, "Keep the family calendar up to date.")
    shared = "Dentist appointment " + "with a long shared description " * 10
    for doctor in ("Kim", "Lee"):
        upstream.triggers.create_trigger(agent_name=name, payload=f"{shared}Dr. {doctor}")
    upstream.triggers.create_trigger(agent_name=name, payload="Dentist with Dr. Shah", status="completed")

    if surface == "roster":
        [message] = upstream.interaction.prepare_message_with_history("Pause my dentist reminder.", "")
        block, nodes = extract_roster(message["content"])
        assert len(block.encode("utf-8")) <= 2048
        agents = [node.attrib for node in nodes.findall("agent")]
    else:
        result = upstream.tools.handle_tool_call("search_agents", {"query": "dentist"})
        assert result.success
        assert len(json.dumps(result.payload).encode("utf-8")) <= 1024
        agents = result.payload["agents"]

    [owner] = agents
    assert owner["name"] == name
    assert str(owner.get("matching_reminders")) == "2"
    assert "Dr. Kim" in owner["reminder"]
    assert "Dr. Lee" in owner["other_reminder"]


def test_recent_dispatch_breaks_a_lexical_tie(upstream):
    upstream.roster.create("Ottawa lease", "Check the apartment application.")
    upstream.roster.create("Ottawa condo", "Check the apartment application.")

    def first_candidate():
        [message] = upstream.interaction.prepare_message_with_history("Ottawa", "")
        _, nodes = extract_roster(message["content"])
        return nodes.find("agent").attrib["name"]

    assert first_candidate() == "Ottawa condo"
    assert upstream.roster.record_dispatch("Ottawa lease")
    assert first_candidate() == "Ottawa lease"
