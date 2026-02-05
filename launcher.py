import subprocess
import os
import sys

# Get the directory where this exe/script is located
if getattr(sys, 'frozen', False):
    # Running as compiled exe
    app_dir = os.path.dirname(sys.executable)
else:
    # Running as script
    app_dir = os.path.dirname(os.path.abspath(__file__))

os.chdir(app_dir)

# Launch streamlit
subprocess.run(["streamlit", "run", "app.py"], shell=True)
