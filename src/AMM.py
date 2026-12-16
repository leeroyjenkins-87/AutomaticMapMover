import os
import sys
import subprocess
import time
import shutil
import csv
from tkinter import *
from tkinter import filedialog
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

os.makedirs('cfg', exist_ok=True)
configFile = 'cfg/AMMconfig.csv'
extConfigFile = 'cfg/ExtMap.cfg'

def initExtConfig():
    """Ensure ExtMap.cfg exists with default mappings if not already present."""
    if not os.path.isfile(extConfigFile):
        with open(extConfigFile, 'w') as f:
            f.write(".udk=.upk\n.dll=.dll\n.cs=.cs\n")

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
        print("Error reading extension config:", e)
    
    return mapping.get(in_ext.lower(), ".upk")

def editExtConfig():
    """Opens ExtMap.cfg in the system's default text editor."""
    initExtConfig()
    path = os.path.abspath(extConfigFile)
    try:
        if sys.platform.startswith('win'):
            os.startfile(path)
        elif sys.platform == 'darwin':
            subprocess.Popen(['open', path])
        else:
            subprocess.Popen(['xdg-open', path])
    except Exception as e:
        print("Error opening extension config:", e)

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

def runThis():
    runScript.config(relief=SUNKEN, state=DISABLED)
    srcExplore.config(relief=SUNKEN, state=DISABLED)
    destExplore.config(relief=SUNKEN, state=DISABLED)
    
    srcFile.config(state=DISABLED)
    srcFile['bg'] = 'grey91'
    
    autoLoad.config(state=DISABLED)
    autoloadSelect.config(state='disabled')
    stopScript.config(relief=RAISED, state=NORMAL)
  
    createConfig()
    
    # Running from source (python AMM.py) uses AMMwatcher.py; the built AMM.exe uses AMMwatcher.exe
    watcher_exe = os.path.abspath('subprocess/AMMwatcher.exe')
    watcher_py = os.path.abspath('subprocess/AMMwatcher.py')
    frozen = getattr(sys, 'frozen', False)
    if not frozen and os.path.exists(watcher_py):
        p = subprocess.Popen([sys.executable, watcher_py])
        root.setvar(name="runPID", value=p.pid)
    elif os.path.exists(watcher_exe):
        p = subprocess.Popen(watcher_exe, shell=True)
        root.setvar(name="runPID", value=p.pid)
    else:
        print("Warning: Watcher not found.")

def stopThis():
    runScript.config(relief=RAISED, state=NORMAL)
    srcExplore.config(relief=RAISED, state=NORMAL)
    destExplore.config(relief=RAISED, state=NORMAL)
    
    srcFile.config(state=DISABLED)
    srcFile['bg'] = 'white'
    
    autoLoad.config(state=NORMAL)
    stopScript.config(relief=SUNKEN, state=DISABLED)
    updateAutoloadState()
    
    print('\nStopping Monitoring Processes...')
    pid = root.getvar(name="runPID")
    if pid:
        try:
            subprocess.Popen(f"TASKKILL /F /PID {pid} /T", shell=True)
        except Exception as e:
            print(e)
    print('\nMonitoring Has Been Stopped.\n')

# Initialize extension configuration file on startup
initExtConfig()

# CREATE ROOT WINDOW
root = Tk()
root.title("LeeroyJenkins0G's Automatic Map Mover")
root.geometry('940x425')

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

runPID = StringVar(root, name="runPID")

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
        print("Error reading config:", e)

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

root.mainloop()