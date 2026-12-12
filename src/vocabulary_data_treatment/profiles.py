from vocabulary_data_treatment.english import ENGLISH
from vocabulary_data_treatment.portuguese import PORTUGUESE
from vocabulary_data_treatment.profile import LanguageProfile
from vocabulary_data_treatment.spanish import SPANISH

PROFILES: dict[str, LanguageProfile] = {
    profile.tag: profile for profile in (ENGLISH, SPANISH, PORTUGUESE)
}


def get_profile(tag: str) -> LanguageProfile:
    return PROFILES[tag]
