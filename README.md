# Rocket League Automatic Map Mover
<br>
Who's ready to have your mapmaking lives made easy with the new Automatic Map Mover? <br>
<br>
<br>
LeeroyJenkins0G's Automatic Map Mover: <br>
  • Watches one or more source files and copies them to the destination folder on every save <br>
  • Renames using the extension map (edit it with the "Edit Extensions CFG" button) <br>
  • Keeps the newest copy under the real name and numbers older copies (Map.upk.1, Map.upk.2, ...) <br>
  • Auto-Loads the map of your choice into Rocket League through BakkesMod <br>
<br>
<br>
How to install (no Python needed): <br>
  • Download your version from the latest <a href="https://github.com/leeroyjenkins-87/AutomaticMapMover/releases/latest">Release</a>: <br>
  &nbsp;&nbsp;– <b>Windows:</b> AMM-Windows.exe. Put it in its own folder and run it. Settings are saved in a "cfg" folder next to it. <br>
  &nbsp;&nbsp;– <b>Linux:</b> AMM-Linux.tar.gz. Extract it and run ./AMM. Settings are saved in a "cfg" folder next to it. <br>
  &nbsp;&nbsp;– <b>macOS:</b> AMM-macOS-AppleSilicon.zip (M1 and newer) or AMM-macOS-Intel.zip. Unzip and move AMM.app to Applications. The app isn't signed by Apple, so the first time right-click it → Open → Open. Settings are saved in ~/Library/Application Support/AMM. <br>
  • AutoLoad into Rocket League needs BakkesMod, which only runs on Windows. Copying and backups work on every system. <br>
<br>
<br>
How to use: <br>
  • Select Desired "Source File" <br>
  • Select Desired "Destination Folder" <br>
  • (Optional) Click "Edit Extensions CFG" to change which output extension each input type gets (cfg/ExtMap.cfg, one `.in=.out` per line, e.g. `.udk=.upk`) <br>
  • Select/Deselect "AutoLoad Map in Rocket League" and pick which source file to load from the dropdown (needs Rocket League open with BakkesMod) <br>
  • Hit "Run" Button. Progress shows in the Log panel. <br>
  <br>
<br>
Running from source / building: <br>
  • `pip install websockets`, then `python src/AMM.py` <br>
  • GitHub Actions builds every version automatically (.github/workflows/build.yml). Push a tag like `v2.0` to publish a Release with all of them. <br>
  <br>
  <br>
  
  ![image](https://github.com/leeroyjenkins-87/AutomaticMapMover/assets/68830045/0f693b55-dc0d-4b7f-92e4-ea5dbde31f9a)
