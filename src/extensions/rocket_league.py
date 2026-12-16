"""Rocket League extension: auto-loads a map into Rocket League through BakkesMod
(RCON load_workshop) every time the selected source file is copied.

Settings in SaveData.cfg:
  Extension_RocketLeague=True/False   (switched on under Menu > Extensions)
  AutoLoad=True/False
  AutoLoad_File=<source file to load>
"""
import os
import asyncio
from tkinter import Frame, Checkbutton, StringVar, LEFT
from tkinter import ttk

from .base import Extension

try:
    import websockets
except ImportError:  # AutoLoad is optional; copying still works without it
    websockets = None

BAKKESMOD_SERVER = 'ws://127.0.0.1:9002'
RCON_CMD = 'load_workshop'
RCON_COMMANDS_CFG = '/data/rcon_commands.cfg'
BAKKES_CFG = '/cfg/config.cfg'


def bakkesmodFolder():
    appdata = os.getenv('APPDATA')
    if not appdata:
        return None
    return (appdata + '/bakkesmod/bakkesmod').replace('\\', '/')


def ensureRconAllowed(folder, log=print):
    """Adds load_workshop to BakkesMod's allowed RCON commands if it isn't there yet."""
    path = folder + RCON_COMMANDS_CFG
    try:
        existing = ''
        if os.path.isfile(path):
            with open(path, 'r') as f:
                existing = f.read()
        if RCON_CMD in existing.split():
            log('RCON "{}" Already Enabled'.format(RCON_CMD))
        else:
            with open(path, 'a') as f:
                f.write('\n' + RCON_CMD)
            log('RCON "{}" Added To Config'.format(RCON_CMD))
    except Exception as e:
        log('Could not update BakkesMod RCON commands: {}'.format(e))


def fetchPassword(folder):
    """Reads rcon_password from BakkesMod's config.cfg (value sent as-is, like v1)."""
    path = folder + BAKKES_CFG
    with open(path, 'r') as f:
        for row in f:
            if row.strip().startswith('rcon_password'):
                parts = row.strip().split(' ', 1)
                if len(parts) > 1:
                    return parts[1].strip()
    raise ValueError('rcon_password not found in ' + path)


async def _sendLoad(map_file, password):
    async with websockets.connect(BAKKESMOD_SERVER, open_timeout=2) as ws:
        await ws.send('rcon_password ' + password)
        auth = await ws.recv()
        if auth != 'authyes':
            raise PermissionError('BakkesMod rejected the RCON password')
        await ws.send('rcon_refresh_allowed')
        await asyncio.sleep(0.5)
        await ws.send('{} "{}"'.format(RCON_CMD, map_file))


def loadMap(map_file, log=print):
    """Tells Rocket League (through BakkesMod) to load map_file. Returns True on success."""
    if websockets is None:
        log('AutoLoad needs the "websockets" package (pip install websockets).')
        return False
    folder = bakkesmodFolder()
    if not folder or not os.path.isdir(folder):
        log('BakkesMod folder not found, AutoLoad skipped.')
        return False
    try:
        ensureRconAllowed(folder, log)
        asyncio.run(_sendLoad(map_file, fetchPassword(folder)))
        log('Workshop Map Loaded: ' + map_file + '\n')
        return True
    except Exception as e:
        log('MAP LOADING FAILED!!! ({})'.format(e))
        log('ROCKET LEAGUE (WITH BAKKESMOD) MUST BE OPEN TO LOAD MAP.\n')
        return False


def _same_file(a, b):
    return bool(a) and bool(b) and os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


class RocketLeagueExtension(Extension):
    key = 'RocketLeague'
    name = 'Rocket League (BakkesMod AutoLoad)'
    description = 'Rocket League extension on: pick a map to AutoLoad through BakkesMod.'

    def __init__(self):
        self.paths = []
        self.frame = None
        self.running = False

    # ---------- settings ----------
    def is_enabled(self, settings):
        if self.enabled_setting() in settings:
            return super().is_enabled(settings)
        # Settings saved before extensions existed: on if AutoLoad was being used
        return str(settings.get('AutoLoad', 'False')).lower() == 'true'

    # ---------- main window ----------
    def build_ui(self, parent, app):
        self.app = app
        self.autoVar = StringVar(parent, value='False')
        self.frame = Frame(parent)
        self.check = Checkbutton(self.frame, text='AutoLoad Map in Rocket League:', font=app.font,
                                 var=self.autoVar, onvalue='True', offvalue='False',
                                 command=self._update_state)
        self.select = ttk.Combobox(self.frame, width=60, state='disabled')
        self.check.pack(side=LEFT)
        self.select.pack(side=LEFT, padx=(5, 0))
        return self.frame

    def load_settings(self, settings):
        self.autoVar.set('True' if str(settings.get('AutoLoad', 'False')).lower() == 'true' else 'False')
        self._fill(self.app.get_sources(), settings.get('AutoLoad_File') or None)

    def save_settings(self):
        return {'AutoLoad': self.autoVar.get(), 'AutoLoad_File': self._selected()}

    def on_sources_changed(self, sources):
        self._fill(sources, self._selected())

    def set_running(self, running):
        self.running = running
        self.check.config(state='disabled' if running else 'normal')
        self._update_state()

    def _fill(self, sources, selected=None):
        self.paths = list(sources)
        names = [os.path.basename(p) for p in self.paths]
        # Show the full path when two sources share a file name
        self.select['values'] = [p if names.count(n) > 1 else n for p, n in zip(self.paths, names)]
        if selected in self.paths:
            self.select.current(self.paths.index(selected))
        elif self.paths:
            self.select.current(0)
        else:
            self.select.set('')
        self._update_state()

    def _selected(self):
        idx = self.select.current()
        if 0 <= idx < len(self.paths):
            return self.paths[idx]
        return self.paths[0] if self.paths else ''

    def _update_state(self):
        on = self.autoVar.get() == 'True' and self.paths and not self.running
        self.select.config(state='readonly' if on else 'disabled')

    # ---------- watcher ----------
    def _target(self, cfg):
        s = cfg['settings']
        return s.get('AutoLoad_File') or (cfg['sources'][0] if cfg['sources'] else '')

    def on_start(self, cfg, log):
        if str(cfg['settings'].get('AutoLoad', 'False')).lower() == 'true':
            log(f"AutoLoad: {os.path.basename(self._target(cfg))}")

    def on_copied(self, src, dest, cfg, log):
        if str(cfg['settings'].get('AutoLoad', 'False')).lower() == 'true' and _same_file(src, self._target(cfg)):
            loadMap(dest, log)
