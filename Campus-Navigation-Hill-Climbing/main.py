"""Convenience entry point:  python main.py route "Main Gate" "Auditorium" --compare"""

import sys

from campus_navigator.cli import main

if __name__ == "__main__":
    sys.exit(main())
