import random


class MatchService:
    def __init__(self, entities, relations, relation_key):
        self.entities = entities
        self.relations = relations
        self.relation_key = relation_key

        # фильтруем только тех, у кого есть нужное отношение
        self.sequence = [
            entity for entity, rel in relations.items()
            if rel.get(relation_key) is not None
        ]

        # перемешиваем
        random.shuffle(self.sequence)

        self.index = 0  # текущая позиция

    def new_round(self, options_count=3):
        if self.index >= len(self.sequence):
            print("=== Последовательность завершена ===")
            return None

        entity = self.sequence[self.index]
        self.index += 1

        correct = self.relations[entity][self.relation_key]

        # собираем варианты
        all_options = list(self.entities.keys())
        wrong_options = [o for o in all_options if o != correct]
        wrong = random.sample(wrong_options, options_count - 1)

        options = wrong + [correct]
        random.shuffle(options)

        return {
            "entity": entity,
            "correct": correct,
            "options": options,
            "progress": f"{self.index}/{len(self.sequence)}"
        }

    def partner_of(self, related_id: str):
        """Entity linked to related_id via relation_key (e.g. honey → bear)."""
        for entity, rel in self.relations.items():
            if rel.get(self.relation_key) == related_id:
                return entity
        return None

    def reset(self):
        """Перезапуск последовательности"""
        random.shuffle(self.sequence)
        self.index = 0
