import random


class MatchService:
    def __init__(
        self,
        subject_entities,
        related_entities,
        relations,
        relation_key,
        direction="forward",
        alternatives=None,
    ):
        self.subject_entities = subject_entities
        self.related_entities = related_entities
        self.relations = relations
        self.relation_key = relation_key
        self.direction = direction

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
            # Pool stays the whole subject type. Extra true answers
            # (hen for a coop) are listed in `alternatives`, not hidden.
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

        self.alternatives = self._normalize_alternatives(alternatives)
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

        all_options = list(self._option_pool.keys())
        wrong_options = [o for o in all_options if o != correct]
        sample_n = min(options_count - 1, len(wrong_options))
        wrong = random.sample(wrong_options, sample_n)

        options = wrong + [correct]
        random.shuffle(options)

        return {
            "entity": entity,
            "correct": correct,
            "accepted": self.accepted_ids(entity, correct),
            "options": options,
            "progress": f"{self.index}/{len(self.sequence)}",
        }

    def accepted_ids(self, question_id: str, correct: str):
        """Canonical answer plus manifest alternatives still in the pool."""
        accepted = [correct]
        for alt in self.alternatives.get(question_id, []):
            if alt != correct and alt in self._option_pool and alt not in accepted:
                accepted.append(alt)
        return accepted

    def _normalize_alternatives(self, alternatives):
        if not alternatives:
            return {}
        if not isinstance(alternatives, dict):
            raise ValueError(
                "alternatives must be an object of question id → [option ids]"
            )
        questions = set(self.sequence)
        cleaned = {}
        for question_id, extra in alternatives.items():
            if not isinstance(extra, list) or not all(
                isinstance(item, str) for item in extra
            ):
                raise ValueError(
                    f"alternatives[{question_id!r}] must be a list of ids"
                )
            if question_id not in questions:
                raise ValueError(
                    f"alternatives key {question_id!r} is not a question "
                    f"for relation {self.relation_key!r}"
                )
            ids = []
            for eid in extra:
                if eid not in self._option_pool:
                    raise ValueError(
                        f"alternative {eid!r} for {question_id!r} "
                        f"is not in the option pool"
                    )
                if eid not in ids:
                    ids.append(eid)
            cleaned[question_id] = ids
        return cleaned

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
