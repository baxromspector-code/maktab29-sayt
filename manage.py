#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    # Windows konsoli (cp1252) yangi alifbo harflarini (ş, ç, ğ, ō) chiqara olmaydi
    # va buyruq yiqiladi. Chiqishni UTF-8 ga o'tkazamiz.
    for oqim in (sys.stdout, sys.stderr):
        if oqim and (oqim.encoding or "").lower().replace("-", "") != "utf8":
            oqim.reconfigure(encoding="utf-8", errors="replace")
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
