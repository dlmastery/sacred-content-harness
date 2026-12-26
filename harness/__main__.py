import subprocess, sys, urllib.error
from .cli import main
try:
    main()
except urllib.error.URLError as e:
    sys.exit(f"The page could not be opened ({e}). Check the address; nothing was changed.")
except subprocess.CalledProcessError as e:
    sys.exit(f"{e.cmd[0]} stopped with an error; nothing was replaced.")
except (ValueError, KeyError, FileNotFoundError) as e:
    sys.exit(f"Could not do that: {type(e).__name__}: {e}")
