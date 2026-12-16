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

# Keep cfg/ next to AMM.exe (or AMM.py), no matter where AMM was launched from
APP_DIR = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, 'frozen', False) else __file__))
os.chdir(APP_DIR)
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import AMMwatcher

ICON_PATH = os.path.join(getattr(sys, '_MEIPASS', APP_DIR), 'amm.ico')

os.makedirs('cfg', exist_ok=True)
configFile = 'cfg/AMMconfig.csv'
extConfigFile = 'cfg/ExtMap.cfg'

def initExtConfig():
    """Ensure ExtMap.cfg exists with default mappings if not already present."""
    if not os.path.isfile(extConfigFile):
        with open(extConfigFile, 'w') as f:
            f.write(DEFAULT_EXT_MAP)

def getMappedOutputExt(in_ext):
    """Reads ExtMap.cfg and returns the corresponding output extension, defaulting to .upk"""
    initExtConfig()
    mapping = {}
    try:
        with open(extConfigFile, 'r') as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    mapping[k.strip().lower()] = v.strip()
    except Exception as e:
        log(f"Error reading extension config: {e}")
    
    return mapping.get(in_ext.lower(), ".upk")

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
        log(f"Error reading extension config: {e}")

    win = Toplevel(root)
    extEditor = win
    win.title("Edit Extensions CFG")
    win.geometry('420x380')
    win.transient(root)
    try:
        win.iconbitmap(ICON_PATH)
    except Exception:
        pass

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
    win.bind("<Escape>", lambda e: close())

def getSourcePaths():
    raw_text = srcFile.get("1.0", 'end-1c').strip()
    return [p.strip() for p in raw_text.replace("\n", ";").split(";") if p.strip() and "Select Source File" not in p]

autoloadPaths = []

def refreshAutoloadList(selected=None):
    """Fills the AutoLoad dropdown with the current source files."""
    global autoloadPaths
    autoloadPaths = getSourcePaths()
    names = [os.path.basename(p) for p in autoloadPaths]
    # Show the full path when two sources share a file name
    labels = [p if names.count(n) > 1 else n for p, n in zip(autoloadPaths, names)]
    autoloadSelect['values'] = labels

    if selected in autoloadPaths:
        autoloadSelect.current(autoloadPaths.index(selected))
    elif autoloadPaths:
        autoloadSelect.current(0)
    else:
        autoloadSelect.set('')
    updateAutoloadState()

def selectedAutoloadPath():
    idx = autoloadSelect.current()
    if 0 <= idx < len(autoloadPaths):
        return autoloadPaths[idx]
    return autoloadPaths[0] if autoloadPaths else ''

def updateAutoloadState():
    running = str(runScript["state"]) == 'disabled'
    if autoVar.get() == 'True' and autoloadPaths and not running:
        autoloadSelect.config(state='readonly')
    else:
        autoloadSelect.config(state='disabled')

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
        refreshAutoloadList(selectedAutoloadPath())

def browseFolders():
    if runScript["state"] == 'disabled':
        stopThis()

    tempDest = destFile.cget("text")
    if tempDest == "Select Destination Folder.." or not destDest:
        initDir = "/"
    else:
        initDir = destDest
    
    foldername = filedialog.askdirectory(initialdir=initDir, title="Select a Folder")
    if foldername:
        destFile.configure(text=foldername)

def createConfig():
    path_list = getSourcePaths()
    file_str = ";".join(path_list)

    # Output extension comes from ExtMap.cfg, based on the first source file's extension
    out_ext = ".upk"
    if path_list:
        in_ext = os.path.splitext(path_list[0])[1]
        if in_ext:
            out_ext = getMappedOutputExt(in_ext)

    readTemp = ''
    tempList = [
        file_str, 
        destFile.cget("text"), 
        str("Output Extension: " + out_ext),
        str("AutoLoad: " + autoVar.get()),
        str("AutoLoad File: " + selectedAutoloadPath())
    ]
    
    for temp in tempList:
        readTemp += temp + "\n"

    readTemp = readTemp.rstrip('\n')

    os.makedirs(os.path.dirname(configFile), exist_ok=True)
    with open(configFile, 'w') as f:
        f.writelines(readTemp)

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
    if any(w in l for w in ('started', 'stopped', 'monitoring', 'ready')):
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
    
    autoLoad.config(state=DISABLED)
    autoloadSelect.config(state='disabled')
    stopScript.config(relief=RAISED, state=NORMAL)
  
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
    
    autoLoad.config(state=NORMAL)
    stopScript.config(relief=SUNKEN, state=DISABLED)
    updateAutoloadState()

    if watcherStop is not None:
        watcherStop.set()
    if watcherThread is not None:
        watcherThread = None
        log('Monitoring Has Been Stopped.\n')

