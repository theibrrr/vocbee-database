"""Run an existing local command without reading .env or permitting network access.

Usage: python tools/review/offline_command.py -m wabeely ...
       python tools/review/offline_command.py tools/review/azure_review.py --costs
"""
import runpy
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import wabeely.config

wabeely.config.load_dotenv = lambda path: None

def no_network(*args, **kwargs):
    raise RuntimeError("Offline command: network access is forbidden")

socket.socket.connect = no_network
socket.socket.connect_ex = no_network
socket.create_connection = no_network
args = sys.argv[1:]
if args[0] == "-m":
    sys.argv = args[1:]
    runpy.run_module(args[1], run_name="__main__")
else:
    sys.argv = args
    runpy.run_path(args[0], run_name="__main__")
