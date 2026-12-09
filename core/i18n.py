"""Very small i18n layer: Kazakh (kk), Russian (ru), English (en)."""
from flask import session, has_request_context

LANGUAGES = {"kk": "Қазақша", "ru": "Русский", "en": "English"}
DEFAULT = "kk"


def get_lang():
    if has_request_context():
        lang = session.get("lang")
        if lang in LANGUAGES:
            return lang
    return DEFAULT


def t(key, **kwargs):
    from .translations import STRINGS
    entry = STRINGS.get(key)
    if entry is None:
        text = key
    else:
        lang = get_lang()
        text = entry.get(lang) or entry.get("en") or key
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            pass
    return text


def tr(value):
    """Pick the current language from a {'en':..,'kk':..,'ru':..} dict (or return a plain string)."""
    if isinstance(value, dict):
        lang = get_lang()
        return value.get(lang) or value.get("en") or next(iter(value.values()), "")
    return value
