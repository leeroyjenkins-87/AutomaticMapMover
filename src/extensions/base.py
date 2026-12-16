"""Base class for Active Modification Monitor extensions.

An extension is an optional add-on that can be switched on under Menu > Extensions.
It can add controls to the main window and react to files being copied.

To add a new extension:
  1. Create a new file in this folder with a subclass of Extension.
  2. Add an instance of it to ALL in extensions/__init__.py.

Settings are stored in cfg/SaveData.cfg as Key=Value lines. Whether an extension is
switched on is saved as  Extension_<key>=True/False.
"""


class Extension:
    key = ''            # short id, used in SaveData.cfg (Extension_<key>=True)
    name = ''           # label in Menu > Extensions
    description = ''    # one line shown in the log when it is switched on

    # ---------- settings ----------
    def enabled_setting(self):
        return 'Extension_' + self.key

    def is_enabled(self, settings):
        """settings: all Key=Value pairs from SaveData.cfg."""
        return str(settings.get(self.enabled_setting(), 'False')).lower() == 'true'

    # ---------- main window (GUI thread) ----------
    def build_ui(self, parent, app):
        """Create and return a Frame with this extension's controls, or None for no controls.
        app gives access to: app.font, app.get_sources(), app.log(msg)."""
        return None

    def load_settings(self, settings):
        """Fill the controls from saved settings."""

    def save_settings(self):
        """Return {Key: value} to store in SaveData.cfg."""
        return {}

    def on_sources_changed(self, sources):
        """Called when the source file list changes."""

    def set_running(self, running):
        """Called when monitoring starts/stops, e.g. to lock controls while running."""

    # ---------- watcher (background thread: never touch the GUI here) ----------
    def on_start(self, cfg, log):
        """Called once when Run is pressed, before the first copy.
        cfg: {'sources': [...], 'dest': str, 'settings': {Key: value}}."""

    def on_copied(self, src, dest, cfg, log):
        """Called after a source file was copied to dest."""
