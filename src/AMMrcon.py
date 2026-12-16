"""BakkesMod RCON helper for AMM.

Used by AMMwatcher.py to auto-load a map into Rocket League.
Run it on its own (python AMMrcon.py, from the AMM folder) to load the selected AutoLoad map once.
"""
import os
import asyncio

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


if __name__ == '__main__':
    # Standalone: load the AutoLoad map from cfg/AMMconfig.csv once
    import AMMwatcher
    cfg = AMMwatcher.read_config()
    target = AMMwatcher.autoload_target(cfg)
    if target:
        loadMap(target)
    else:
        print('No AutoLoad map selected in cfg/AMMconfig.csv')
