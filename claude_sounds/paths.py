"""统一管理路径"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def claude_home() -> Path:
    return Path(os.environ.get("CLAUDE_HOME", Path.home() / ".claude"))


def sounds_dir() -> Path:
    return claude_home() / "sounds"


def disabled_dir() -> Path:
    return sounds_dir() / "_disabled"


def scripts_dir() -> Path:
    return claude_home() / "scripts"


def play_script() -> Path:
    return scripts_dir() / "play-sound.sh"


def settings_file() -> Path:
    return claude_home() / "settings.json"


def app_root() -> Path:
    """返回打包/开发模式下的资源根目录。"""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)  # PyInstaller onefile
    return Path(__file__).resolve().parent.parent


def bundled_default_sounds() -> Path:
    return app_root() / "assets" / "default_sounds"


def bundled_play_script() -> Path:
    return app_root() / "assets" / "scripts" / "play-sound.sh"
