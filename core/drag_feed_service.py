import random

# Unlike MatchGameScreen: after a correct drop play praise only, not the option word.
VOICE_CORRECT_OPTION_WORD = False

# related (food/home/baby) onto animal — eats/baby default
DIRECTION_RELATED_ONTO_SUBJECT = "related_onto_subject"
# animal onto related — home 3-к-3: 2 animals top, 3 homes bottom
DIRECTION_SUBJECT_ONTO_RELATED = "subject_onto_related"


def correct_drop_audio_steps(*, voice_option_word: bool = VOICE_CORRECT_OPTION_WORD):
    """Ordered audio steps after a correct park (testable UX contract)."""
    steps = ["praise"]
    if voice_option_word:
        steps.append("option_word")
    return tuple(steps)


class DragFeedService:
    """Rounds for drag-feed. Mapping is always target_id → expected piece_id."""

    def __init__(
        self,
        subject_entities,
        related_entities,
        relations,
        relation_key,
        hides=None,
    ):
        self.subject_entities = subject_entities
        self.related_entities = related_entities
        self.relations = relations
        self.relation_key = relation_key
        self._hide_related = {}
        self._option_pool = dict(related_entities)

        self.sequence = [
            entity
            for entity, rel in relations.items()
            if rel.get(relation_key) is not None
            and entity in subject_entities
            and rel.get(relation_key) in related_entities
        ]
        self._load_hides(hides or [])
        self._deck = []
        self._rounds_done = 0
        self._total_rounds = max(1, len(self.sequence) // 2)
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

    def reset(self):
        self._deck = list(self.sequence)
        random.shuffle(self._deck)
        self._rounds_done = 0
        self._total_rounds = max(1, len(self.sequence) // 2)

    def filter_voiced(self, has_subject, has_related):
        """Keep animals whose own pair is voiced; shrink food pool to voiced."""
        self.sequence = [
            entity
            for entity in self.sequence
            if has_subject(entity)
            and has_related(self.relations[entity][self.relation_key])
        ]
        self._option_pool = {
            k: v for k, v in self._option_pool.items() if has_related(k)
        }
        self.reset()

    def _related_of(self, animal):
        return self.relations[animal][self.relation_key]

    def _conflicts_with_picked(self, animal, picked):
        """Shared related or a hide that makes another target's answer look true."""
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

    def _take_compatible_targets(self, count):
        """Pop ``count`` animals whose corrects do not clash (shared id or hide)."""
        if len(self.sequence) < count:
            return None

        # Reshuffle retries cover unlucky greedy order (first pick blocks the rest).
        for _ in range(max(1, len(self.sequence))):
            if len(self._deck) < count:
                self._deck = list(self.sequence)
                random.shuffle(self._deck)

            picked = []
            skipped = []
            while self._deck and len(picked) < count:
                animal = self._deck.pop()
                if self._conflicts_with_picked(animal, picked):
                    skipped.append(animal)
                else:
                    picked.append(animal)

            if len(picked) == count:
                self._deck.extend(skipped)
                return picked

            self._deck.extend(skipped)
            self._deck.extend(picked)
            random.shuffle(self._deck)

        return None

    def new_round(
        self,
        targets_count=2,
        draggables_count=3,
        direction=DIRECTION_RELATED_ONTO_SUBJECT,
    ):
        if targets_count < 1 or draggables_count < 1:
            raise ValueError("targets_count and draggables_count must be >= 1")
        if direction == DIRECTION_RELATED_ONTO_SUBJECT:
            if draggables_count < targets_count:
                raise ValueError(
                    "related_onto_subject: draggables_count must be >= targets_count "
                    f"(got {draggables_count} < {targets_count})"
                )
            animal_count = targets_count
        elif direction == DIRECTION_SUBJECT_ONTO_RELATED:
            if targets_count < draggables_count:
                raise ValueError(
                    "subject_onto_related: targets_count must be >= draggables_count "
                    f"(got {targets_count} < {draggables_count})"
                )
            animal_count = draggables_count
        else:
            raise ValueError(f"unknown drag direction: {direction!r}")

        if len(self.sequence) < animal_count:
            return None
        if self._rounds_done >= self._total_rounds:
            return None

        animals = self._take_compatible_targets(animal_count)
        if animals is None:
            return None

        if direction == DIRECTION_RELATED_ONTO_SUBJECT:
            round_data = self._round_related_onto_subject(
                animals, targets_count, draggables_count
            )
        else:
            round_data = self._round_subject_onto_related(
                animals, targets_count, draggables_count
            )
        if round_data is None:
            self._deck.extend(animals)
            return None

        self._rounds_done += 1
        round_data["progress"] = f"{self._rounds_done}/{self._total_rounds}"
        return round_data

    def _distractor_related(self, animals, need):
        correct = {self._related_of(a) for a in animals}
        blocked = set(correct)
        for animal in animals:
            blocked.update(self._hide_related.get(animal, ()))
        pool = [rid for rid in self._option_pool if rid not in blocked]
        if len(pool) < need:
            return None
        return random.sample(pool, need) if need else []

    def _round_related_onto_subject(self, animals, targets_count, draggables_count):
        """Drop related onto animals: targets=animals, foods=related+distractors."""
        del targets_count  # animals already sized to targets_count
        mapping = {animal: self._related_of(animal) for animal in animals}
        correct = list(mapping.values())
        need = draggables_count - len(animals)
        distractors = self._distractor_related(animals, need)
        if distractors is None:
            return None
        foods = correct + distractors
        random.shuffle(foods)
        return {
            "targets": list(animals),
            "foods": foods,
            "mapping": mapping,
        }

    def _round_subject_onto_related(self, animals, targets_count, draggables_count):
        """Drop animals onto related: targets=homes+distractors, foods=animals."""
        del draggables_count  # animals already sized to draggables_count
        mapping = {
            self._related_of(animal): animal for animal in animals
        }  # target home → animal piece
        correct_homes = list(mapping.keys())
        need = targets_count - len(animals)
        distractors = self._distractor_related(animals, need)
        if distractors is None:
            return None
        targets = correct_homes + distractors
        random.shuffle(targets)
        foods = list(animals)
        random.shuffle(foods)
        return {
            "targets": targets,
            "foods": foods,
            "mapping": mapping,
        }
