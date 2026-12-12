"""The token budget: one bounded prompt per call, oldest messages first, longest excerpts next."""

import re
from datetime import UTC, datetime

from standup.core import agent, pipeline
from standup.core.agent import PromptUsage, Turn, _Piece, _tokens
from standup.core.agent.commands import Keep, Select, Write
from standup.core.models import ChatMessage, Scope, Slide, VisualElement
from standup.core.projects import ChatLog

TODAY = datetime(2026, 8, 3, tzinfo=UTC)


def message(text: str) -> _Piece:
    return _Piece("message", body=f"user: {text}", title="CONVERSATION")


def excerpt(text: str, path: str = "repo/src/a.py") -> _Piece:
    return _Piece("excerpt", head=f"id: {path}\n", body=text, title="RELEVANT INDEXED EXCERPTS")


def fixed(text: str) -> _Piece:
    return _Piece("fixed", head=text)


def test_tokens_is_a_ceiling_estimate_not_a_tokenizer():
    assert _tokens("") == 0
    assert _tokens("abcd") == 1
    assert _tokens("abcde") == 2


def test_a_prompt_within_the_budget_is_joined_untouched():
    pieces = [fixed("PROJECT\n2 files"), message("hello"), excerpt("def a():\n    pass")]
    prompt, usage = agent._bound(pieces)

    assert prompt == "PROJECT\n2 files\n\nCONVERSATION\nuser: hello\n\nRELEVANT INDEXED EXCERPTS\nid: repo/src/a.py\ndef a():\n    pass"
    assert (usage.tokens, usage.chars) == (_tokens(prompt), len(prompt))
    assert usage.messages_dropped == 0
    assert usage.excerpts_trimmed == 0


def test_the_oldest_messages_go_first(monkeypatch):
    monkeypatch.setattr(agent, "PROMPT_TOKEN_BUDGET", 10)
    pieces = [fixed("PROJECT\nsmall"), message("one"), message("two"), message("three")]

    prompt, usage = agent._bound(pieces)

    assert "user: three" in prompt
    assert "user: two" in prompt
    assert "user: one" not in prompt
    assert usage.messages_dropped == 1
    assert usage.excerpts_trimmed == 0


def test_the_longest_excerpt_is_trimmed_before_any_shorter_one(monkeypatch):
    monkeypatch.setattr(agent, "PROMPT_TOKEN_BUDGET", 160)
    pieces = [
        fixed("PROJECT\nsmall"),
        excerpt("x" * 400, "repo/src/long.py"),
        excerpt("y" * 200, "repo/src/medium.py"),
        excerpt("z" * 50, "repo/src/short.py"),
    ]

    prompt, usage = agent._bound(pieces)

    # One trim, and it landed on the 400-character excerpt: halved to the floor, id line kept.
    assert "id: repo/src/long.py" in prompt
    assert [p for p in pieces if p.head.startswith("id: repo/src/long.py")][0].body == "x" * 200
    assert [p for p in pieces if p.head.startswith("id: repo/src/medium.py")][0].body == "y" * 200
    assert [p for p in pieces if p.head.startswith("id: repo/src/short.py")][0].body == "z" * 50
    assert usage.excerpts_trimmed == 1
    assert usage.messages_dropped == 0


def test_an_excerpt_is_dropped_once_it_reaches_the_floor(monkeypatch):
    monkeypatch.setattr(agent, "PROMPT_TOKEN_BUDGET", 60)
    pieces = [
        fixed("PROJECT\nsmall"),
        message("hello there"),
        excerpt("x" * 400, "repo/src/long.py"),
        excerpt("y" * 100, "repo/src/short.py"),
    ]

    prompt, usage = agent._bound(pieces)

    assert "id: repo/src/long.py" not in prompt
    assert "id: repo/src/short.py" in prompt
    assert "y" * 100 in prompt
    assert usage.excerpts_trimmed >= 2


def test_fixed_pieces_are_never_trimmed(monkeypatch):
    monkeypatch.setattr(agent, "PROMPT_TOKEN_BUDGET", 30)
    deck_state = "DECK\n" + "slide " * 400
    pieces = [fixed(deck_state), message("one"), message("two"), excerpt("x" * 400)]

    prompt, usage = agent._bound(pieces)

    assert deck_state in prompt
    assert "user: one" not in prompt and "user: two" not in prompt
    assert "x" * agent.EXCERPT_FLOOR_CHARS not in prompt
    assert usage.messages_dropped == 2


