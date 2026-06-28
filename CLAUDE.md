# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 常用命令

- 安装开发依赖：`uv sync --group dev`
- 从源码启动 GUI：`uv run python -m claude_sounds`
- 运行 console script 入口：`uv run claude-sounds`
- 打包 Windows 单文件 exe：`build.bat`
- 直接执行 PyInstaller 打包：`uv run pyinstaller --noconfirm --onefile --windowed --name "ClaudeSounds" --add-data "assets/default_sounds;assets/default_sounds" --add-data "assets/scripts;assets/scripts" launcher.py`

当前仓库没有测试目录或测试配置；添加测试后优先使用项目选择的测试框架命令，并把单测命令补充回本文件。

## 项目概览

这是一个 Windows 桌面小工具，用 tkinter 管理 Claude Code hook 事件音效。最终用户运行 GUI 后，可把播放脚本、默认音效和 hooks 配置部署到 `~/.claude`，Claude Code 触发事件时再通过 Git Bash 调用 PowerShell 播放对应音频。

## 架构要点

- `claude_sounds/__main__.py` 是 `python -m claude_sounds` 入口，`pyproject.toml` 的 `claude-sounds` console script 指向 `claude_sounds.gui:main`。
- `launcher.py` 是 PyInstaller 顶层入口，避免打包后的相对导入问题；`build.bat` 会把 `assets/default_sounds` 和 `assets/scripts` 作为数据文件打进 exe。
- `claude_sounds/gui.py` 只负责 tkinter UI、用户交互和调用服务函数；安装、hook 注册、音效启停、替换和试听逻辑分别委托给 `installer` 与 `manager`。
- `claude_sounds/installer.py` 负责部署 `assets/scripts/play-sound.sh`、复制默认音效、读写 `~/.claude/settings.json` 的 `hooks` 字段，以及卸载时移除本工具注册的 hooks。识别本工具 hook 主要依赖命令字符串 `bash ~/.claude/scripts/play-sound.sh`，不要向 Claude Code hook 对象写入自定义字段。
- `claude_sounds/manager.py` 以 `~/.claude/sounds/<event>.<ext>` 表示启用，以 `~/.claude/sounds/_disabled/<event>.<ext>` 表示单事件禁用；替换音效时会清理同事件的其他扩展名，避免优先级冲突。
- `claude_sounds/paths.py` 统一处理 `CLAUDE_HOME`、`~/.claude` 子目录，以及开发模式和 PyInstaller onefile 模式下的资源根目录。
- `assets/scripts/play-sound.sh` 是 hook 实际调用的播放脚本，支持 `CLAUDE_SOUND_DIR` 覆盖音效目录，并按 `wav > mp3 > m4a > wma > aac > flac > ogg` 查找文件。
- `claude_sounds/__init__.py` 是事件列表和支持扩展名的单一来源；新增或删除事件时，需要同步检查 installer 的 `_EVENT_TO_HOOK` 映射、默认音效资源和播放脚本文档。

## 运行环境注意事项

- 项目面向 Windows；GUI 中使用 `os.startfile`，播放链路依赖 PowerShell，hook 链路默认依赖 Git Bash 的 `bash`。
- 默认写入位置是用户的 `~/.claude`，也支持通过 `CLAUDE_HOME` 改变配置根目录；播放脚本还支持 `CLAUDE_SOUND_DIR` 单独改变音效目录。
- 修改 `settings.json` hook 结构时要保持 Claude Code settings schema 兼容；历史上向 hook 对象添加非法字段会导致重启后注册项被 Claude Code 丢弃。
