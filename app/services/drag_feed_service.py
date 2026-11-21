import random

# Unlike MatchGameScreen: after a correct drop play praise only, not the option word.
VOICE_CORRECT_OPTION_WORD = False


def correct_drop_audio_steps(*, voice_option_word: bool = VOICE_CORRECT_OPTION_WORD):
    """Ordered audio steps after a correct park (testable UX contract)."""
    steps = ["praise"]
    if voice_option_word:
        steps.append("option_word")
    return tuple(steps)


class DragFeedService:
    """Rounds: N animal targets + M foods (corrects + distractors) for drag-feed."""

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

    def new_round(self, targets_count=2, draggables_count=3):
        if targets_count < 1:
            raise ValueError("targets_count must be >= 1")
        if draggables_count < targets_count:
            raise ValueError(
                "draggables_count must be >= targets_count "
                f"(got {draggables_count} < {targets_count})"
            )
        if len(self.sequence) < targets_count:
            return None
        if self._rounds_done >= self._total_rounds:
            return None

        if len(self._deck) < targets_count:
            self._deck = list(self.sequence)
            random.shuffle(self._deck)

        targets = [self._deck.pop() for _ in range(targets_count)]
        mapping = {
            animal: self.relations[animal][self.relation_key]
            for animal in targets
        }
        correct_foods = list(mapping.values())
        if len(set(correct_foods)) < targets_count:
            # Shared canonical food — put back and try other animals
            self._deck.extend(targets)
            random.shuffle(self._deck)
            if not getattr(self, "_retrying_shared", False):
                self._retrying_shared = True
                try:
                    return self.new_round(targets_count, draggables_count)
                finally:
                    self._retrying_shared = False
            return None

        blocked = set(correct_foods)
        for animal in targets:
            blocked.update(self._hide_related.get(animal, ()))

        distractor_pool = [
            fid for fid in self._option_pool if fid not in blocked
        ]
        need_distractors = draggables_count - targets_count
        if len(distractor_pool) < need_distractors:
            return None

        distractors = random.sample(distractor_pool, need_distractors)
        foods = correct_foods + distractors
        random.shuffle(foods)

        self._rounds_done += 1
        return {
            "targets": targets,
            "foods": foods,
            "mapping": mapping,
            "progress": f"{self._rounds_done}/{self._total_rounds}",
        }