def test_a_deck_too_large_to_describe_still_sends_its_state(monkeypatch):
    monkeypatch.setattr(agent, "PROMPT_TOKEN_BUDGET", 10)
    deck_state = "DECK\n" + "slide " * 400
    pieces = [fixed(deck_state), message("one"), excerpt("x" * 400)]

    prompt, usage = agent._bound(pieces)

    assert deck_state in prompt
    assert "user: one" not in prompt and "id:" not in prompt
    assert usage.tokens > agent.PROMPT_TOKEN_BUDGET


def test_a_section_title_survives_its_first_piece_being_dropped(monkeypatch):
    monkeypatch.setattr(agent, "PROMPT_TOKEN_BUDGET", 7)
    pieces = [message("one"), message("two"), message("three")]

    prompt, _ = agent._bound(pieces)

    assert prompt.startswith("CONVERSATION\nuser: ")
    assert "user: one" not in prompt
    assert "user: three" in prompt


def test_usage_reports_what_a_turn_should_log():
    assert PromptUsage(4200, 16800).line() == "4200 tokens (16800 chars)"
    assert PromptUsage(4200, 16800, messages_dropped=3).line() == (
        "4200 tokens (16800 chars); dropped 3 oldest messages"
    )
    assert PromptUsage(4200, 16800, excerpts_trimmed=2).line() == (
        "4200 tokens (16800 chars); trimmed 2 excerpts"
    )


def test_an_evidence_piece_trims_its_text_and_source_never_its_id():
    block = (
        "id: repo/src/hub.py\nfiles: repo/src/hub.py\ndefines: Router\nchanged: first commit\n"
        "text: class Router\nsource:\nclass Router:\n    pass\n"
    )

    piece = agent._evidence_piece(block)

    assert (piece.kind, piece.title) == ("excerpt", "EVIDENCE")
    assert piece.head + piece.body == block
    assert piece.head.startswith("id: repo/src/hub.py")
    assert piece.body.startswith("text: class Router")


def test_an_evidence_block_without_text_or_source_has_nothing_to_trim():
    block = "id: repo/src/leaf.py\nfiles: repo/src/leaf.py\ndefines: alone"

    piece = agent._evidence_piece(block)

    assert piece.body == ""
    assert piece.text == block


class StubClient:
    def __init__(self, *turns: Turn) -> None:
        self.turns = list(turns)
        self.prompts: list[str] = []

    async def structured(self, prompt, schema, *, system=None, max_tokens=None):
        self.prompts.append(prompt)
        return self.turns.pop(0)

    async def describe_image(self, data, media_type, *, prompt, max_tokens=None):
        return "The deck reads well; the first slide is dense."


async def talk(client, store, project_id, *messages):
    history = [ChatMessage(role="user", content=said, at=TODAY) for said in messages]
    return await agent.converse(client, store, project_id, history, today=TODAY)


async def test_every_call_records_its_prompt_size_in_the_job_log(store, project, tmp_path):
    log = ChatLog(tmp_path / "chat")
    log.append("user", "what is attached?")
    client = StubClient(Turn(reply="Two files."))

    await agent.converse(client, store, project.id, log.read(), today=TODAY, log=log)

    sizes = [m for m in log.read() if m.role == "prompt"]
    assert len(sizes) == len(client.prompts)
    for entry, prompt in zip(sizes, client.prompts, strict=True):
        match = re.fullmatch(r"(\d+) tokens \((\d+) chars\)", entry.content)
        assert match, entry.content
        assert int(match[1]) == _tokens(prompt)
        assert int(match[2]) == len(prompt)


async def test_a_tight_budget_trims_the_oldest_messages_of_a_real_turn(store, monkeypatch):
    monkeypatch.setattr(agent, "PROMPT_TOKEN_BUDGET", 60)
    made = store.create("Bare")
    client = StubClient(Turn(reply="ok"))

    await talk(
        client,
        store,
        made.id,
        "first message, long ago, " * 20,
        "second message, also old, " * 20,
        "what is on the deck right now?",
    )

    prompt = client.prompts[0]
    assert "what is on the deck right now?" in prompt
    assert "first message, long ago" not in prompt
    assert "second message, also old" not in prompt
    assert "DECK" in prompt


