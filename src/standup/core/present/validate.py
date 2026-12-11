"""The trust boundary: a plan that drifts from the selection, names what does not exist, or says
more than a slide may hold, is refused."""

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


# How much a slide may say. A whitespace-separated token counts as a word when it holds a letter or
# a digit, so `e.g.` and `src/auth.py` are one word each and a lone dash is not a word at all. The
# caps are a property of the slide rather than of the evidence behind it, which is why they are
# checked before grounding and for free slides too.
MAX_TITLE_WORDS = 12
MAX_BULLETS = 5
MAX_BULLET_WORDS = 15
MAX_SLIDE_WORDS = 60


def _words(text: str) -> int:
    return sum(1 for token in text.split() if any(character.isalnum() for character in token))


def _face(slide: Slide) -> list[str]:
    """What the audience reads on the slide: the outline's own words, not the speaker notes and not
    the canvas, which is composed rather than written."""
    return [
        slide.title,
        slide.subtitle,
        *slide.bullets,
        slide.secondary_title,
        *slide.secondary_bullets,
    ]


def _length_faults(slide: Slide) -> list[str]:
    """The slide rules, one fault per break: the title, the bullet list, one bullet, or the whole
    face saying too much. Secondary bullets ride in the face total, not under a cap of their own."""
    faults = []

    title = _words(slide.title)
    if title > MAX_TITLE_WORDS:
        faults.append(
            f"{slide.candidate_id}: the title is {title} words, at most {MAX_TITLE_WORDS}"
        )

    if len(slide.bullets) > MAX_BULLETS:
        faults.append(
            f"{slide.candidate_id}: there are {len(slide.bullets)} bullets, at most {MAX_BULLETS}"
        )
    for position, bullet in enumerate(slide.bullets, start=1):
        words = _words(bullet)
        if words > MAX_BULLET_WORDS:
            faults.append(
                f"{slide.candidate_id}: bullet {position} is {words} words, at most "
                f"{MAX_BULLET_WORDS}"
            )

    face = sum(_words(text) for text in _face(slide))
    if face > MAX_SLIDE_WORDS:
        faults.append(
            f"{slide.candidate_id}: the slide face is {face} words, at most {MAX_SLIDE_WORDS}"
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
    collide with a real candidate.

    The slide rules ride along with the grounding: they are about the shape of a slide, not about
    what backs it, so a free slide is held to them as well.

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
        faults += _length_faults(slide)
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
