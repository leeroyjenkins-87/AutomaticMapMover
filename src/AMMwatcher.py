import os
import time
import shutil
import threading

import AMMrcon

configFile = 'cfg/SaveData.cfg'
oldConfigFile = 'cfg/AMMconfig.csv'   # pre-v2.0 format, converted automatically
extConfigFile = 'cfg/ExtMap.cfg'


def empty_config():
    return {'sources': [], 'dest': '', 'autoload': False, 'autoload_file': ''}


def write_config(cfg):
    """Saves settings to cfg/SaveData.cfg as Key=Value lines."""
    os.makedirs(os.path.dirname(configFile), exist_ok=True)
    lines = [
        'Input_Files=' + ';'.join(cfg['sources']),
        'Output_Folder=' + cfg['dest'],
        'AutoLoad=' + ('True' if cfg['autoload'] else 'False'),
        'AutoLoad_File=' + cfg['autoload_file'],
    ]
    with open(configFile, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def _read_old_config():
    """Reads the old line-based AMMconfig.csv."""
    cfg = empty_config()
    with open(oldConfigFile, 'r') as f:
        lines = [line.strip() for line in f.readlines()]
    if lines:
        cfg['sources'] = [s.strip() for s in lines[0].split(';') if s.strip()]
    if len(lines) > 1:
        cfg['dest'] = lines[1]
    for line in lines[2:]:
        if line.startswith('AutoLoad File:'):
            cfg['autoload_file'] = line[len('AutoLoad File:'):].strip()
        elif line.startswith('AutoLoad:'):
            cfg['autoload'] = line[len('AutoLoad:'):].strip() == 'True'
    return cfg


def migrate_old_config(log=print):
    """Converts cfg/AMMconfig.csv to cfg/SaveData.cfg once, then removes the old file."""
    if os.path.isfile(configFile) or not os.path.isfile(oldConfigFile):
        return
    try:
        write_config(_read_old_config())
        os.remove(oldConfigFile)
        log('Converted cfg/AMMconfig.csv to cfg/SaveData.cfg')
    except Exception as e:
        log(f'Error converting AMMconfig.csv: {e}')


def read_config():
    """Returns dict: sources, dest, autoload, autoload_file."""
    cfg = empty_config()
    if not os.path.isfile(configFile):
        return cfg
    with open(configFile, 'r') as f:
        for line in f:
            if '=' not in line or line.lstrip().startswith('#'):
                continue
            key, value = line.split('=', 1)
            key, value = key.strip().lower(), value.strip()
            if key == 'input_files':
                cfg['sources'] = [s.strip() for s in value.split(';') if s.strip()]
            elif key == 'output_folder':
                cfg['dest'] = value
            elif key == 'autoload':
                cfg['autoload'] = value.lower() == 'true'
            elif key == 'autoload_file':
                cfg['autoload_file'] = value
    return cfg


def read_ext_map():
    mapping = {}
    try:
        with open(extConfigFile, 'r') as f:
            for line in f:
                line = line.strip()
                if '=' in line and not line.startswith('#'):
                    k, v = line.split('=', 1)
                    mapping[k.strip().lower()] = v.strip()
    except FileNotFoundError:
        pass
    except Exception as e:
        print('Error reading extension config:', e)
    return mapping


def dest_path_for(src, cfg, ext_map):
    """Destination path for a source file, using ExtMap.cfg (unmapped extensions stay the same)."""
    base_name, in_ext = os.path.splitext(os.path.basename(src))
    out_ext = ext_map.get(in_ext.lower(), in_ext)
    return os.path.join(cfg['dest'], base_name + out_ext).replace('\\', '/')


def autoload_target(cfg):
    """The copied file that should be loaded into Rocket League, or None."""
    src = cfg['autoload_file']
    if not src and cfg['sources']:
        src = cfg['sources'][0]
    if not src:
        return None
    return dest_path_for(src, cfg, read_ext_map())


def backup_existing(dest_path, log=print):
    """Renames the current copy to the next free numbered backup (file.upk.1, file.upk.2, ...)."""
    if not os.path.exists(dest_path):
        return
    counter = 1
    while os.path.exists(f'{dest_path}.{counter}'):
        counter += 1
    backup = f'{dest_path}.{counter}'
    shutil.move(dest_path, backup)
    log(f'Created Backup: {os.path.basename(backup)}')


def copy_source(src, dest_path, log=print):
    """Copies src to dest_path, keeping the newest copy under the real name. Returns True if copied."""
    if os.path.abspath(src) == os.path.abspath(dest_path):
        log(f'Skipped {os.path.basename(src)}: source and destination are the same file.')
        return False
    try:
        backup_existing(dest_path, log)
        shutil.copyfile(src, dest_path)
        log(f'Copied: {os.path.basename(src)} -> {dest_path}')
        return True
    except PermissionError:
        log(f'Permission denied copying {os.path.basename(src)} (is the file in use?)')
    except Exception as e:
        log(f'Error copying {os.path.basename(src)}: {e}')
    return False


def is_autoload_source(src, cfg):
    target = cfg['autoload_file'] or (cfg['sources'][0] if cfg['sources'] else '')
    return bool(target) and os.path.normcase(os.path.abspath(src)) == os.path.normcase(os.path.abspath(target))


def sync(src, cfg, ext_map, log=print):
    if copy_source(src, dest_path_for(src, cfg, ext_map), log) and cfg['autoload'] and is_autoload_source(src, cfg):
        AMMrcon.loadMap(autoload_target(cfg), log)


def watch(stop_event=None, log=print):
    """Copies the configured sources until stop_event is set (or forever if None)."""
    if stop_event is None:
        stop_event = threading.Event()
    log('AMMwatcher started...')
    cfg = read_config()

    if not cfg['sources'] or not cfg['dest']:
        log('Error: Source files or destination folder not configured properly.')
        return

    os.makedirs(cfg['dest'], exist_ok=True)
    if cfg['autoload']:
        log(f"AutoLoad: {os.path.basename(cfg['autoload_file'] or cfg['sources'][0])}")

    mod_times = {}
    ext_map = read_ext_map()
    for src in cfg['sources']:
        if os.path.exists(src):
            mod_times[src] = os.path.getmtime(src)
            sync(src, cfg, ext_map, log)
        else:
            mod_times[src] = 0
            log(f'Source file not found: {src}')

    log('\n#########################################################')
    log('#               Monitoring For Changes...               #')
    log('#########################################################\n')

    while not stop_event.is_set():
        try:
            new_cfg = read_config()
            if new_cfg['sources'] and new_cfg['dest']:
                if new_cfg['dest'] != cfg['dest']:
                    os.makedirs(new_cfg['dest'], exist_ok=True)
                cfg = new_cfg
            ext_map = read_ext_map()

            for src in cfg['sources']:
                if os.path.exists(src):
                    current_mtime = os.path.getmtime(src)
                    if current_mtime != mod_times.get(src):
                        mod_times[src] = current_mtime
                        log('File Changed.')
                        sync(src, cfg, ext_map, log)

            stop_event.wait(1)
        except Exception as e:
            log(f'Error during watch loop: {e}')
            stop_event.wait(1)


if __name__ == '__main__':
    watch()