async def test_prompt_sizes_are_logged_but_never_read_back_as_conversation(
    store, project, tmp_path
):
    log = ChatLog(tmp_path / "chat")
    log.append("user", "build the deck")
    first = StubClient(
        Turn(reply="", commands=[Keep(action="keep", ids=["src/imaginary.py"])]),
        Turn(reply="ok"),
    )
    await agent.converse(first, store, project.id, log.read(), today=TODAY, log=log)

    log.append("user", "what happened?")
    second = StubClient(Turn(reply="ok"))
    await agent.converse(second, store, project.id, log.read(), today=TODAY, log=log)

    # The size entries sit in the log, but only what was said comes back as conversation.
    assert any(m.role == "prompt" for m in log.read())
    assert "user: what happened?" in second.prompts[0]
    assert "command:" in second.prompts[0]
    assert "tokens (" not in second.prompts[0]


async def test_bookkeeping_entries_do_not_displace_real_messages_from_the_window(
    store, project, tmp_path
):
    log = ChatLog(tmp_path / "chat")
    for number in range(agent.MAX_HISTORY_MESSAGES):
        log.append("user", f"history-marker-{number}")
    client = StubClient(
        Turn(reply="", commands=[Keep(action="keep", ids=["nope"])]),
        Turn(reply="ok"),
        Turn(reply="ok"),
    )
    # A turn with a log writes prompt and command entries between the messages it reads.
    await agent.converse(client, store, project.id, log.read(), today=TODAY, log=log)

    log.append("user", "history-marker-latest")
    client = StubClient(Turn(reply="ok"))
    await agent.converse(client, store, project.id, log.read(), today=TODAY, log=log)

    prompt = client.prompts[0]
    assert f"user: history-marker-{agent.MAX_HISTORY_MESSAGES - 1}" in prompt
    assert "user: history-marker-latest" in prompt
    assert "user: history-marker-0" not in prompt


async def test_a_visual_review_records_its_call_too(store, project, index, tmp_path, monkeypatch):
    scope = Scope(slide_budget=1)
    chosen = pipeline.select(store, project.id, index, "peek", scope).selection.chosen[0]
    (store.paths(project.id).deck / pipeline.SELECTION_FILE).unlink()
    log = ChatLog(tmp_path / "chat")
    log.append("user", "standup tomorrow")

    client = StubClient(
        Turn(
            reply="",
            changes_deck=True,
            commands=[Select(action="select", request="standup", scope=scope)],
        ),
        Turn(reply="", changes_deck=True, commands=[Keep(action="keep", ids=[chosen.candidate.id])]),
        Turn(
            reply="",
            changes_deck=True,
            commands=[
                Write(
                    action="write",
                    slides=[
                        Slide(
                            candidate_id=chosen.candidate.id,
                            title="Router",
                            bullets=["a"],
                            elements=[
                                VisualElement(
                                    id="title",
                                    kind="text",
                                    x=0,
                                    y=0,
                                    width=100,
                                    height=100,
                                    text="Router",
                                )
                            ],
                        )
                    ],
                )
            ],
        ),
        Turn(reply="Done."),
    )
    await agent.converse(client, store, project.id, log.read(), today=TODAY, log=log)

    recorded = [m.content for m in log.read() if m.role == "prompt"]
    assert len(recorded) == len(client.prompts) + 1  # every structured call, plus the review
    assert any("contact sheet image" in line for line in recorded)


async def test_bounded_prompt_keeps_what_the_turn_needs(store, project, index):
    """At the shipped budget nothing is trimmed: the whole build still sees deck, evidence and the
    latest message, exactly as before the budget existed."""
    scope = Scope(slide_budget=1)
    chosen = pipeline.select(store, project.id, index, "peek", scope).selection.chosen[0]
    (store.paths(project.id).deck / pipeline.SELECTION_FILE).unlink()
    client = StubClient(
        Turn(
            reply="",
            changes_deck=True,
            commands=[Select(action="select", request="standup", scope=scope)],
        ),
        Turn(reply="", changes_deck=True, commands=[Keep(action="keep", ids=[chosen.candidate.id])]),
        Turn(reply="One slide on the router."),
    )

    await talk(client, store, project.id, "standup tomorrow")

    assert len(client.prompts) == 3
    for prompt in client.prompts:
        assert _tokens(prompt) <= agent.PROMPT_TOKEN_BUDGET
    assert "class Router" in client.prompts[1]
    assert "DECK" in client.prompts[1]
