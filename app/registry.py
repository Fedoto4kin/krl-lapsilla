"""Entity types and relation → (subject, related) mapping."""

# entity type → JSON filename under assets/data/
ENTITY_FILES = {
    "animal": "entities_animals.json",
    "food": "entities_food.json",
    "home": "entities_home.json",
    "baby": "entities_baby.json",
}

# relation_key → (subject_type, related_type)
RELATION_MAP = {
    "eats": ("animal", "food"),
    "home": ("animal", "home"),
    "baby": ("animal", "baby"),
}
