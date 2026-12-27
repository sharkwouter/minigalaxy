import os
import sys

from pathlib import Path

MG_SOURCE_DIR = str(Path(__file__).resolve().parent)

CONFIG_DIR = os.path.join(os.getenv('XDG_CONFIG_HOME', os.path.expanduser('~/.config')), "minigalaxy")
CONFIG_GAMES_DIR = os.path.join(CONFIG_DIR, "games")
CONFIG_FILE_PATH = os.path.join(CONFIG_DIR, "config.json")
CACHE_DIR = os.path.join(os.getenv('XDG_CACHE_HOME', os.path.expanduser('~/.cache')), "minigalaxy")
DOWNLOAD_DIR = os.path.join(os.getenv('MINIGALAXY_DOWNLOAD_DIR', CACHE_DIR), "download")
LOG_DIR = CACHE_DIR
LOG_FILE_PATH = os.path.join(LOG_DIR, "minigalaxy.log")

THUMBNAIL_DIR = os.path.join(CACHE_DIR, "thumbnails")
COVER_DIR = os.path.join(CACHE_DIR, "covers")
ICON_DIR = os.path.join(CACHE_DIR, "icons")
CATEGORIES_FILE_PATH = os.path.join(CACHE_DIR, "categories.json")
APPLICATIONS_DIR = os.path.expanduser("~/.local/share/applications")
DEFAULT_INSTALL_DIR = os.path.expanduser("~/GOG Games")

LOCALE_DIR = ''

if sys.prefix != sys.base_prefix:
    # VENV
    LOCALE_DIR = os.path.abspath(os.path.join(sys.prefix, "share/minigalaxy/translations"))

if not os.path.exists(LOCALE_DIR) and not MG_SOURCE_DIR.endswith('site-packages/minigalaxy'):
    # when started from code/git
    LOCALE_DIR = os.path.abspath(os.path.join(MG_SOURCE_DIR, "../data/mo"))

if not os.path.exists(LOCALE_DIR) and MG_SOURCE_DIR.startswith(str(Path.home())):
    # potentially a local user installation (the home check could also match venv, that's why it comes afterwards)
    _xdg_data = os.environ.get('XDG_DATA_HOME', os.path.join(Path.home(), '.local/share'))
    LOCALE_DIR = os.path.abspath(os.path.join(_xdg_data, "share/minigalaxy/translations"))

if not os.path.exists(LOCALE_DIR):
    # When none of the special installation types apply, it must be a regular system installation
    # Assume mo files to be installed in the system accordingly
    LOCALE_DIR = os.path.abspath(os.path.join(sys.base_prefix, "share/minigalaxy/translations"))
