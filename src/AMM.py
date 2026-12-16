import os
import sys
import re
import queue
import threading
import time
from tkinter import *
from tkinter import filedialog
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

FROZEN = getattr(sys, 'frozen', False)
APP_DIR = os.path.dirname(os.path.abspath(sys.executable if FROZEN else __file__))
RESOURCE_DIR = getattr(sys, '_MEIPASS', APP_DIR)   # bundled icons live here in the built app

# Where cfg/ is kept: next to AMM.exe / the Linux AMM binary / AMM.py.
# A macOS AMM.app can't safely write inside itself, so it uses ~/Library/Application Support/AMM.
if FROZEN and sys.platform == 'darwin':
    DATA_DIR = os.path.expanduser('~/Library/Application Support/AMM')
else:
    DATA_DIR = APP_DIR
os.makedirs(DATA_DIR, exist_ok=True)
os.chdir(DATA_DIR)
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import AMMwatcher
import extensions

APP_NAME = "Active Modification Monitor"
FONT = ('Segoe UI Semibold', 9)

def setIcon(window):
    """AMM icon on any window: .ico on Windows, .png on Linux/macOS."""
    try:
        if sys.platform.startswith('win'):
            window.iconbitmap(os.path.join(RESOURCE_DIR, 'amm.ico'))
        else:
            window._ammIcon = PhotoImage(file=os.path.join(RESOURCE_DIR, 'amm.png'))
            window.iconphoto(True, window._ammIcon)
    except Exception:
        pass

os.makedirs('cfg', exist_ok=True)
configFile = AMMwatcher.configFile
extConfigFile = 'cfg/ExtMap.cfg'

def initExtConfig():
    """Ensure ExtMap.cfg exists with default mappings if not already present."""
    if not os.path.isfile(extConfigFile):
        with open(extConfigFile, 'w') as f:
            f.write(DEFAULT_EXT_MAP)

# Extension editor colors (same dark theme as the log): tag -> (color, font style)
EXT_EDITOR_COLORS = {
    'inExt':   ('#79c0ff', 'bold'),    # input extension: blue
    'equals':  ('#6e7681', ''),        # = : grey
    'outExt':  ('#56d364', 'bold'),    # output extension: green
    'comment': ('#6e7681', 'italic'),  # # comment: grey italic
    'bad':     ('#ff6b6b', ''),        # line that won't save: red
}

DEFAULT_EXT_MAP = ".udk=.upk\n.dll=.dll\n.cs=.cs\n"
extEditor = None

