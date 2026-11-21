"""Finale of a section: rebuild every canonical pair and hear both words.

Three modes share this deck and the audio contract. The screen decides
which gesture the child uses:

- ``assemble`` (food): drag each food onto its animal.
- ``settle`` (home): drag the animal into its dwelling. No house is preselected.
- ``memory`` (baby): cards start face down; a true family is voiced in order.

A correct join is always subject then related, with no praise between the
two clips. A wrong join is only the soft phrase — never the two entity words.
When the page is full, one success phrase plays, then ``moločča``, and only
then does the screen turn.
"""

import random

MODE_ASSEMBLE = "assemble"
MODE_SETTLE = "settle"
MODE_MEMORY = "memory"
MODES = (MODE_ASSEMBLE, MODE_SETTLE, MODE_MEMORY)

# Home mode repeats the place name if nobody taps.
SETTLE_PROMPT_REPEAT_SEC = 3.0

# Same pool as match / drag. ``moločča`` is not in it: it closes a full page.
SUCCESS_PHRASES = ("hyvin", "ka", "da", "verno", "oigie", "toži")
PAGE_DONE_PHRASE = "molocca"


def correct_join_audio_steps(animal_id, related_id):
    """Both words of the true pair, animal then related. No praise between."""
    return (("subject", animal_id), ("related", related_id))


def wrong_join_audio_steps():
    """Soft phrase only. A false pair must not be spoken."""
    return (("wrong_phrase", None),)


def page_done_audio_steps():
    """Page is complete: one success phrase, then moločča, before the turn."""
    return (("praise", None), ("phrase", PAGE_DONE_PHRASE))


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


def memory_second_flip_audio(first, second, mapping):
    """True family: animal then baby, even if the baby was opened first.

    A mismatch is the soft phrase only.
    """
    if not memory_faces_match(first, second):
        return wrong_join_audio_steps()
    animal = first["animal"]
    return correct_join_audio_steps(animal, mapping[animal])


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
    """Shuffled canonical pairs, dealt in batches, each pair once.

    A last page shorter than ``batch_size`` is carried onto the earliest
    earlier page that does not already use that related id. The child does
    not finish on a stub of one or two choices.
    """

    def __init__(
        self,
        subject_entities,
        related_entities,
        relations,
        relation_key,
        batch_size=3,
    ):
        if batch_size < 1:
            raise ValueError("batch_size must be >= 1")
        self.subject_entities = subject_entities
        self.related_entities = related_entities
        self.relations = relations
        self.relation_key = relation_key
        self.batch_size = batch_size
        self.sequence = [
            entity
            for entity, rel in relations.items()
            if rel.get(relation_key) is not None
            and entity in subject_entities
            and rel.get(relation_key) in related_entities
        ]
        self._deck = []
        self._pages = None
        self._rounds_done = 0
        self.reset()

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

    def _take_unique_from(self, deck, size):
        """Pop up to ``size`` animals whose related ids differ.

        A shared related id cannot sit on one page: the child could not
        tell the two slots apart. Skipped animals go back on the deck.
        """
        need = min(size, len(deck))
        if need < 1:
            return None, deck
        picked = []
        used = set()
        skipped = []
        while deck and len(picked) < need:
            animal = deck.pop()
            related = self._related_of(animal)
            if related in used:
                skipped.append(animal)
                continue
            used.add(related)
            picked.append(animal)
        if skipped:
            deck.extend(skipped)
        if not picked:
            return None, deck
        return picked, deck

    def _carry_short_tail_forward(self, pages):
        """Move a short last page onto the earliest page that can take it."""
        if len(pages) < 2:
            return
        tail = pages[-1]
        if len(tail) >= self.batch_size:
            return
        still = []
        for animal in tail:
            related = self._related_of(animal)
            placed = False
            for page in pages[:-1]:
                used = {self._related_of(other) for other in page}
                if related not in used:
                    page.append(animal)
                    placed = True
                    break
            if not placed:
                still.append(animal)
        if still:
            pages[-1] = still
        else:
            pages.pop()

    def _build_pages(self):
        deck = list(self._deck)
        pages = []
        while deck:
            page, deck = self._take_unique_from(deck, self.batch_size)
            if not page:
                break
            pages.append(page)
        self._carry_short_tail_forward(pages)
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
