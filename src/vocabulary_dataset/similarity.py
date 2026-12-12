import re
import unicodedata


def _words(text: str) -> set[str]:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    unaccented = "".join(c for c in decomposed if not unicodedata.combining(c))
    return {word for word in re.findall(r"\w+", unaccented) if len(word) > 2}


def gloss_similarity(definition: str, gloss: str) -> float:
    definition_words = _words(definition)
    gloss_words = _words(gloss)
    if not definition_words or not gloss_words:
        return 0.0
    shared = len(definition_words & gloss_words)
    return 2 * shared / (len(definition_words) + len(gloss_words))
