"""Path resolution that works both from source and inside a PyInstaller .app.

A packaged .app bundle is read-only, so anything we need to *write* (API keys,
login tokens) must live in the user's home directory, not next to the code.
Bundled read-only resources (templates) are found via PyInstaller's _MEIPASS.
"""

import os
import sys

APP_NAME = "WithingsWeightSmoother"


def is_frozen():
    """True when running inside a PyInstaller bundle."""
    return getattr(sys, "frozen", False)


def resource_path(rel):
    """Absolute path to a bundled read-only resource (e.g. templates/)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def config_dir():
    """Writable per-user directory for tokens and credentials.

    Frozen app  -> ~/Library/Application Support/WithingsWeightSmoother
    From source -> ./data  (keeps the project self-contained; matches Docker mount)
    """
    if is_frozen():
        base = os.path.join(os.path.expanduser("~"), "Library", "Application Support", APP_NAME)
    else:
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    os.makedirs(base, exist_ok=True)
    return base


def tokens_file():
    return os.path.join(config_dir(), "tokens.json")


def credentials_file():
    return os.path.join(config_dir(), "credentials.json")
