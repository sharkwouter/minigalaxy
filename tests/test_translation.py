import locale
from unittest import TestCase
from unittest.mock import patch

from minigalaxy.translation import set_locale


class TestSetLocale(TestCase):
    @patch('minigalaxy.translation.locale.getlocale', return_value=('de_DE', 'UTF-8'))
    @patch('minigalaxy.translation.locale.setlocale')
    def test_uses_preferred_locale(self, mock_setlocale, _):
        set_locale("fr_FR")
        mock_setlocale.assert_called_once_with(locale.LC_ALL, ("fr_FR", 'UTF-8'))

    @patch('minigalaxy.translation.locale.getlocale', return_value=('de_DE', 'UTF-8'))
    @patch('minigalaxy.translation.locale.setlocale')
    def test_empty_preference_uses_default(self, mock_setlocale, _):
        set_locale("")
        mock_setlocale.assert_called_once_with(locale.LC_ALL, ("de_DE", 'UTF-8'))

    @patch('minigalaxy.translation.locale.getlocale', return_value=('de_DE', 'UTF-8'))
    @patch('minigalaxy.translation.locale.setlocale')
    def test_missing_preferred_locale_falls_back_to_default(self, mock_setlocale, _):
        mock_setlocale.side_effect = [locale.Error("unsupported locale setting"), None]
        set_locale("fr_FR")
        mock_setlocale.assert_called_with(locale.LC_ALL, ("de_DE", 'UTF-8'))
        self.assertEqual(2, mock_setlocale.call_count)

    @patch('minigalaxy.translation.locale.getlocale', return_value=(None, None))
    @patch('minigalaxy.translation.locale.setlocale', side_effect=locale.Error("unsupported locale setting"))
    def test_no_available_locale_does_not_raise(self, mock_setlocale, _):
        set_locale("fr_FR")
        self.assertEqual(1, mock_setlocale.call_count)
