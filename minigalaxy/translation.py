import logging
import os
import gettext
import locale
from minigalaxy.config import Config
from minigalaxy.paths import LOCALE_DIR

TRANSLATION_DOMAIN = "minigalaxy"
_system_language_preference = os.environ.get("LANGUAGE")
_language_override_active = False


def set_message_locale(language: str) -> None:
    """Set only the application's language, leaving the other locale categories alone."""
    global _language_override_active
    locale.setlocale(locale.LC_MESSAGES, (language, "UTF-8") if language else "")

    # Native GNU gettext gives LANGUAGE priority over LC_MESSAGES. Suppress
    # it only while honoring an explicit app preference and restore it on
    # return to System default. Never discard LANG: it is needed to resolve
    # the system locale again. Keep Python's environment mapping unchanged.
    if language and _system_language_preference and not _language_override_active:
        os.unsetenv("LANGUAGE")
        _language_override_active = True
    elif not language and _language_override_active:
        os.putenv("LANGUAGE", _system_language_preference)
        _language_override_active = False


def initialize_message_locale(language: str) -> bool:
    """Apply the preferred message locale, falling back to the system if unavailable."""
    try:
        set_message_locale(language)
        return True
    except locale.Error:
        if language:
            logging.warning("Unsupported configured language, using the system default", exc_info=1)
            initialize_message_locale("")
            return False
        logging.warning("Unsupported message locale, continuing with the default translation", exc_info=1)
        return False


def update_program_locale(config: Config, language: str) -> None:
    """Validate and save the language, keeping System default empty.

    The Python gettext catalog is loaded at startup, so changing the entire
    UI language still requires restarting Minigalaxy.
    """
    set_message_locale(language)
    config.locale = language


try:
    locale.setlocale(locale.LC_ALL, '')
except locale.Error:
    # An unavailable date/time or number locale should not prevent a valid
    # message locale from selecting the UI language.
    logging.warning("Could not initialize all locale categories, trying messages only", exc_info=1)
    initialize_message_locale("")

try:
    locale.bindtextdomain(TRANSLATION_DOMAIN, LOCALE_DIR)
except AttributeError:
    logging.error("Couldn't run locale.bindtextdomain. Translations might not work correctly.", exc_info=1)

try:
    locale.textdomain(TRANSLATION_DOMAIN)
except AttributeError:
    logging.error("Couldn't run locale.textdomain. Translations might not work correctly.", exc_info=1)

gettext.bindtextdomain(TRANSLATION_DOMAIN, LOCALE_DIR)
gettext.textdomain(TRANSLATION_DOMAIN)

current_locale = Config().locale
languages = None
if current_locale and initialize_message_locale(current_locale):
    languages = [current_locale]

# With System default, gettext resolves LANGUAGE, LC_ALL, LC_MESSAGES and LANG
# rather than using LC_CTYPE (which controls character handling, not messages).
logging.debug("Loading locale files from %s", LOCALE_DIR)
lang = gettext.translation(TRANSLATION_DOMAIN, LOCALE_DIR, languages=languages, fallback=True)
_ = lang.gettext
