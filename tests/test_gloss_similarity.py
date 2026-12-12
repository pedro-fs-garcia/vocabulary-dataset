from vocabulary_data_treatment.similarity import gloss_similarity


def test_similar_texts_score_high() -> None:
    score = gloss_similarity(
        "a pass entitling the holder to admission to a show",
        "A pass entitling the holder to admission to an event.",
    )

    assert score > 0.6


def test_unrelated_texts_score_zero() -> None:
    assert gloss_similarity("a pass entitling the holder", "Figura de renombre") == 0


def test_case_accents_and_punctuation_are_ignored() -> None:
    assert gloss_similarity("Dinero, bienes", "dínero bienes.") == 1
