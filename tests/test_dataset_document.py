import json
import re

from vocabulary_dataset import PROJECT_ROOT
from vocabulary_dataset.schemas import (
    FrequencyRecord,
    LexicalEntryRecord,
    SenseSynonymRecord,
    SenseTranslationRecord,
    SentenceRecord,
)

RECORD_TYPE_BY_KEY = {
    "lexical_entry": LexicalEntryRecord,
    "sense_synonym": SenseSynonymRecord,
    "sense_translation": SenseTranslationRecord,
    "frequency": FrequencyRecord,
    "sentence": SentenceRecord,
}


def test_the_dataset_document_has_one_valid_example_of_each_record() -> None:
    text = (PROJECT_ROOT / "docs" / "dataset.md").read_text(encoding="utf-8")
    example_records = [
        json.loads(block)
        for block in re.findall(r"```json\n(.*?)\n```", text, re.DOTALL)
    ]

    assert sorted(key for record in example_records for key in record) == sorted(
        RECORD_TYPE_BY_KEY
    )
    for record in example_records:
        (key,) = record
        assert RECORD_TYPE_BY_KEY[key].model_validate(record).model_dump() == record
