import locale
import os
import runpy
import struct
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import MagicMock, call, patch


MODULE_PATH = Path(__file__).resolve().parent.parent / "minigalaxy" / "translation.py"
MESSAGE = "Example label"


def write_catalog(directory, language, translated):
    """Create a minimal GNU message catalog without needing installed system locales or msgfmt."""
    path = Path(directory) / language / "LC_MESSAGES" / "minigalaxy.mo"
    path.parent.mkdir(parents=True)
    original = MESSAGE.encode("ascii")
    translation = translated.encode("ascii")
    header = struct.pack("<7I", 0x950412de, 0, 1, 28, 36, 0, 0)
    indexes = struct.pack("<4I", len(original), 44, len(translation), 45 + len(original))
    path.write_bytes(header + indexes + original + b"\0" + translation + b"\0")


class TestTranslation(TestCase):

    def load_translation(self, configured="", language="", bad_system_locale=False,
                         bad_config_locale=False, bad_message_locale=False, env_overrides=None):
        """Exercise the actual startup module with isolated catalog data and a simulated mixed locale."""
        def setlocale(category, value):
            if bad_system_locale and category == locale.LC_ALL:
                raise locale.Error("unsupported date/time locale")
            if bad_config_locale and category == locale.LC_MESSAGES and isinstance(value, tuple):
                raise locale.Error("unsupported configured locale")
            if bad_message_locale and category == locale.LC_MESSAGES and value == "":
                raise locale.Error("unsupported system message locale")
            return "en_US.UTF-8"

        def getlocale(category=locale.LC_CTYPE):
            return ("de_DE" if category == locale.LC_CTYPE else "en_US", "UTF-8")

        with tempfile.TemporaryDirectory() as directory:
            write_catalog(directory, "en_US", "English marker")
            write_catalog(directory, "de_DE", "German marker")
            env = dict(os.environ)
            env.update({"LANG": "en_US.UTF-8", "LC_CTYPE": "de_DE.UTF-8", "LC_MESSAGES": "en_US.UTF-8",
                        "LC_ALL": "", "LANGUAGE": language})
            for key, value in (env_overrides or {}).items():
                if value is None:
                    env.pop(key, None)
                else:
                    env[key] = value
            with patch.dict(os.environ, env, clear=True), \
                    patch("locale.setlocale", side_effect=setlocale) as setlocale_mock, \
                    patch("locale.getlocale", side_effect=getlocale), \
                    patch("locale.bindtextdomain"), patch("locale.textdomain"), \
                    patch("gettext.bindtextdomain"), patch("gettext.textdomain"), \
                    patch("logging.warning"), patch("os.unsetenv") as unsetenv_mock, \
                    patch("minigalaxy.paths.LOCALE_DIR", directory), \
                    patch("minigalaxy.config.Config", return_value=MagicMock(locale=configured)):
                module = runpy.run_path(str(MODULE_PATH))
                return module["_"](MESSAGE), setlocale_mock.call_args_list, unsetenv_mock.call_args_list

    def test_default_uses_message_language_not_character_type(self):
        result, calls, unsets = self.load_translation()
        self.assertEqual("English marker", result)
        self.assertEqual([call(locale.LC_ALL, "")], calls)
        self.assertEqual([], unsets)

    def test_default_respects_gettext_language_preference(self):
        result, _, unsets = self.load_translation(language="de_DE")
        self.assertEqual("German marker", result)
        self.assertEqual([], unsets)

    def test_default_respects_lc_all_before_lc_messages(self):
        result, _, unsets = self.load_translation(env_overrides={"LC_ALL": "de_DE.UTF-8"})
        self.assertEqual("German marker", result)
        self.assertEqual([], unsets)

    def test_default_uses_lang_if_message_variables_are_missing(self):
        result, _, unsets = self.load_translation(env_overrides={"LC_ALL": None, "LC_MESSAGES": None, "LANGUAGE": None})
        self.assertEqual("English marker", result)
        self.assertEqual([], unsets)

    def test_missing_message_language_does_not_fall_back_to_character_type(self):
        result, _, unsets = self.load_translation(
            env_overrides={"LC_ALL": None, "LC_MESSAGES": None, "LANGUAGE": None, "LANG": None})
        self.assertEqual(MESSAGE, result)
        self.assertEqual([], unsets)

    def test_invalid_message_language_does_not_fall_back_to_character_type(self):
        result, _, unsets = self.load_translation(env_overrides={"LC_MESSAGES": "unavailable_LOCALE.UTF-8"})
        self.assertEqual(MESSAGE, result)
        self.assertEqual([], unsets)

    def test_explicit_locale_overrides_system_message_language(self):
        result, calls, unsets = self.load_translation(
            configured="de_DE", language="en_US", env_overrides={"LC_ALL": "en_US.UTF-8"})
        self.assertEqual("German marker", result)
        self.assertEqual([call(locale.LC_ALL, ""), call(locale.LC_MESSAGES, ("de_DE", "UTF-8"))], calls)
        self.assertEqual([call("LANGUAGE")], unsets)

    def test_invalid_other_locale_category_does_not_hide_messages(self):
        result, calls, _ = self.load_translation(bad_system_locale=True)
        self.assertEqual("English marker", result)
        self.assertEqual([call(locale.LC_ALL, ""), call(locale.LC_MESSAGES, "")], calls)

    def test_unavailable_system_message_locale_does_not_abort_python_translation(self):
        result, calls, unsets = self.load_translation(bad_system_locale=True, bad_message_locale=True)
        self.assertEqual("English marker", result)
        self.assertEqual([call(locale.LC_ALL, ""), call(locale.LC_MESSAGES, "")], calls)
        self.assertEqual([], unsets)

    def test_unavailable_config_locale_falls_back_to_system_messages(self):
        result, calls, unsets = self.load_translation(configured="de_DE", bad_config_locale=True)
        self.assertEqual("English marker", result)
        self.assertEqual([call(locale.LC_ALL, ""), call(locale.LC_MESSAGES, ("de_DE", "UTF-8")),
                          call(locale.LC_MESSAGES, "")], calls)
        self.assertEqual([], unsets)

    def test_saving_system_default_does_not_pin_a_language(self):
        from minigalaxy.translation import update_program_locale

        config = MagicMock(locale="de_DE")
        with patch("locale.setlocale") as setlocale_mock, \
                patch("minigalaxy.translation._system_language_preference", None), \
                patch("minigalaxy.translation._language_override_active", False):
            update_program_locale(config, "")
        self.assertEqual("", config.locale)
        setlocale_mock.assert_called_once_with(locale.LC_MESSAGES, "")

    def test_saving_explicit_language_changes_only_messages(self):
        from minigalaxy.translation import update_program_locale

        config = MagicMock(locale="")
        with patch("locale.setlocale") as setlocale_mock, \
                patch("minigalaxy.translation._system_language_preference", None), \
                patch("minigalaxy.translation._language_override_active", False):
            update_program_locale(config, "de_DE")
        self.assertEqual("de_DE", config.locale)
        setlocale_mock.assert_called_once_with(locale.LC_MESSAGES, ("de_DE", "UTF-8"))

    def test_saving_unavailable_language_does_not_change_config(self):
        from minigalaxy.translation import update_program_locale

        config = MagicMock(locale="")
        with patch("locale.setlocale", side_effect=locale.Error):
            with self.assertRaises(locale.Error):
                update_program_locale(config, "de_DE")
        self.assertEqual("", config.locale)

    def test_reset_restores_original_native_message_environment(self):
        # Direct putenv/unsetenv changes the C environment but leaves Python's
        # os.environ mapping unchanged. Simulate that distinction without
        # depending on a German locale being installed in the test runner.
        for language_preference in (None, "", "de_DE", "de_DE:en_US"):
            with self.subTest(language_preference=language_preference):
                native = {"LANG": "de_DE.UTF-8"}
                if language_preference is not None:
                    native["LANGUAGE"] = language_preference
                original = dict(native)
                message_locale = "C"

                def setlocale(category, value):
                    nonlocal message_locale
                    if isinstance(value, tuple):
                        if value[0] == "unavailable":
                            raise locale.Error("unsupported configured locale")
                        message_locale = ".".join(value)
                    elif value == "":
                        message_locale = native.get("LC_ALL") or native.get("LC_MESSAGES") or native.get("LANG") or "C"
                    return message_locale

                config = MagicMock(locale="en_US")
                with patch.dict(os.environ, original, clear=True), \
                        patch("locale.setlocale", side_effect=setlocale), \
                        patch("locale.getlocale", return_value=("de_DE", "UTF-8")), \
                        patch("locale.bindtextdomain"), patch("locale.textdomain"), \
                        patch("gettext.bindtextdomain"), patch("gettext.textdomain"), patch("gettext.translation"), \
                        patch("os.unsetenv", side_effect=lambda key: native.pop(key, None)), \
                        patch("os.putenv", side_effect=lambda key, value: native.update({key: value})), \
                        patch("minigalaxy.config.Config", return_value=config):
                    module = runpy.run_path(str(MODULE_PATH))
                    self.assertEqual("en_US.UTF-8", message_locale)
                    self.assertEqual("de_DE.UTF-8", native.get("LANG"))
                    for selected in ("en_US", "fr_FR"):
                        module["update_program_locale"](config, selected)
                        self.assertEqual(selected + ".UTF-8", message_locale)
                        if language_preference:
                            self.assertNotIn("LANGUAGE", native)
                        before_invalid = dict(native)
                        with self.assertRaises(locale.Error):
                            module["update_program_locale"](config, "unavailable")
                        self.assertEqual(selected, config.locale)
                        self.assertEqual(before_invalid, native)
                        self.assertEqual(selected + ".UTF-8", message_locale)
                        module["update_program_locale"](config, "")
                        self.assertEqual("", config.locale)
                        self.assertEqual("de_DE.UTF-8", message_locale)
                        self.assertEqual(original, native)
