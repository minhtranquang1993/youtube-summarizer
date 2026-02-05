import os
import subprocess
from PIL import Image

def create_ico():
    img = Image.open("icon.png")
    img.save("icon.ico", format='ICO', sizes=[(256, 256)])
    print("Created icon.ico")

def create_shortcut():
    desktop = os.path.join(os.path.join(os.environ['USERPROFILE']), 'Desktop')
    shortcut_path = os.path.join(desktop, "YouTube AI Tool.lnk")
    target_path = os.path.abspath("run.bat")
    icon_path = os.path.abspath("icon.ico")
    working_dir = os.path.abspath(".")
    
    ps_script = f"""
    $WshShell = New-Object -comObject WScript.Shell
    $Shortcut = $WshShell.CreateShortcut("{shortcut_path}")
    $Shortcut.TargetPath = "cmd.exe"
    $Shortcut.Arguments = '/c "{target_path}"'
    $Shortcut.IconLocation = "{icon_path}"
    $Shortcut.WorkingDirectory = "{working_dir}"
    $Shortcut.Save()
    """
    
    # Save PS script to file to avoid quoting issues
    with open("create_shortcut.ps1", "w") as f:
        f.write(ps_script)
        
    subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", "create_shortcut.ps1"], check=True)
    print(f"Shortcut created at: {shortcut_path}")
    
    # Clean up
    os.remove("create_shortcut.ps1")

if __name__ == "__main__":
    try:
        create_ico()
        create_shortcut()
        print("Success!")
    except Exception as e:
        print(f"Error: {e}")
