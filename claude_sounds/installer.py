"""安装/卸载: 部署文件 + 注册 hooks 到 settings.json"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import EVENTS
from .paths import (
    bundled_default_sounds,
    bundled_play_script,
    claude_home,
    play_script,
    scripts_dir,
    settings_file,
    sounds_dir,
)

HOOK_MARKER = "claude-sounds"
PLAY_CMD = "bash ~/.claude/scripts/play-sound.sh"


def _hook_block(event_name: str) -> dict:
    """生成 hooks.json 风格的 hook 块。

    注意: 不要往 hook 对象里塞自定义字段。Claude Code 的 settings schema
    对 hook 对象是 additionalProperties:false,非法字段会导致整条 hook 在
    Claude Code 重新序列化 settings.json 时被丢弃(表现为重启后注册项消失)。
    本程序通过 command 字符串(PLAY_CMD)来识别自己的 hook。
    """
    block: dict = {
        "hooks": [
            {
                "type": "command",
                "command": f"{PLAY_CMD} {event_name}",
            }
        ]
    }
    if event_name == "session-start":
        block["matcher"] = "startup|resume"
    elif event_name == "notification":
        block["matcher"] = "idle_prompt"
    return block


# Claude Code hook 事件名(camelCase)
_EVENT_TO_HOOK = {
    "session-start": "SessionStart",
    "stop": "Stop",
    "notification": "Notification",
    "permission": "PermissionRequest",
    "prompt-submit": "UserPromptSubmit",
    "post-tool-use": "PostToolUse",
}


def is_installed() -> bool:
    """检测脚本是否已部署到 ~/.claude/scripts/。"""
    return play_script().exists()


def is_hooks_registered() -> bool:
    """检测 settings.json 是否包含本程序注册的任意 hook。"""
    sf = settings_file()
    if not sf.exists():
        return False
    try:
        data = json.loads(sf.read_text(encoding="utf-8"))
    except Exception:
        return False
    hooks = data.get("hooks", {})
    for arr in hooks.values():
        for group in arr or []:
            for h in group.get("hooks", []) or []:
                if h.get("_managed_by") == HOOK_MARKER:
                    return True
                if isinstance(h.get("command"), str) and PLAY_CMD in h["command"]:
                    return True
    return False


def deploy_files(overwrite_sounds: bool = False) -> None:
    """复制 play-sound.sh + 默认音效到 ~/.claude/。"""
    claude_home().mkdir(parents=True, exist_ok=True)
    scripts_dir().mkdir(parents=True, exist_ok=True)
    sounds_dir().mkdir(parents=True, exist_ok=True)

    # 部署 play-sound.sh (总是覆盖,确保最新)
    src_script = bundled_play_script()
    if src_script.exists():
        shutil.copy2(str(src_script), str(play_script()))

    # 部署默认音效(仅当对应 event 文件都不存在时复制)
    src_sounds = bundled_default_sounds()
    if src_sounds.exists():
        from .manager import get_state  # 延迟引用避免循环

        for event, _ in EVENTS:
            state = get_state(event)
            if (state and state.active_file) or (state and state.disabled_file):
                if not overwrite_sounds:
                    continue
            # 找 bundled 中对应该 event 的文件(任意扩展名)
            for ext in ("mp3", "wav", "m4a", "wma", "aac", "flac", "ogg"):
                bp = src_sounds / f"{event}.{ext}"
                if bp.is_file():
                    shutil.copy2(str(bp), str(sounds_dir() / bp.name))
                    break


def _load_settings() -> dict:
    sf = settings_file()
    if not sf.exists():
        return {}
    try:
        return json.loads(sf.read_text(encoding="utf-8"))
    except Exception:
        # 文件损坏: 抛出让 UI 处理
        raise


def _save_settings(data: dict) -> None:
    sf = settings_file()
    sf.parent.mkdir(parents=True, exist_ok=True)
    sf.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def register_hooks() -> None:
    data = _load_settings()
    hooks = data.setdefault("hooks", {})

    for event, _label in EVENTS:
        hook_event = _EVENT_TO_HOOK[event]
        arr = hooks.setdefault(hook_event, [])
        # 先剔除旧的同 marker 项,避免重复
        arr[:] = [
            g for g in arr
            if not any(
                h.get("_managed_by") == HOOK_MARKER
                or (isinstance(h.get("command"), str) and PLAY_CMD in h["command"])
                for h in (g.get("hooks") or [])
            )
        ]
        arr.append(_hook_block(event))

    _save_settings(data)


def unregister_hooks() -> None:
    data = _load_settings()
    hooks = data.get("hooks", {})
    for key in list(hooks.keys()):
        arr = hooks[key] or []
        arr[:] = [
            g for g in arr
            if not any(
                h.get("_managed_by") == HOOK_MARKER
                or (isinstance(h.get("command"), str) and PLAY_CMD in h["command"])
                for h in (g.get("hooks") or [])
            )
        ]
        if not arr:
            del hooks[key]
    if not hooks:
        data.pop("hooks", None)
    _save_settings(data)


def uninstall(remove_sounds: bool = False) -> None:
    """卸载: 取消注册 hooks,可选删除脚本 + 音效。"""
    unregister_hooks()
    if play_script().exists():
        play_script().unlink()
    if remove_sounds:
        sd = sounds_dir()
        if sd.exists():
            shutil.rmtree(sd, ignore_errors=True)
