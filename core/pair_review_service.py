"""Finale of a section: rebuild every canonical pair and hear both words.

Three modes share this deck and the audio contract. The screen decides
which gesture the child uses:

- ``assemble`` (food): drag each food onto its animal.
- ``settle`` (home): drag the animal into its dwelling. No house is preselected.
- ``memory`` (baby): cards start face down; audio follows click order.

Assemble/settle: a correct join is subject then related, no praise between.
Memory match: the second card, then the first again. A wrong join is only
the soft phrase — never the two entity words.
When the page is full, one confirmation from the match praise pool plays,
the same clip as a correct choice in the three-option match, and only then
does the screen turn.
"""

import random

from core.phrases import PRAISE_PHRASES

# Same pool as match / drag (hyvin …, moločča). Tests import this name.
SUCCESS_PHRASES = PRAISE_PHRASES

MODE_ASSEMBLE = "assemble"
MODE_SETTLE = "settle"
MODE_MEMORY = "memory"
MODES = (MODE_ASSEMBLE, MODE_SETTLE, MODE_MEMORY)

# Home mode repeats the place name if nobody taps.
SETTLE_PROMPT_REPEAT_SEC = 3.0


def correct_join_audio_steps(animal_id, related_id):
    """Both words of the true pair, animal then related. No praise between."""
    return (("subject", animal_id), ("related", related_id))


def wrong_join_audio_steps():
    """Soft phrase only. A false pair must not be spoken."""
    return (("wrong_phrase", None),)


def page_done_audio_steps():
    """Page is complete: the match confirmation, then the screen turns."""
    return (("praise", None),)


def assemble_prompt_audio_steps():
    """Food finale does not announce a word before the child chooses."""
    return ()


def settle_prompt_audio_steps(related_id):
    """The dwelling calls: one related-side word, before the child answers."""
    return (("related", related_id),)


def memory_deck(animals, mapping):
    """One face-down card per side of each pair, in page order.

    The screen shuffles. ``animal`` on every card is the pair key.
    """
    cards = []
    for animal in animals:
        related = mapping[animal]
        cards.append({
            "animal": animal,
            "side": "subject",
            "entity_id": animal,
        })
        cards.append({
            "animal": animal,
            "side": "related",
            "entity_id": related,
        })
    return cards


def memory_first_open_audio_steps(card):
    """The first flipped card speaks only itself."""
    kind = "subject" if card["side"] == "subject" else "related"
    return ((kind, card["entity_id"]),)


def memory_faces_match(first, second):
    if not first or not second:
        return False
    if first["animal"] != second["animal"]:
        return False
    return first["side"] != second["side"]


def memory_second_flip_audio(first, second, mapping=None):
    """Click order, not relation order.

    First open already spoke ``first``. On a match: speak ``second`` (the
    card just opened), then ``first`` again. A mismatch is the soft phrase.
    """
    del mapping  # kept for call-site compatibility
    if not memory_faces_match(first, second):
        return wrong_join_audio_steps()
    kind_second = "subject" if second["side"] == "subject" else "related"
    kind_first = "subject" if first["side"] == "subject" else "related"
    return (
        (kind_second, second["entity_id"]),
        (kind_first, first["entity_id"]),
    )


def join_is_correct(mapping, animal_id, option_id):
    return mapping.get(animal_id) == option_id


def validate_finish_config(config, subject_type, related_type):
    """Fail fast on a finish JSON that is not a forward pair review."""
    if not isinstance(config, dict):
        raise ValueError("finish config must be an object")
    mode = config.get("mode")
    if mode not in MODES:
        raise ValueError(
            f"finish mode must be one of {MODES}, got {mode!r}"
        )
    if config.get("entity_type") != subject_type or config.get("option_type") != related_type:
        raise ValueError(
            "finish game keeps the section direction: "
            f"entity_type {subject_type!r}, option_type {related_type!r}, "
            f"got {config.get('entity_type')!r} / {config.get('option_type')!r}"
        )
    batch = config.get("batch_size", 3)
    if not isinstance(batch, int) or isinstance(batch, bool) or batch < 1:
        raise ValueError(f"batch_size must be an integer >= 1, got {batch!r}")
    return mode


