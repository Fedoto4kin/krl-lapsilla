
class ExploreService:
    def __init__(self, entities, relations, relation_key, related_entities):
        self.entities = entities
        self.relations = relations
        self.relation_key = relation_key
        self.related_entities = related_entities

    def get_pairs(self):
        pairs = []
        for key, data in self.entities.items():
            relation = self.relations.get(key, {})
            related_key = relation.get(self.relation_key)
            if not related_key:
                continue
            related_data = self.related_entities.get(related_key)
            if not related_data:
                continue
            pairs.append({
                "key": key,
                "data": data,
                "related_key": related_key,
                "related_data": related_data
            })
        return pairs
