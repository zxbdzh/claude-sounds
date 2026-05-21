"""事件音效状态管理: 启用/禁用/替换/试听"""
from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from . import EVENTS, SUPPORTED_EXTS
from .paths import disabled_dir, play_script, sounds_dir


@dataclass
class EventState:
    event: str
    label: str
    enabled: bool
    active_file: Path | None  # 正在使用的音效;None 表示无文件
    disabled_file: Path | None  # _disabled/ 下保存的文件


def _scan_dir(d: Path, event: str) -> Path | None:
    """按优先级查找 <event>.<ext>,返回首个匹配文件。"""
    if not d.exists():
        return None
    for ext in SUPPORTED_EXTS:
        p = d / f"{event}.{ext}"
        if p.is_file():
            return p
    return None


def get_states() -> list[EventState]:
    sd = sounds_dir()
    dd = disabled_dir()
    out: list[EventState] = []
    for event, label in EVENTS:
        active = _scan_dir(sd, event)
        disabled = _scan_dir(dd, event)
        out.append(
            EventState(
                event=event,
                label=label,
                enabled=active is not None,
                active_file=active,
                disabled_file=disabled,
            )
        )
    return out


def get_state(event: str) -> EventState | None:
    for s in get_states():
        if s.event == event:
            return s
    return None


def enable(event: str) -> bool:
    """从 _disabled/ 移回 sounds/。若没有备份文件,返回 False。"""
    state = get_state(event)
    if not state:
        return False
    if state.enabled:
        return True
    if not state.disabled_file:
        return False
    target = sounds_dir() / state.disabled_file.name
    sounds_dir().mkdir(parents=True, exist_ok=True)
    shutil.move(str(state.disabled_file), str(target))
    return True


def disable(event: str) -> bool:
    """把 sounds/<event>.* 移到 _disabled/。"""
    state = get_state(event)
    if not state or not state.active_file:
        return True  # 已经禁用
    disabled_dir().mkdir(parents=True, exist_ok=True)
    target = disabled_dir() / state.active_file.name
    # 如果 _disabled/ 已有同名文件,先覆盖
    if target.exists():
        target.unlink()
    shutil.move(str(state.active_file), str(target))
    return True


def replace(event: str, src: Path) -> Path:
    """将 src 复制为 sounds/<event>.<ext>,自动以源文件后缀命名。
    会先删除 sounds/ 下所有同 event 的旧文件(任意扩展名)。
    返回新文件路径。"""
    src = Path(src)
    if not src.is_file():
        raise FileNotFoundError(src)
    ext = src.suffix.lower().lstrip(".")
    if ext not in SUPPORTED_EXTS:
        raise ValueError(f"不支持的格式: .{ext}")
    sounds_dir().mkdir(parents=True, exist_ok=True)
    # 清理同 event 的旧文件(避免 wav/mp3 同时存在被优先级冲突)
    for old_ext in SUPPORTED_EXTS:
        old = sounds_dir() / f"{event}.{old_ext}"
        if old.exists():
            old.unlink()
    target = sounds_dir() / f"{event}.{ext}"
    shutil.copy2(str(src), str(target))
    return target


def _find_bash() -> str | None:
    """优先 PATH 中的 bash;否则尝试 Git Bash 常见安装路径。"""
    found = shutil.which("bash")
    if found:
        return found
    candidates = [
        r"C:\Program Files\Git\bin\bash.exe",
        r"C:\Program Files (x86)\Git\bin\bash.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Git\bin\bash.exe"),
        os.path.expandvars(r"%USERPROFILE%\scoop\apps\git\current\bin\bash.exe"),
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


def _play_via_powershell(sound_file: Path) -> bool:
    """直接调用 PowerShell 播放音频,逻辑与 play-sound.sh 保持一致。"""
    win_path = str(sound_file).replace("'", "''")
    ext = sound_file.suffix.lower().lstrip(".")
    if ext == "wav":
        ps_cmd = f"(New-Object Media.SoundPlayer '{win_path}').Play()"
    else:
        ps_cmd = (
            "Add-Type -AssemblyName presentationCore;"
            "$p=New-Object System.Windows.Media.MediaPlayer;"
            f"$p.Open([Uri]::new('{win_path}'));"
            "$p.Play();"
            "$end=(Get-Date).AddSeconds(15);"
            "while((Get-Date) -lt $end -and "
            "(-not $p.NaturalDuration.HasTimeSpan -or "
            "$p.Position -lt $p.NaturalDuration.TimeSpan))"
            "{Start-Sleep -Milliseconds 200}"
        )
    try:
        subprocess.Popen(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return True
    except (FileNotFoundError, OSError):
        return False


def play(event: str) -> bool:
    """试听事件音效。
    1) 优先用 bash 调用 play-sound.sh(行为与 hook 完全一致);
    2) 找不到 bash 或脚本时,直接用 PowerShell 播放对应音频文件。
    返回 False 仅当两条路径都失败(例如音效文件不存在)。"""
    state = get_state(event)
    sound_file = state.active_file if state else None

    script = play_script()
    bash_exe = _find_bash()
    if script.exists() and bash_exe:
        try:
            subprocess.Popen(
                [bash_exe, str(script), event],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return True
        except (FileNotFoundError, OSError):
            pass

    if sound_file and sound_file.is_file():
        return _play_via_powershell(sound_file)
    return False
