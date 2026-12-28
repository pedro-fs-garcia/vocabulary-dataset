from typing import Literal

from pydantic import BaseModel, ConfigDict

PartOfSpeech = Literal[
    "NOUN",
    "VERB",
    "ADJ",
    "ADV",
    "NUM",
    "INTJ",
    "DET",
    "PRON",
    "ADP",
    "CCONJ",
    "SCONJ",
    "PROPN",
]

FeatureName = Literal[
    "Gender", "Number", "Person", "Tense", "Mood", "VerbForm", "Reflex"
]
FeatureValue = Literal[
    "Masc",
    "Fem",
    "Neut",
    "Sing",
    "Plur",
    "1",
    "2",
    "3",
    "Pres",
    "Past",
    "Imp",
    "Fut",
    "Ind",
    "Sub",
    "Cnd",
    "Inf",
    "Fin",
    "Part",
    "Ger",
    "Yes",
    "No",
]

KAIKKI_PERSON_TAGS: dict[str, FeatureValue] = {
    "first-person": "1",
    "second-person": "2",
    "third-person": "3",
}
KAIKKI_NUMBER_TAGS: dict[str, FeatureValue] = {"singular": "Sing", "plural": "Plur"}
KAIKKI_MOOD_TAGS: dict[str, FeatureValue] = {
    "indicative": "Ind",
    "subjunctive": "Sub",
    "imperative": "Imp",
    "conditional": "Cnd",
}


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    features: dict[FeatureName, FeatureValue]
    variety_tags: list[str]


class Relations(BaseModel):
    model_config = ConfigDict(extra="forbid")

    synonyms: list[str] = []
    antonyms: list[str] = []
    hypernyms: list[str] = []
    hyponyms: list[str] = []
    meronyms: list[str] = []
    derived: list[str] = []
    compounds: list[str] = []
    related: list[str] = []
    idioms: list[str] = []
    proverbs: list[str] = []


class Pronunciation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ipa: str | None
    x_sampa: str | None
    variety_tags: list[str]
    regions: list[str]


class Sense(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_gloss: str
    presentation_text: str
    features: dict[FeatureName, FeatureValue]
    variety_tags: list[str]
    examples: list[str]
    topics: list[str]
    categories: list[str]
    relations: Relations


class LexicalEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language_tag: str
    lemma: str
    part_of_speech: PartOfSpeech
    forms: list[Form]
    senses: list[Sense]
    pronunciations: list[Pronunciation]
    syllables: list[list[str]]
    relations: Relations


class LexicalEntryRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lexical_entry: LexicalEntry


class SenseReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lemma: str
    part_of_speech: PartOfSpeech
    source_gloss: str


class SenseSynonym(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language_tag: str
    sense_a: SenseReference
    sense_b: SenseReference


class SenseSynonymRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sense_synonym: SenseSynonym


class TranslationSenseReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language_tag: str
    lemma: str
    part_of_speech: PartOfSpeech
    source_gloss: str


class SenseTranslation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sense_a: TranslationSenseReference
    sense_b: TranslationSenseReference


class SenseTranslationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sense_translation: SenseTranslation


class Frequency(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language_tag: str
    lemma: str
    part_of_speech: PartOfSpeech
    count: int
    rank: int
    share: float


class FrequencyRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    frequency: Frequency


class SentenceOrigin(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset: Literal["tatoeba"]
    id: int


class SentenceTranslation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language_tag: str
    text: str
    author: str | None


class LexicalEntryInSentence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lemma: str
    part_of_speech: PartOfSpeech
    form: str
    start: int
    end: int
    source_gloss: str | None


class Sentence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language_tag: str
    origin: SentenceOrigin
    text: str
    author: str | None
    translations: list[SentenceTranslation]
    lexical_entries: list[LexicalEntryInSentence]


class SentenceRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sentence: Sentence


SenseSynonyms = list[SenseSynonymRecord]
SenseTranslations = list[SenseTranslationRecord]

OMW_PART_OF_SPEECH_TO_UD: dict[str, PartOfSpeech] = {
    "n": "NOUN",
    "v": "VERB",
    "a": "ADJ",
    "s": "ADJ",
    "r": "ADV",
}