def onClose():
    if watcherStop is not None:
        watcherStop.set()
    root.destroy()

# Initialize extension configuration file on startup
initExtConfig()

# CREATE ROOT WINDOW
root = Tk()
root.title("LeeroyJenkins0G's Automatic Map Mover")
root.geometry('940x600')
root.minsize(940, 600)
try:
    root.iconbitmap(ICON_PATH)
except Exception:
    pass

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
destFile = Label(root, text="Select Destination Folder..", width=110, height=1, fg="blue", bg="white", anchor="w")
destExplore = Button(root, text="Browse Folders", font=('Segoe UI Semibold', 9), command=browseFolders)

editExt = Button(root, text="Edit Extensions CFG", font=('Segoe UI Semibold', 9), command=editExtConfig)

autoVar = StringVar(root, value='False')
autoFrame = Frame(root)
autoLoad = Checkbutton(autoFrame, text='AutoLoad Map in Rocket League:', font=('Segoe UI Semibold', 9), var=autoVar, onvalue='True', offvalue='False', command=lambda: updateAutoloadState())
autoloadSelect = ttk.Combobox(autoFrame, width=60, state='disabled')

buttFrame = Frame(root)
runScript =Button(buttFrame, text="Run", width=15, bg="lime green", font=('Segoe UI Semibold', 9), command=runThis)
stopScript = Button(buttFrame, text="Stop", width=15, bg="red", font=('Segoe UI Semibold', 9), relief=SUNKEN, state=DISABLED, command=stopThis)

logLabel = Label(root, text="Log:", font=('Segoe UI Semibold', 9))
logBox = ScrolledText(root, width=110, height=10, bg="#0d1117", fg="#d4d4d4", wrap=WORD, state=DISABLED,
                      font=('Consolas', 9), relief=FLAT, padx=6, pady=4, insertbackground="#d4d4d4",
                      selectbackground="#264f78")
for _tag, (_color, _bold) in LOG_COLORS.items():
    logBox.tag_configure(_tag, foreground=_color, font=('Consolas', 9, 'bold') if _bold else ('Consolas', 9))

savedAutoload = None

# CHECK IF CONFIG FILE EXISTS -> SET PRESETS
if os.path.isfile(configFile):
    try:
        with open(configFile, 'r') as f:
            templine = f.read()

        line = templine.split("\n")

        if len(line) > 0 and line[0]:
            srcFile.config(state=NORMAL)
            srcFile.delete("1.0", END)
            formatted_paths = line[0].replace(";", "\n")
            srcFile.insert("1.0", formatted_paths)
            srcFile.tag_add("left", "1.0", "end")
            srcFile.config(state=DISABLED)
            
        if len(line) > 1 and line[1]:
            destFile.configure(text=line[1])
        if len(line) > 3 and line[3]:
            autoVar.set(line[3].replace("AutoLoad:", "").strip())
        if len(line) > 4 and line[4].startswith("AutoLoad File:"):
            savedAutoload = line[4].replace("AutoLoad File:", "", 1).strip()
    except Exception as e:
        log(f"Error reading config: {e}")

# PLACE OBJECTS IN WINDOW
src.grid(column=1, row=1, sticky=W, pady=(15, 0), padx=(10, 5))
srcFile.grid(column=1, row=2, sticky=W, padx=(10, 5))
srcExplore.srcExplore = srcExplore
srcExplore.grid(column=2, row=2, padx=(5, 10), sticky=N)

dest.grid(column=1, row=3, sticky=W, pady=(15, 0), padx=(10, 5))
destFile.grid(column=1, row=4, sticky=W, padx=(10, 5))
destExplore.grid(column=2, row=4, padx=(5, 10))

editExt.grid(column=1, row=5, sticky=W, padx=10, pady=20)

autoFrame.grid(column=1, row=6, sticky=W, padx=(10, 10), pady=(0, 20))
autoLoad.pack(side=LEFT)
autoloadSelect.pack(side=LEFT, padx=(5, 0))

refreshAutoloadList(savedAutoload)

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