class PairReviewService:
    """Shuffled canonical pairs, dealt in full batches only.

    Each page has exactly ``batch_size`` animals (or is dropped). A random
    leftover shorter than ``batch_size`` is cut off, not carried forward.
    Hide pairs from ``match_hide.json`` keep two animals off one page when
    one animal's canonical related id would also read as true for the other.
    """

    def __init__(
        self,
        subject_entities,
        related_entities,
        relations,
        relation_key,
        batch_size=3,
        hides=None,
    ):
        if batch_size < 1:
            raise ValueError("batch_size must be >= 1")
        self.subject_entities = subject_entities
        self.related_entities = related_entities
        self.relations = relations
        self.relation_key = relation_key
        self.batch_size = batch_size
        self._hide_related = {}
        self.sequence = [
            entity
            for entity, rel in relations.items()
            if rel.get(relation_key) is not None
            and entity in subject_entities
            and rel.get(relation_key) in related_entities
        ]
        self._load_hides(hides or [])
        self._deck = []
        self._pages = None
        self._rounds_done = 0
        self.reset()

    def _load_hides(self, hides):
        if not isinstance(hides, list):
            raise ValueError(
                f"hides for {self.relation_key!r} must be a list of [animal, related]"
            )
        seen = set()
        for pair in hides:
            if (
                not isinstance(pair, (list, tuple))
                or len(pair) != 2
                or not all(isinstance(item, str) for item in pair)
            ):
                raise ValueError(
                    f"hide pair must be [animal, related], got {pair!r}"
                )
            animal, related = pair
            if (animal, related) in seen:
                continue
            seen.add((animal, related))
            if animal not in self.subject_entities:
                continue
            if related not in self.related_entities:
                continue
            canonical = (self.relations.get(animal) or {}).get(self.relation_key)
            if related == canonical:
                raise ValueError(
                    f"hide pair [{animal!r}, {related!r}] "
                    f"is the canonical {self.relation_key!r} pair"
                )
            self._hide_related.setdefault(animal, set()).add(related)

    @property
    def rounds_done(self):
        return self._rounds_done

    def reset(self):
        self._deck = list(self.sequence)
        random.shuffle(self._deck)
        self._pages = None
        self._rounds_done = 0

    def filter_voiced(self, has_subject, has_related):
        """Keep pairs whose both sides have a clip. Same rule as match."""
        self.sequence = [
            entity
            for entity in self.sequence
            if has_subject(entity)
            and has_related(self.relations[entity][self.relation_key])
        ]
        self.reset()

    def _related_of(self, animal):
        return self.relations[animal][self.relation_key]

    def _conflicts_with_picked(self, animal, picked):
        """Shared related or a hide that makes another pair look true."""
        related = self._related_of(animal)
        animal_hide = self._hide_related.get(animal, ())
        for other in picked:
            other_related = self._related_of(other)
            if related == other_related:
                return True
            if related in self._hide_related.get(other, ()):
                return True
            if other_related in animal_hide:
                return True
        return False

    def _take_compatible_from(self, deck, size):
        """Deal ``size`` animals whose canonical pairs do not clash.

        A shared related id cannot sit on one page: the child could not
        tell the two slots apart. A hide clash is the same problem: hen
        would also accept grain sitting next to mouse. Reshuffle retries
        cover an unlucky greedy order. Animals that do not fit stay for
        a later page.
        """
        if len(deck) < size:
            return None, deck
        for _ in range(max(1, len(deck))):
            random.shuffle(deck)
            picked = []
            skipped = []
            for animal in deck:
                if len(picked) < size and not self._conflicts_with_picked(
                    animal, picked
                ):
                    picked.append(animal)
                else:
                    skipped.append(animal)
            if len(picked) == size:
                return picked, skipped
            deck = picked + skipped
        return None, deck

    def _build_pages(self):
        deck = list(self._deck)
        pages = []
        while len(deck) >= self.batch_size:
            page, deck = self._take_compatible_from(deck, self.batch_size)
            if not page:
                break
            pages.append(page)
        self._pages = pages

    def new_round(self, batch_size=None):
        if batch_size is not None:
            if not isinstance(batch_size, int) or isinstance(batch_size, bool) or batch_size < 1:
                raise ValueError("batch_size must be an integer >= 1")
            if self._pages is None:
                self.batch_size = batch_size
        if self._pages is None:
            self._build_pages()
        if self._rounds_done >= len(self._pages):
            return None

        animals = self._pages[self._rounds_done]
        mapping = {animal: self._related_of(animal) for animal in animals}
        options = list(mapping.values())
        random.shuffle(options)

        self._rounds_done += 1
        return {
            "animals": animals,
            "options": options,
            "mapping": mapping,
            "progress": f"{self._rounds_done}/{len(self._pages)}",
        }
