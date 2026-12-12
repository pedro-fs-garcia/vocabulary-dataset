from vocabulary_dataset.english import ENGLISH
from vocabulary_dataset.portuguese import PORTUGUESE
from vocabulary_dataset.profile import LanguageProfile
from vocabulary_dataset.spanish import SPANISH

PROFILES: dict[str, LanguageProfile] = {
    profile.tag: profile for profile in (ENGLISH, SPANISH, PORTUGUESE)
}


def get_profile(tag: str) -> LanguageProfile:
    return PROFILES[tag]
