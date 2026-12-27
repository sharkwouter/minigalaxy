import gettext
import importlib
import locale
import os

import minigalaxy.translation as mtl

from unittest import TestCase, mock
from minigalaxy.paths import LOCALE_DIR


class TestTranslation(TestCase):

    VARNAMES = ['LANGUAGE', 'LC_ALL', 'LC_MESSAGES', 'LC_CTYPE', 'LANG']

    def setUp(self):
        importlib.reload(mtl)
        self.locale_vars = {}
        for varname in self.VARNAMES:
            value = os.environ.get(varname, None)
            if value is not None:
                self.locale_vars[varname] = value

    def test_default_config(self):
        self.assertEqual('C', locale.setlocale(locale.LC_MESSAGES))
        # Pick a random english string from code and see if it 'translates' to itself.
        # there is no real way to retrieve the 'active' locale from `_` otherwise
        # from library_entry.py, L:132
        self.assertEqual("Failed to start {}:", mtl._("Failed to start {}:"))
        self.assertIsInstance(mtl._.__self__, gettext.NullTranslations,
                              "Default locale 'C' should be an instance of gettext.NullTranslations.")

    # The mocks for this test need to call through to the real methods,
    # or the environment won't be set up correctly
    # Note: unsetenv is not called directly, but implicitely by `del os.environ`
    @mock.patch('os.unsetenv', wraps=os.unsetenv)
    @mock.patch('os.putenv', wraps=os.putenv)
    @mock.patch('locale.setlocale', wraps=locale.setlocale)
    def test_follow_system_locale(self, mock_setlocale, mock_putenv, mock_unsetenv):
        os.environ["LANGUAGE"] = ""
        os.environ["LANG"] = "en_US.UTF-8"

        if 'LC_ALL' in os.environ:
            del os.environ["LC_ALL"]
        if 'LC_MESSAGES' in os.environ:
            del os.environ["LC_MESSAGES"]

        mock_putenv.reset_mock()
        mock_unsetenv.reset_mock()

        mtl.init_translation()
        # reset to system defaults
        mock_putenv.assert_any_call('LANGUAGE', "")
        mock_unsetenv.assert_any_call("LC_ALL")

        mock_setlocale.assert_any_call(locale.LC_ALL, '')

        # getenv is not the reversal of putenv
        # putenv only updates env for subprocesses, getenv reads from environ
        mock_putenv.assert_any_call('LANGUAGE', 'C.UTF-8')
        self.assertEqual("", os.environ['LANGUAGE'])

        mock_putenv.assert_any_call('LC_ALL', 'C.UTF-8')
        self.assertNotIn('LC_ALL', os.environ, '_setup_locale() should not change LC_ALL in os.environ')

    @mock.patch('locale.setlocale')
    def test_handle_en_locale(self, mock_setlocale):
        """Make sure that `en_US` is mapped to default `C` correctly for `setlocale`"""
        mock_setlocale.return_value = "C.UTF-8"
        mtl.init_translation('en_US')
        # init_translation automatically adds 'UTF-8' to the override expected in the form 'xx(_XX)'
        mock_setlocale.assert_any_call(locale.LC_ALL, ('C', 'UTF-8'))

    @mock.patch('locale.setlocale')
    def test_load_locale(self, mock_setlocale):
        mock_setlocale.return_value = "de_DE.UTF-8"
        mtl.init_translation('de_DE')
        mock_setlocale.assert_any_call(locale.LC_ALL, ('de_DE', 'UTF-8'))

    @mock.patch('logging.error')
    @mock.patch('locale.setlocale', wraps=locale.setlocale)
    def test_setup_locale_handle_invalid(self, mock_setlocale, mock_logerr):
        mock_setlocale.side_effect = locale.Error
        self.assertFalse(mtl._setup_locale())
        mock_logerr.assert_any_call(
            "Unsupported locale '%s' detected, continuing without translation support",
            '',
            exc_info=1
        )

    @mock.patch('locale.setlocale')
    @mock.patch('gettext.translation')
    def test_gettext_priority_with_uselocale(self, mock_translation, mock_setlocale):
        mock_setlocale.return_value = "C.UTF-8"
        mtl._setup_gettext('de_DE', use_setlocale=True)

        mock_translation.assert_called_once_with(
            "minigalaxy",
            LOCALE_DIR,
            languages=["de_DE.UTF-8", "C.UTF-8"],
            fallback=True
        )

    @mock.patch('gettext.translation')
    def test_gettext_priority_no_uselocale(self, mock_translation):
        """Test that all locale-related variables are resolved and checked in the correct order.
        The actual selection of languages might not make much sense, they are all different to avoid duplicates.
        """
        os.environ["LANGUAGE"] = "ru_RU.UTF-8"
        os.environ["LC_ALL"] = "en_US.UTF-8"
        os.environ["LC_MESSAGES"] = "de.UTF-8"
        os.environ["LANG"] = "en_US.UTF-8"

        mtl._setup_gettext('es_AR', False)
        mock_translation.assert_called_once_with(
            "minigalaxy",
            LOCALE_DIR,
            languages=["es_AR.UTF-8", "ru_RU.UTF-8", "C.UTF-8", "de.UTF-8"],
            fallback=True
        )

    def tearDown(self):
        for varname in self.VARNAMES:
            value = self.locale_vars.get(varname, None)
            if value is None and varname in os.environ:
                del os.environ[varname]
            elif value is not None:
                os.environ[varname] = value
        super().tearDown()

    @classmethod
    def tearDownClass(cls):
        """Make sure that any changes to locale done in this test module doesn't change the environment"""
        importlib.reload(mtl)
