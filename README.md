<div align="center">

# Claude Code 音效管理器

[English](README.en.md)

**给 Claude Code 加事件音效的 Windows 桌面小工具。** 通过 hooks 机制，在会话启动、任务完成、等待输入、工具调用等时刻播放自定义音效。

<sub>// 一键安装 · 6 事件独立开关 · 音效可替换 · 单文件 exe</sub>

<br />

![Python](https://img.shields.io/badge/Python-tkinter-3776ab?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Windows-ClaudeSounds-0078d4?logo=windows&logoColor=white)
![Claude Code](https://img.shields.io/badge/Claude%20Code-hooks-d97757)
![License](https://img.shields.io/badge/License-MIT-green)

</div>

---

## 功能

- 一键安装/卸载(自动写入 `~/.claude/settings.json`)
- 6 个事件独立开关(单击启用/禁用)
- 替换音效文件、试听
- 自带 6 个默认音效(notificationsounds.com,CC-BY 协议)

## 安装(给最终用户)

下载发行版的 `ClaudeSounds.exe`,双击运行 → 点「安装」 → 重启 Claude Code。

需要 Git Bash(`bash` 命令在 PATH 中) —— 安装 Claude Code 时通常已经带了。

## 事件清单

| 事件 | 触发时机 |
|---|---|
| `session-start` | 会话启动/恢复 |
| `stop` | Claude 完成回答(最常用) |
| `notification` | 等待用户输入 |
| `permission` | 请求权限确认 |
| `prompt-submit` | 用户提交提示词 |
| `post-tool-use` | 每次工具调用后(高频,建议禁用) |

## 从源码运行

```bash
uv run python -m claude_sounds
```

## 打包成 exe

```bash
uv sync --group dev
build.bat
```

产物在 `dist\ClaudeSounds.exe`,单文件 ~10-15MB。

## 工作原理

1. 复制 `play-sound.sh` 到 `~/.claude/scripts/`
2. 复制默认音效到 `~/.claude/sounds/`
3. 在 `~/.claude/settings.json` 的 `hooks` 字段为 6 个事件各注册一条 `bash ~/.claude/scripts/play-sound.sh <event>` 命令
4. Claude Code 触发对应事件时执行脚本 → 调 PowerShell 播放 `~/.claude/sounds/<event>.<ext>`
5. 单事件"禁用" = 把文件移到 `~/.claude/sounds/_disabled/`
6. 整体"禁用 Hooks" = 从 `settings.json` 移除注册项(脚本和音效保留)

## 卸载

GUI 内点「卸载」即可。会问要不要保留 `~/.claude/sounds/` 目录。

## 项目结构

```
claude-sounds/
├── claude_sounds/        # Python 包
│   ├── __init__.py       # 事件常量
│   ├── __main__.py       # 入口
│   ├── gui.py            # tkinter UI
│   ├── manager.py        # 事件状态管理
│   ├── installer.py      # 部署/注册 hooks
│   └── paths.py          # 路径工具
├── assets/
│   ├── default_sounds/   # 默认音效
│   └── scripts/
│       └── play-sound.sh # hook 调用的播放脚本
├── pyproject.toml
├── build.bat
└── README.md
```

## 许可

代码: MIT
默认音效: CC-BY (来源 notificationsounds.com)
