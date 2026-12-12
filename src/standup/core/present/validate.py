"""The trust boundary: a plan that drifts from the selection, names what does not exist, or
crams more onto a slide face than a slide can hold, is refused."""

import re
from pathlib import PurePosixPath

from standup.core.index.docs import IMAGE_MEDIA_TYPES
from standup.core.models import Index, Selection, Slide, SlidePlan

_TOKEN = re.compile(r"[A-Za-z0-9_./-]+")
# A call names something this project defines, with or without arguments - `verify(token)` used to
# sail through unchecked while `verify()` was caught, which is backwards: the more specific claim is
# the one worth checking. `deck.save()` names a method on someone else's object, so the leading dot
# is excluded rather than checked against symbols we never indexed. No space before the paren, so
# "Figure (below)" - a parenthetical, not a call - isn't misread as one; nested calls in the
# argument list aren't matched, which is a real bullet's prose, not real code.
_CALL = re.compile(r"(?<![.\w])([A-Za-z_]\w*)\([^()]*\)")


def _named_files(text: str, suffixes: set[str]) -> set[str]:
    """Only tokens carrying an extension the project actually uses. `e.g.` is prose, not a file."""
    return {
        token.removeprefix("./")
        for token in _TOKEN.findall(text)
        if PurePosixPath(token).suffix in suffixes
    }


def _known(named: str, paths: set[str]) -> bool:
    return any(path == named or path.endswith(f"/{named}") for path in paths)


def _known_image(image: str, paths: set[str]) -> bool:
    return image in paths and PurePosixPath(image).suffix.lower() in IMAGE_MEDIA_TYPES


# How much one slide face may say, whatever backs the slide.
_TITLE_WORDS = 12
_BULLET_SLOTS = 5
_BULLET_WORDS = 15
_FACE_WORDS = 60


def _words(text: str) -> int:
    """Words as a reader counts them: whitespace-separated."""
    return len(text.split())


def _face_problems(slide: Slide) -> list[str]:
    """How much one slide may hold. Free slides included — the audience sees the same face either
    way — and both bullet columns count, which render identically.
    """
    faults = []
    title_words = _words(slide.title)
    if title_words > _TITLE_WORDS:
        faults.append(
            f"{slide.candidate_id}: a title must be at most {_TITLE_WORDS} words,"
            f" but this one has {title_words}"
        )
    for kind, bullets in (("bullet", slide.bullets), ("secondary bullet", slide.secondary_bullets)):
        if len(bullets) > _BULLET_SLOTS:
            faults.append(
                f"{slide.candidate_id}: a slide has at most {_BULLET_SLOTS} {kind}s,"
                f" but this one has {len(bullets)}"
            )
        faults += [
            f"{slide.candidate_id}: a {kind} must be at most {_BULLET_WORDS} words,"
            f" but {bullet!r} has {_words(bullet)}"
            for bullet in bullets
            if _words(bullet) > _BULLET_WORDS
        ]
    face = sum(_words(part) for part in (slide.title, slide.subtitle, slide.secondary_title))
    face += sum(_words(bullet) for bullet in (*slide.bullets, *slide.secondary_bullets))
    if face > _FACE_WORDS:
        faults.append(
            f"{slide.candidate_id}: a slide face must be at most {_FACE_WORDS} words,"
            f" but this one has {face}"
        )
    return faults


def order_fault(slides: list[Slide], selection: Selection) -> str | None:
    """None once every chosen candidate has exactly one slide, in selection order. Shared by
    `problems()` and `pipeline.render()`, which used to hand-roll the identical check."""
    expected = [entry.candidate.id for entry in selection.chosen]
    actual = [slide.candidate_id for slide in slides if not slide.free]
    if actual == expected:
        return None
    return f"the slides must be exactly {expected}, in that order, but were {actual}"


def problems(plan: SlidePlan, selection: Selection, index: Index) -> list[str]:
    """Everything wrong with a plan. Empty means it can be trusted."""
    order = order_fault(plan.slides, selection)
    return [*([order] if order else []), *slide_problems(plan.slides, index)]


def slide_problems(slides: list[Slide], index: Index) -> list[str]:
    """Grounding faults for the slides being written, without requiring a complete plan. A free
    slide carries no evidence to check by design — the caller already guaranteed its id doesn't
    collide with a real candidate — but it still gets the face limits: the audience sees one deck
    either way.

    Names are checked against the whole index rather than the slide's own candidate. Nothing
    fabricated passes either way, but scoping it per candidate also rejected true statements — "this
    replaces src/session.py", "now calls verify()" — and a slide that may not refer to anything
    outside its own file can only be written vaguely. Vague was the defect.
    """
    faults = []

    paths = {facts.path for facts in index.files}
    paths |= {path for commit in index.commits for path in commit.changes}
    suffixes = {PurePosixPath(path).suffix for path in paths} - {""}
    symbols = {symbol.name for facts in index.files for symbol in facts.symbols}

    for slide in slides:
        images = [slide.image, *(element.image for element in slide.elements)]
        faults += [
            f"{slide.candidate_id}: there is no attached image {image!r}"
            for image in images
            if image and not _known_image(image, paths)
        ]
        faults += _face_problems(slide)
        if slide.free:
            continue

        for text in (
            slide.title,
            slide.subtitle,
            *slide.bullets,
            slide.secondary_title,
            *slide.secondary_bullets,
            slide.speaker_notes,
            *(element.text for element in slide.elements if element.kind == "text"),
        ):
            faults += [
                f"{slide.candidate_id}: there is no file {named!r}"
                for named in _named_files(text, suffixes)
                if not _known(named, paths)
            ]
            faults += [
                f"{slide.candidate_id}: there is no {name!r} in this project"
                for name in _CALL.findall(text)
                if name not in symbols
            ]
    return faults
