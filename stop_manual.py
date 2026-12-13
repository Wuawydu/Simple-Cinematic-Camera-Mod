from pathlib import Path
Path(__file__).resolve().with_name("manual-stop.request").touch()
print("Stop requested: the backend will restore its timer and close.")
