from pathlib import Path

from mwp.site import website
from mwp.transport import serve

if __name__ == "__main__":
    serve(website(Path(__file__).resolve().parents[1] / "site"), "127.0.0.1", 8431)
