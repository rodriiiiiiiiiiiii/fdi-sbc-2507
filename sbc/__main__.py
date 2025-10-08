import sys
from .cli import main

def _dispatch():
    if len(sys.argv) >= 2 and sys.argv[1] == "cli":
        sys.argv.pop(1)
        main()
    else:
        print("Uso correcto: uv run -m sbc cli")

if __name__ == "__main__":
    _dispatch()