import os
import time
import shutil

configFile = 'cfg/AMMconfig.csv'

def read_config():
    if not os.path.isfile(configFile):
        return [], "", ".upk", False
        
    with open(configFile, 'r') as f:
        lines = [line.strip() for line in f.readlines()]
    
    sources_str = lines[0] if len(lines) > 0 else ""
    dest_folder = lines[1] if len(lines) > 1 else ""
    
    output_ext = ".upk"
    if len(lines) > 2 and "Output Extension:" in lines[2]:
        output_ext = lines[2].replace("Output Extension:", "").strip()
        
    autoload = False
    if len(lines) > 3 and "AutoLoad:" in lines[3]:
        autoload = lines[3].replace("AutoLoad:", "").strip() == "True"
        
    source_paths = [s.strip() for s in sources_str.split(";") if s.strip()]
    return source_paths, dest_folder, output_ext, autoload

def get_next_numbered_path(dest_folder, base_name, output_ext):
    """Generates backup path with a period and number after the extension (e.g., file.dll, file.dll.1, file.dll.2)."""
    counter = 1
    while True:
        if counter == 1:
            dest_filename = f"{base_name}{output_ext}"
        else:
            dest_filename = f"{base_name}{output_ext}.{counter}"
            
        dest_path = os.path.join(dest_folder, dest_filename)
        if not os.path.exists(dest_path):
            return dest_path
        counter += 1

def watch():
    print("AMMwatcher started with dynamic extension support...")
    source_paths, dest_folder, output_ext, autoload = read_config()
    
    if not source_paths or not dest_folder:
        print("Error: Source files or destination folder not configured properly.")
        return

    os.makedirs(dest_folder, exist_ok=True)
    
    mod_times = {}
    for src in source_paths:
        if os.path.exists(src):
            mod_times[src] = os.path.getmtime(src)
        else:
            mod_times[src] = 0

    for src in source_paths:
        if os.path.exists(src):
            filename = os.path.basename(src)
            base_name, _ = os.path.splitext(filename)
            
            dest_path = get_next_numbered_path(dest_folder, base_name, output_ext)
            
            if os.path.abspath(src) == os.path.abspath(dest_path):
                continue

            shutil.copyfile(src, dest_path)
            print(f"Initial sync: {filename} -> {os.path.basename(dest_path)}")

    print("\nWatching for changes...")
    
    while True:
        try:
            current_sources, current_dest, current_ext, current_autoload = read_config()
            if current_sources != source_paths or current_dest != dest_folder or current_ext != output_ext:
                source_paths = current_sources
                dest_folder = current_dest
                output_ext = current_ext
                os.makedirs(dest_folder, exist_ok=True)

            for src in source_paths:
                if os.path.exists(src):
                    current_mtime = os.path.getmtime(src)
                    if src not in mod_times or current_mtime != mod_times[src]:
                        mod_times[src] = current_mtime
                        filename = os.path.basename(src)
                        base_name, _ = os.path.splitext(filename)
                        
                        dest_path = get_next_numbered_path(dest_folder, base_name, output_ext)
                        
                        if os.path.abspath(src) == os.path.abspath(dest_path):
                            continue
                        
                        shutil.copyfile(src, dest_path)
                        print(f"[Updated Backup] Created {os.path.basename(dest_path)}")
                
            time.sleep(1)
        except Exception as e:
            print(f"Error during watch loop: {e}")
            time.sleep(1)

if __name__ == "__main__":
    watch()