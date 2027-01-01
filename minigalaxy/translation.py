"""
This module configures language settings used in Minigalaxy to get a localized UI. It uses 2 slightly different systems:

1. GTK relies on the default `locale` and `gettext` modules for strings placed in `*.ui` template files.
2. Translations done in the code depend on class-based gettext via `gettext.translation()`.

Both must be set up correctly for Minigalaxy to be able to follow the system settings AND use its own override config.

At load time, the module initially sets `C` as default for better compatibility with tests.
Advanced configuration for the UI must explicitely be triggered by calling `init_translation`.
"""


import gettext
import locale
import logging
import os
import re

from minigalaxy.paths import LOCALE_DIR


TRANSLATION_DOMAIN = "minigalaxy"

gettext.bindtextdomain(TRANSLATION_DOMAIN, LOCALE_DIR)
gettext.textdomain(TRANSLATION_DOMAIN)

try:
    locale.bindtextdomain(TRANSLATION_DOMAIN, LOCALE_DIR)
    locale.textdomain(TRANSLATION_DOMAIN)
except AttributeError:
    logging.error("Couldn't fully set up textdomain for locale. Translations might not work correctly.", exc_info=1)

# set up _ with 'C' as initial default
locale.setlocale(locale.LC_ALL, 'C')
_ = gettext.translation(TRANSLATION_DOMAIN, LOCALE_DIR, languages=['C'], fallback=True).gettext


def init_translation(mg_locale_override='') -> bool:
    """This function configures the language used by Minigalaxy. Without any arguments, it follows the system setting.
    If the system default shall be overridden, callers of this function must pass in the desired target locale.

    @param mg_locale_override: expects values in the form `xx` or `xx_XX`, encoding is set to `UTF-8` implicitely
    @return: False when updating `locale` fails
    """
    mg_locale_override = _map_en_locale(mg_locale_override)
    locale_success = _setup_locale(mg_locale_override)
    _setup_gettext(mg_locale_override, use_setlocale=locale_success)
    return locale_success


def _setup_locale(mg_locale_override='') -> bool:
    """Set up locale for GTK and OS-level messages:
    1. Inherit user settings
    2. If MG has a none-empty config, determine the correct full locale name and set it to `locale.LC_ALL`,
       then also place that value with `os.putenv` for `LANGUAGE` and `LC_ALL` to force it as high-prio for gettext.
       Because default gettext as used by GTK ignores the python locale module and only checks env variables.

    Regardless of whether 1 or 2 is the case, the final value of `LC_ALL` will be the effective value of `LC_MESSAGES`
    as resolved by `locale.setlocale(LC_MESSAGES)` (which handles env resolution correctly).
    This is done to circumvent some parts of strange python locale behavior where `LC_CTYPE` is checked.

    Note: This function only uses `putenv` and `unsetenv` to pass changes to gettext child processes.
    That is sufficient for GTK and it allows to keep `os.environ` intact (https://docs.python.org/3/library/os.html#os.putenv).

    @return: False in case of failure
    """

    success = True
    target_locale = ''

    if mg_locale_override:
        target_locale = (mg_locale_override, 'UTF-8')
        # make sure that the user's LANGUAGE value doesn't interfere with gettext because it takes prio over LC_ALL.
        # For `locale.setlocale`, it's at the end of the prio list instead
        os.unsetenv("LANGUAGE")
        os.unsetenv("LC_ALL")
    else:
        # follow system - restore any changes made previously
        for key in ["LANGUAGE", "LC_ALL"]:
            if key in os.environ:
                os.putenv(key, os.environ[key])
            else:
                os.unsetenv(key)

    try:
        logging.debug("Setting system locale to: '%s'", str(target_locale))
        # when passed a pair like ('de', 'UTF-8'), `setlocale` resolves this to the *true* locale name like 'de_DE.UTF-8'
        locale.setlocale(locale.LC_ALL, target_locale)
        effective_locale = _map_en_locale(locale.setlocale(locale.LC_MESSAGES))
        # Promote the effective value of `LC_MESSAGES` to `LANGUAGE` and `LC_ALL` as env for gettext
        # LANGUAGE has highest prio for messages, but only when there is LANG or LC_ALL for other categories
        os.putenv("LANGUAGE", effective_locale)
        os.putenv("LC_ALL", effective_locale)
    except locale.Error:
        logging.error("Unsupported locale '%s' detected, continuing without translation support",
                      target_locale, exc_info=1)
        success = False

    return success


def _setup_gettext(mg_locale_override='', use_setlocale=True):
    """This configures those parts of Minigalaxy which use 'gettext' in code to retrieve translations.
    It sets up a translation lookup chain with multiple variables, empty/invalid values are skipped:

    1. Minigalaxy `Config.locale` as per `mg_locale_override`
    2a. locale.LC_MESSAGES as retrieved from `locale.setlocale` IF `use_setlocale=True` is given
    2b. environment LANGUAGE, LC_ALL, LC_MESSAGES, LANG
    3. default fallback 'C' (english, automatically added)

    Duplicates will not be added to the list.
    """
    languages = []
    if mg_locale_override:
        languages.append(mg_locale_override + '.UTF-8')

    message_locale = locale.setlocale(locale.LC_MESSAGES)
    if use_setlocale and message_locale != 'C':
        # a valid locale was selected / set up: full translation support and no need to manually resolve further envs
        if message_locale not in languages:
            languages.append(message_locale)
    else:
        # try a partial translation by manually setting up some lookup vars
        for envvar in ('LANGUAGE', 'LC_ALL', 'LC_MESSAGES', 'LANG'):
            _add_env_if_defined(languages, envvar)

    logging.debug("Loading locale files from %s", LOCALE_DIR)
    logging.debug("Locale lookup order: %s", languages)

    global _
    lang = gettext.translation(TRANSLATION_DOMAIN, LOCALE_DIR, languages=languages, fallback=True)
    lang.install(names=['gettext', 'ngettext', 'pgettext', 'npgettext'])
    _ = lang.gettext


def _map_en_locale(raw_value):
    """MG/Python can't correctly recognize `en_US` for `gettext` because it is the default translation and there are
    no dedicated PO files for it.
    Therefore, all variants of `en(_..)?` provided by the user must be mapped to `C` instead. This function does that.
    """
    return re.sub("(?<!\\w)en(_..)?(?=.|:|$)", "C", raw_value)


def _add_env_if_defined(arr, env_name):
    if env_name not in os.environ:
        return

    var_value = _map_en_locale(os.environ[env_name])
    if var_value and var_value not in arr:
        # when reading from env's, default gettext splits values by ':' to handle LANGUAGE fallbacks
        # this doesn't work when a list of languages is passed manually, so simulate this here
        arr.extend(var_value.split(":"))
