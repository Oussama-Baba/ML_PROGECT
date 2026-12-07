"""Very small translation layer. English text is the key; FR holds the French version."""
from .i18n_fr import FR

LANGUAGES = {"en": "English", "fr": "Français"}


def translate(text, lang="en", **kwargs):
    if text is None:
        return ""
    out = FR.get(text, text) if lang == "fr" else text
    return out.format(**kwargs) if kwargs else out
