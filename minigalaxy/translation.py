import logging
import os
import gettext
import locale
from minigalaxy.config import Config
from minigalaxy.paths import LOCALE_DIR

TRANSLATION_DOMAIN = "minigalaxy"


def set_locale(preferred: str) -> None:
    """
    Set LC_ALL to the preferred language (such as "en_US") with UTF-8, falling back to the default one.
    A language whose locale isn't generated on the system is logged and skipped instead of raising locale.Error.
    """
    default = locale.getlocale()[0]
    for candidate in dict.fromkeys([preferred, default]):
        if not candidate:
            continue
        try:
            locale.setlocale(locale.LC_ALL, (candidate, 'UTF-8'))
            return
        except locale.Error:
            logging.warning("Locale %s.UTF-8 is not available on this system", candidate)


try:
    locale.setlocale(locale.LC_ALL, '')
except locale.Error:
    logging.error("Unsupported locale detected, continuing without translation support", exc_info=1)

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

# Make sure LANGUAGE and LANG are not set, or translations will not be loaded
os.unsetenv("LANGUAGE")
os.unsetenv("LANG")

current_locale = Config().locale
# getlocale() returns the locale set by setlocale(LC_ALL, '') earlier in this
# module, which read the environment before LANG/LANGUAGE were unset above.
default_locale = locale.getlocale()[0]
logging.debug("Init locales: default=%s, current=%s", default_locale, current_locale)
logging.debug("Loading locale files from %s", LOCALE_DIR)
if current_locale == '':
    if default_locale is None:
        lang = gettext.translation(TRANSLATION_DOMAIN, LOCALE_DIR, languages=['en'], fallback=True)
    else:
        lang = gettext.translation(TRANSLATION_DOMAIN, LOCALE_DIR, languages=[default_locale], fallback=True)
else:
    lang = gettext.translation(TRANSLATION_DOMAIN, LOCALE_DIR, languages=[current_locale], fallback=True)
_ = lang.gettext
