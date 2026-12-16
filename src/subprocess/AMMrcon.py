import os
import shutil

configFile = "AMMconfig.csv"

def readConfig():
    if not os.path.isfile(configFile):
        print("Config file not found.")
        return [], "", "", False
        
    with open(configFile, 'r') as f:
        lines = f.read().split("\n")
        
    source_str = lines[0] if len(lines) > 0 else ""
    dest_folder = lines[1] if len(lines) > 1 else ""
    output_ext = lines[2].lstrip("Output Extension: ") if len(lines) > 2 else ".upk"
    autoload = lines[3].lstrip("AutoLoad: ") == "True" if len(lines) > 3 else False
    
    # Split semicolon-delimited source file paths
    source_paths = [p.strip() for p in source_str.split(";") if p.strip()]
    return source_paths, dest_folder, output_ext, autoload

def processMapFiles():
    source_paths, dest_folder, output_ext, autoload = readConfig()
    
    if not source_paths or not dest_folder:
        print("Source files or destination folder not properly configured.")
        return

    os.makedirs(dest_folder, exist_ok=True)
    
    processed_files = []
    for src in source_paths:
        if os.path.exists(src):
            filename = os.path.basename(src)
            base_name, _ = os.path.splitext(filename)
            dest_filename = base_name + output_ext
            dest_path = os.path.join(dest_folder, dest_filename)
            
            # Copy and apply backup/output extension
            shutil.copyfile(src, dest_path)
            print(f"Processed & Backed up: {src} -> {dest_path}")
            processed_files.append(dest_path)
        else:
            print(f"Source file not found: {src}")
            
    if autoload and processed_files:
        print(f"AutoLoad enabled. Ready to dispatch RCON commands for {len(processed_files)} file(s).")
        # Insert your WebSocket / RCON client transmission loop here:
        # for file_path in processed_files:
        #     map_name = os.path.splitext(os.path.basename(file_path))[0]
        #     send_rcon_command(f"open {map_name}")

if __name__ == "__main__":
    print("Starting AMM RCON / Batch Processor...")
    processMapFiles()