def validateExtMap(text):
    """Returns a list of error messages for lines that aren't '.in=.out', blank, or # comments."""
    errors = []
    for n, line in enumerate(text.split("\n"), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.count("=") != 1:
            errors.append(f"Line {n}: '{line}' should look like .udk=.upk")
            continue
        k, v = [x.strip() for x in line.split("=")]
        for ext in (k, v):
            if not re.fullmatch(r"\.[A-Za-z0-9_]+", ext):
                errors.append(f"Line {n}: '{ext}' isn't a valid extension (use a dot plus letters/numbers, e.g. .upk)")
    return errors

def editExtConfig():
    """Opens a window for editing ExtMap.cfg."""
    global extEditor
    if extEditor is not None and extEditor.winfo_exists():
        extEditor.lift()
        extEditor.focus_force()
        return

    initExtConfig()
    try:
        with open(extConfigFile, 'r') as f:
            contents = f.read()
    except Exception as e:
        contents = DEFAULT_EXT_MAP
        log(f"Error reading file types (ExtMap.cfg): {e}")

    win = Toplevel(root)
    extEditor = win
    win.title("Edit File Types")
    win.geometry('420x380')
    win.transient(root)
    setIcon(win)

    Label(win, text="One mapping per line:  input extension = output extension",
          font=('Segoe UI Semibold', 9)).pack(anchor=W, padx=10, pady=(10, 0))
    Label(win, text="Example:  .udk=.upk      Lines starting with # are ignored.",
          font=('Segoe UI', 9), fg="grey35").pack(anchor=W, padx=10, pady=(0, 5))

    editor = ScrolledText(win, width=40, height=12, bg="#0d1117", fg="#d4d4d4", wrap=NONE, undo=True,
                          font=('Consolas', 10), relief=FLAT, padx=6, pady=4,
                          insertbackground="#ffffff", selectbackground="#264f78")
    for tag, (color, style) in EXT_EDITOR_COLORS.items():
        editor.tag_configure(tag, foreground=color, font=('Consolas', 10, style) if style else ('Consolas', 10))
    editor.tag_configure('invalid', underline=True)
    editor.insert("1.0", contents)
    editor.pack(fill=BOTH, expand=True, padx=10)
    editor.focus_set()

    def highlight(event=None):
        """Colors each line: .in (blue) = (grey) .out (green), # comments (grey italic), bad lines (red)."""
        for tag in list(EXT_EDITOR_COLORS) + ['invalid']:
            editor.tag_remove(tag, "1.0", END)
        lines = editor.get("1.0", 'end-1c').split("\n")
        for n, line in enumerate(lines, 1):
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#"):
                editor.tag_add('comment', f"{n}.0", f"{n}.end")
                continue
            m = re.fullmatch(r"(\s*)(\.[A-Za-z0-9_]+)(\s*)(=)(\s*)(\.[A-Za-z0-9_]+)\s*", line)
            if not m:
                editor.tag_add('bad', f"{n}.0", f"{n}.end")
                editor.tag_add('invalid', f"{n}.0", f"{n}.end")
                continue
            for group, tag in ((2, 'inExt'), (4, 'equals'), (6, 'outExt')):
                editor.tag_add(tag, f"{n}.{m.start(group)}", f"{n}.{m.end(group)}")

    editor.bind("<KeyRelease>", highlight)
    editor.bind("<<Paste>>", lambda e: editor.after(1, highlight))
    highlight()

    status = Label(win, text="", fg="red", font=('Segoe UI', 9), anchor=W, justify=LEFT, wraplength=390)
    status.pack(fill=X, padx=10, pady=(5, 0))

    def save():
        text = editor.get("1.0", 'end-1c').strip() + "\n"
        errors = validateExtMap(text)
        if errors:
            status.config(text="\n".join(errors[:3]) + ("\n..." if len(errors) > 3 else ""), fg="red")
            return
        try:
            with open(extConfigFile, 'w') as f:
                f.write(text)
        except Exception as e:
            status.config(text=f"Could not save: {e}", fg="red")
            return
        close()

    def resetDefaults():
        editor.delete("1.0", END)
        editor.insert("1.0", DEFAULT_EXT_MAP)
        highlight()
        status.config(text="Defaults restored. Click Save to keep them.", fg="grey35")

    def close():
        global extEditor
        extEditor = None
        win.destroy()

    btns = Frame(win)
    btns.pack(fill=X, padx=10, pady=10)
    Button(btns, text="Save", width=12, bg="lime green", font=('Segoe UI Semibold', 9), command=save).pack(side=LEFT)
    Button(btns, text="Cancel", width=12, font=('Segoe UI Semibold', 9), command=close).pack(side=LEFT, padx=(10, 0))
    Button(btns, text="Reset Defaults", width=14, font=('Segoe UI Semibold', 9), command=resetDefaults).pack(side=RIGHT)

    win.protocol("WM_DELETE_WINDOW", close)
    win.bind("<Control-s>", lambda e: save())
    win.bind("<Command-s>", lambda e: save())   # macOS
    win.bind("<Escape>", lambda e: close())

def getSourcePaths():
    raw_text = srcFile.get("1.0", 'end-1c').strip()
    return [p.strip() for p in raw_text.replace("\n", ";").split(";") if p.strip() and "Select Source File" not in p]

# ---------- EXTENSIONS (Menu > Extensions) ----------
class AppAPI:
    """What extensions can use from the main window."""
    font = FONT
    def get_sources(self):
        return getSourcePaths()
    def log(self, msg=''):
        log(msg)

appAPI = AppAPI()
extVars = {}       # ext.key -> BooleanVar (switched on?)
extFrames = {}     # ext.key -> the extension's controls (or None)
savedSettings = {} # every Key=Value from SaveData.cfg, so unknown keys are kept on save

def isRunning():
    return str(runScript["state"]) == 'disabled'

def showExtension(ext):
    frame = extFrames.get(ext.key)
    if frame is None:
        return
    if extVars[ext.key].get():
        frame.pack(side=TOP, anchor=W, pady=(0, 10))
    else:
        frame.pack_forget()
    # hide the whole extension area when nothing is in it
    if any(extVars[e.key].get() and extFrames.get(e.key) is not None for e in extensions.ALL):
        extArea.grid()
    else:
        extArea.grid_remove()

def toggleExtension(ext):
    showExtension(ext)
    log(ext.description if extVars[ext.key].get() else f"{ext.name} extension off.")
    createConfig()

def notifySourcesChanged():
    sources = getSourcePaths()
    for ext in extensions.ALL:
        ext.on_sources_changed(sources)

def setExtensionsRunning(running):
    for i, ext in enumerate(extensions.ALL):
        if extFrames.get(ext.key) is not None:
            ext.set_running(running)
        extMenu.entryconfig(i, state=DISABLED if running else NORMAL)

def browseFiles():
    if runScript["state"] == 'disabled':
        stopThis()

    current_text = srcFile.get("1.0", 'end-1c').strip()
    if "Select Source File..." in current_text or not current_text:
        srcInitDir = "/"
    else:
        first_path = current_text.split("\n")[0].split(";")[0].strip()
        if os.path.exists(first_path):
            srcInitDir = os.path.dirname(first_path)
        else:
            srcInitDir = "/"
        
    filenames = filedialog.askopenfilenames(initialdir=srcInitDir, title="Select Map File(s)", filetypes=(("Map/Code files", "*.udk;*.upk;*.dll;*.cs"), ("all files", "*.*")))

    if filenames:
        srcFile.config(state=NORMAL)
        srcFile.delete("1.0", END)
        
        file_block = "\n".join(filenames)
        srcFile.insert("1.0", file_block)
        srcFile.tag_add("left", "1.0", "end")
        
        srcFile.config(state=DISABLED)
        notifySourcesChanged()

def browseFolders():
    if runScript["state"] == 'disabled':
        stopThis()

    initDir = getDestFolder() or "/"
    
    foldername = filedialog.askdirectory(initialdir=initDir, title="Select a Folder")
    if foldername:
        destFile.configure(text=foldername)

DEST_PLACEHOLDER = "Select Destination Folder.."

def getDestFolder():
    dest = destFile.cget("text")
    return "" if dest == DEST_PLACEHOLDER else dest

def createConfig():
    """Saves the current settings to cfg/SaveData.cfg."""
    settings = dict(savedSettings)
    for ext in extensions.ALL:
        settings[ext.enabled_setting()] = 'True' if extVars[ext.key].get() else 'False'
        if extFrames.get(ext.key) is not None:
            settings.update(ext.save_settings())
    savedSettings.clear()
    savedSettings.update(settings)
    AMMwatcher.write_config({
        'sources': getSourcePaths(),
        'dest': getDestFolder(),
        'settings': settings,
    })

# ---------- WATCHER (runs inside AMM on a background thread) ----------
logQueue = queue.Queue()
watcherThread = None
watcherStop = None

# Log colors (dark console theme): (tag, color, bold?)
LOG_COLORS = {
    'time':    ('#6e7681', False),
    'text':    ('#d4d4d4', False),
    'info':    ('#58a6ff', False),   # blue: start/stop/monitoring
    'banner':  ('#58a6ff', True),
    'changed': ('#f2cc60', False),   # yellow: file changed
    'copied':  ('#56d364', False),   # green: copied
    'backup':  ('#bc8cff', False),   # purple: backups
    'load':    ('#39c5cf', True),    # cyan: map loaded
    'rcon':    ('#39c5cf', False),
    'warn':    ('#ffa657', False),   # orange: warnings / skipped
    'error':   ('#ff6b6b', True),    # red: errors / failures
}

def logTag(line):
    """Picks a color tag for a log line from its wording."""
    l = line.lower()
    if line.startswith('#'):
        return 'banner'
    if any(w in l for w in ('error', 'failed', 'denied', 'not found', 'could not', 'must be open', 'needs the')):
        return 'error'
    if l.startswith(('skipped', 'warning')) or 'skipped' in l:
        return 'warn'
    if l.startswith('workshop map loaded'):
        return 'load'
    if l.startswith(('rcon', 'autoload')):
        return 'rcon'
    if l.startswith('file changed'):
        return 'changed'
    if l.startswith('created backup'):
        return 'backup'
    if l.startswith('copied'):
        return 'copied'
    if any(w in l for w in ('started', 'stopped', 'monitoring', 'ready', 'extension')):
        return 'info'
    return 'text'

def log(msg=''):
    """Thread-safe: queue a line for the log panel (and the console, if there is one)."""
    logQueue.put((time.strftime('%H:%M:%S'), str(msg)))
    try:
        print(msg)
    except Exception:
        pass

def pumpLog():
    """Moves queued log lines into the log panel; runs every 100 ms on the GUI thread."""
    lines = []
    while True:
        try:
            lines.append(logQueue.get_nowait())
        except queue.Empty:
            break
    if lines:
        logBox.config(state=NORMAL)
        for stamp, msg in lines:
            for line in msg.split("\n"):
                if line.strip():
                    logBox.insert(END, stamp + "  ", 'time')
                    logBox.insert(END, line + "\n", logTag(line))
                else:
                    logBox.insert(END, "\n")
        # keep the log from growing forever
        extra = int(logBox.index('end-1c').split('.')[0]) - 1000
        if extra > 0:
            logBox.delete("1.0", f"{extra}.0")
        logBox.see(END)
        logBox.config(state=DISABLED)
    if watcherThread is not None and not watcherThread.is_alive() and runScript["state"] == 'disabled':
        stopThis()  # watcher ended on its own (e.g. bad config)
    root.after(100, pumpLog)

def runWatcher(stop_event):
    try:
        AMMwatcher.watch(stop_event, log)
    except Exception as e:
        log(f"Watcher stopped with an error: {e}")

def runThis():
    global watcherThread, watcherStop
    runScript.config(relief=SUNKEN, state=DISABLED)
    srcExplore.config(relief=SUNKEN, state=DISABLED)
    destExplore.config(relief=SUNKEN, state=DISABLED)
    
    srcFile.config(state=DISABLED)
    srcFile['bg'] = 'grey91'
    
    stopScript.config(relief=RAISED, state=NORMAL)
    setExtensionsRunning(True)
  
    createConfig()

    watcherStop = threading.Event()
    watcherThread = threading.Thread(target=runWatcher, args=(watcherStop,), daemon=True)
    watcherThread.start()

def stopThis():
    global watcherThread
    runScript.config(relief=RAISED, state=NORMAL)
    srcExplore.config(relief=RAISED, state=NORMAL)
    destExplore.config(relief=RAISED, state=NORMAL)
    
    srcFile.config(state=DISABLED)
    srcFile['bg'] = 'white'
    
    stopScript.config(relief=SUNKEN, state=DISABLED)
    setExtensionsRunning(False)

    if watcherStop is not None:
        watcherStop.set()
    if watcherThread is not None:
        watcherThread = None
        log('Monitoring Has Been Stopped.\n')

def onClose():
    if watcherStop is not None:
        watcherStop.set()
    root.destroy()

# Create the file types config (cfg/ExtMap.cfg) on startup if missing
initExtConfig()

# CREATE ROOT WINDOW
root = Tk()
root.title(f"LeeroyJenkins0G's {APP_NAME}")
root.geometry('940x600')
root.minsize(940, 600)
setIcon(root)

# VARIABLES FOR GUI
src = Label(root, text="Source File(s):", font=('Segoe UI Semibold', 9))

# ScrolledText widget: width=99, height=10, wrap=NONE, left-justified
srcFile = ScrolledText(root, width=99, height=10, fg="blue", bg="white", wrap=NONE, state=NORMAL)
srcFile.tag_configure("left", justify='left')

srcFile.insert("1.0", "Select Source File...")
srcFile.tag_add("left", "1.0", "end")
srcFile.config(state=DISABLED)

srcExplore = Button(root, text="Browse Files", font=('Segoe UI Semibold', 9), command=browseFiles)

dest = Label(root, text="Destination Folder:", font=('Segoe UI Semibold', 9))
destFile = Label(root, text=DEST_PLACEHOLDER, width=110, height=1, fg="blue", bg="white", anchor="w")
destExplore = Button(root, text="Browse Folders", font=('Segoe UI Semibold', 9), command=browseFolders)

editExt = Button(root, text="Edit File Types", font=('Segoe UI Semibold', 9), command=editExtConfig)

# Menu > Extensions: switch optional extensions on/off
menuBar = Menu(root)
mainMenu = Menu(menuBar, tearoff=0)
extMenu = Menu(mainMenu, tearoff=0)
mainMenu.add_cascade(label="Extensions", menu=extMenu)
mainMenu.add_command(label="Edit File Types...", command=lambda: editExtConfig())
mainMenu.add_separator()
mainMenu.add_command(label="Exit", command=lambda: onClose())
menuBar.add_cascade(label="Menu", menu=mainMenu)
root.config(menu=menuBar)

extArea = Frame(root)  # extensions that are switched on put their controls here
for _ext in extensions.ALL:
    extVars[_ext.key] = BooleanVar(root, value=False)
    extFrames[_ext.key] = _ext.build_ui(extArea, appAPI)
    extMenu.add_checkbutton(label=f"Enable {_ext.name}", variable=extVars[_ext.key],
                            command=lambda e=_ext: toggleExtension(e))

buttFrame = Frame(root)
runScript =Button(buttFrame, text="Run", width=15, bg="lime green", font=('Segoe UI Semibold', 9), command=runThis)
stopScript = Button(buttFrame, text="Stop", width=15, bg="red", font=('Segoe UI Semibold', 9), relief=SUNKEN, state=DISABLED, command=stopThis)

logLabel = Label(root, text="Log:", font=('Segoe UI Semibold', 9))
logBox = ScrolledText(root, width=110, height=10, bg="#0d1117", fg="#d4d4d4", wrap=WORD, state=DISABLED,
                      font=('Consolas', 9), relief=FLAT, padx=6, pady=4, insertbackground="#d4d4d4",
                      selectbackground="#264f78")
for _tag, (_color, _bold) in LOG_COLORS.items():
    logBox.tag_configure(_tag, foreground=_color, font=('Consolas', 9, 'bold') if _bold else ('Consolas', 9))

# LOAD SAVED SETTINGS (cfg/SaveData.cfg; an old AMMconfig.csv is converted first)
AMMwatcher.migrate_old_config(log)
try:
    saved = AMMwatcher.read_config()
    if saved['sources']:
        srcFile.config(state=NORMAL)
        srcFile.delete("1.0", END)
        srcFile.insert("1.0", "\n".join(saved['sources']))
        srcFile.tag_add("left", "1.0", "end")
        srcFile.config(state=DISABLED)
    if saved['dest']:
        destFile.configure(text=saved['dest'])
    savedSettings.update(saved['settings'])
except Exception as e:
    log(f"Error reading saved settings: {e}")

# PLACE OBJECTS IN WINDOW
src.grid(column=1, row=1, sticky=W, pady=(15, 0), padx=(10, 5))
srcFile.grid(column=1, row=2, sticky=W, padx=(10, 5))
srcExplore.srcExplore = srcExplore
srcExplore.grid(column=2, row=2, padx=(5, 10), sticky=N)

dest.grid(column=1, row=3, sticky=W, pady=(15, 0), padx=(10, 5))
destFile.grid(column=1, row=4, sticky=W, padx=(10, 5))
destExplore.grid(column=2, row=4, padx=(5, 10))

editExt.grid(column=1, row=5, sticky=W, padx=10, pady=(20, 15))

extArea.grid(column=1, row=6, sticky=W, padx=(10, 10), pady=(0, 10))
for _ext in extensions.ALL:
    extVars[_ext.key].set(_ext.is_enabled(savedSettings))
    if extFrames.get(_ext.key) is not None:
        try:
            _ext.load_settings(savedSettings)
        except Exception as e:
            log(f"Error loading {_ext.name} settings: {e}")
    showExtension(_ext)

buttFrame.grid(column=1, row=7, sticky=W, padx=10, pady=0)
runScript.pack(side=LEFT)
stopScript.pack(side=RIGHT)

logLabel.grid(column=1, row=8, sticky=W, padx=10, pady=(15, 0))
logBox.grid(column=1, row=9, columnspan=2, sticky=NSEW, padx=10, pady=(0, 10))
root.grid_rowconfigure(9, weight=1)
root.grid_columnconfigure(1, weight=1)

root.protocol("WM_DELETE_WINDOW", onClose)
log("Ready. Select source file(s) and a destination folder, then hit Run.")
root.after(100, pumpLog)
root.mainloop()