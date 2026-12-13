import random


class MatchService:
    def __init__(
        self,
        subject_entities,
        related_entities,
        relations,
        relation_key,
        direction="forward",
        hides=None,
    ):
        self.subject_entities = subject_entities
        self.related_entities = related_entities
        self.relations = relations
        self.relation_key = relation_key
        self.direction = direction
        self._hide_related = {}
        self._hide_animals = {}

        if direction == "forward":
            # Question = subject (animal); answer = related (food)
            self.sequence = [
                entity
                for entity, rel in relations.items()
                if rel.get(relation_key) is not None
                and entity in subject_entities
                and rel.get(relation_key) in related_entities
            ]
            self._option_pool = related_entities
        elif direction == "reverse":
            # Question = related (home); answer = subject (animal).
            seen = set()
            self.sequence = []
            for entity, rel in relations.items():
                related_id = rel.get(relation_key)
                if (
                    related_id is not None
                    and related_id not in seen
                    and related_id in related_entities
                    and entity in subject_entities
                ):
                    seen.add(related_id)
                    self.sequence.append(related_id)
            self._option_pool = subject_entities
        else:
            raise ValueError(f"Unknown direction: {direction!r}")

        self._load_hides(hides or [])
        random.shuffle(self.sequence)
        self.index = 0

    def new_round(self, options_count=3):
        if self.index >= len(self.sequence):
            return None

        entity = self.sequence[self.index]
        self.index += 1

        if self.direction == "forward":
            correct = self.relations[entity][self.relation_key]
        else:
            correct = self.partner_of(entity)

        hidden = self._hidden_options(entity)
        all_options = list(self._option_pool.keys())
        wrong_options = [
            o for o in all_options if o != correct and o not in hidden
        ]
        sample_n = min(options_count - 1, len(wrong_options))
        wrong = random.sample(wrong_options, sample_n)

        options = wrong + [correct]
        random.shuffle(options)

        return {
            "entity": entity,
            "correct": correct,
            "options": options,
            "progress": f"{self.index}/{len(self.sequence)}",
        }

    def _hidden_options(self, question_id: str):
        """Distractors that would also read as a true answer.

        Each hide pair is [animal, related] and applies both ways:
        the animal's round drops that related id, and the related id's
        round drops that animal.
        """
        if self.direction == "forward":
            return set(self._hide_related.get(question_id, ()))
        return {
            animal
            for animal in self._hide_animals.get(question_id, ())
            if animal in self._option_pool
        }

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
                raise ValueError(
                    f"hide animal {animal!r} is not a subject "
                    f"for {self.relation_key!r}"
                )
            if related not in self.related_entities:
                raise ValueError(
                    f"hide id {related!r} for {animal!r} "
                    f"is not a {self.relation_key!r} entity"
                )
            canonical = (self.relations.get(animal) or {}).get(self.relation_key)
            if related == canonical:
                raise ValueError(
                    f"hide pair [{animal!r}, {related!r}] "
                    f"is the canonical {self.relation_key!r} pair"
                )
            self._hide_related.setdefault(animal, set()).add(related)
            self._hide_animals.setdefault(related, set()).add(animal)

    def partner_of(self, related_id: str):
        """Subject linked to related_id via relation_key (e.g. honey → bear)."""
        for entity, rel in self.relations.items():
            if rel.get(self.relation_key) == related_id:
                return entity
        return None

    def counterpart_for_wrong(self, chosen_option_id: str):
        """Other side of the chosen option's pair (wrong-answer reveal)."""
        if self.direction == "forward":
            # chosen is related (food) → reveal subject (animal)
            return self.partner_of(chosen_option_id)
        # chosen is subject (animal) → reveal related (food)
        rel = self.relations.get(chosen_option_id)
        if rel:
            return rel.get(self.relation_key)
        return None

    def filter_voiced(self, has_subject, has_related):
        """Keep only rounds where both sides of the pair have audio.

        has_subject / has_related: callable(entity_id) -> bool
        """
        if self.direction == "forward":
            self.sequence = [
                entity
                for entity in self.sequence
                if has_subject(entity)
                and has_related(self.relations[entity][self.relation_key])
            ]
            self._option_pool = {
                k: v for k, v in self._option_pool.items() if has_related(k)
            }
        else:
            kept = []
            for related_id in self.sequence:
                partner = self.partner_of(related_id)
                if (
                    partner
                    and has_related(related_id)
                    and has_subject(partner)
                ):
                    kept.append(related_id)
            self.sequence = kept
            self._option_pool = {
                k: v for k, v in self._option_pool.items() if has_subject(k)
            }
        self.reset()

    def reset(self):
        random.shuffle(self.sequence)
        self.index = 0
