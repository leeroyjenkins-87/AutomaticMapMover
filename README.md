# Active Modification Monitor (AMM)
<br>
Save a file, and AMM copies it where it needs to go, keeps a backup, and (with extensions) loads it into your game — automatically. <br>
Originally built as the Rocket League Automatic Map Mover; now it works for any file: maps, mods, plugins, code. <br>
<br>
<br>
LeeroyJenkins0G's Active Modification Monitor: <br>
  • Watches one or more source files and copies them to the destination folder on every save <br>
  • Renames using the extension map (Menu → Edit Extensions CFG), e.g. `.udk=.upk` <br>
  • Keeps the newest copy under the real name and numbers older copies (Map.upk.1, Map.upk.2, ...) <br>
  • Optional extensions under Menu → Extensions: <br>
  &nbsp;&nbsp;– <b>Rocket League (BakkesMod AutoLoad)</b>: auto-loads the map of your choice into Rocket League every time it's copied <br>
<br>
<br>
How to install (no Python needed): <br>
  • Download your version from the latest <a href="https://github.com/leeroyjenkins-87/ActiveModificationMonitor/releases/latest">Release</a>: <br>
  &nbsp;&nbsp;– <b>Windows:</b> AMM-Windows.exe. Put it in its own folder and run it. Settings are saved in a "cfg" folder next to it. <br>
  &nbsp;&nbsp;– <b>Linux:</b> AMM-Linux.tar.gz. Extract it and run ./AMM. Settings are saved in a "cfg" folder next to it. <br>
  &nbsp;&nbsp;– <b>macOS:</b> AMM-macOS-AppleSilicon.zip (M1 and newer) or AMM-macOS-Intel.zip. Unzip and move AMM.app to Applications. The app isn't signed by Apple, so the first time right-click it → Open → Open. Settings are saved in ~/Library/Application Support/AMM. <br>
<br>
<br>
How to use: <br>
  • Select your "Source File(s)" <br>
  • Select a "Destination Folder" <br>
  • (Optional) Click "Edit Extensions CFG" to change which output extension each file type gets (one `.in=.out` per line, e.g. `.udk=.upk`; types not listed keep their extension) <br>
  • (Optional) Turn on extensions under Menu → Extensions <br>
  • Hit "Run". Progress shows in the Log panel. <br>
<br>
<br>
Rocket League extension: <br>
  • Menu → Extensions → Enable Rocket League (BakkesMod AutoLoad) <br>
  • Tick "AutoLoad Map in Rocket League" and pick which source file to load from the dropdown <br>
  • Needs Rocket League open with BakkesMod (Windows only) <br>
<br>
<br>
Running from source / building: <br>
  • `pip install websockets`, then `python src/AMM.py` <br>
  • GitHub Actions builds every version automatically (.github/workflows/build.yml). Push a tag like `v2.0` to publish a Release with all of them. <br>
<br>
<br>
Writing an extension: <br>
  • Add a file in `src/extensions/` with a subclass of `Extension` (see `src/extensions/base.py`), and add it to `ALL` in `src/extensions/__init__.py` <br>
  • It can add controls to the window (`build_ui`), save settings to SaveData.cfg, and react after each copy (`on_start`, `on_copied`) <br>
