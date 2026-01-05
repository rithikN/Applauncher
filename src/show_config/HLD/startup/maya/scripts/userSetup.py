import os
import time
import tempfile

def _mark():
    # 1) prints to Script Editor
    print("[HLD] userSetup.py RAN")

    # 2) sets env var you can query in Maya
    os.environ["HLD_USERSETUP_RAN"] = "1"

_mark()
