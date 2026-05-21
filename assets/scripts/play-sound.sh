#!/bin/bash
# Claude Code 自定义音效播放器
# 用法: play-sound.sh <event>
#
# 约定: 在 ~/.claude/sounds/ 下放 <event>.<ext> 即可生效
#   支持的事件名:
#     session-start | stop | notification | permission | prompt-submit | post-tool-use
#   支持的扩展名(按优先级): wav > mp3 > m4a > wma > aac > flac > ogg
#
# 示例:
#   ~/.claude/sounds/stop.wav         → Claude 完成回答时播放
#   ~/.claude/sounds/notification.mp3 → 等待输入时播放
#
# 找不到文件 → 静音(不播放任何声音)
# 自定义目录: 设置环境变量 CLAUDE_SOUND_DIR

EVENT="${1:-default}"
SOUND_DIR="${CLAUDE_SOUND_DIR:-$HOME/.claude/sounds}"

# 按优先级查找音频文件
SOUND_FILE=""
for ext in wav mp3 m4a wma aac flac ogg; do
    candidate="$SOUND_DIR/$EVENT.$ext"
    if [ -f "$candidate" ]; then
        SOUND_FILE="$candidate"
        break
    fi
done

# 没找到 → 静音退出
[ -z "$SOUND_FILE" ] && exit 0

# 转 Windows 路径(Git Bash 自带 cygpath)
if command -v cygpath >/dev/null 2>&1; then
    WIN_PATH=$(cygpath -w "$SOUND_FILE")
else
    WIN_PATH="$SOUND_FILE"
fi

# PowerShell 单引号字符串中转义单引号
WIN_PATH_PS="${WIN_PATH//\'/\'\'}"

EXT_LOWER=$(echo "${SOUND_FILE##*.}" | tr '[:upper:]' '[:lower:]')

if [ "$EXT_LOWER" = "wav" ]; then
    # SoundPlayer 最轻量,异步播放
    PS_CMD="(New-Object Media.SoundPlayer '$WIN_PATH_PS').Play()"
else
    # 非 WAV 用 MediaPlayer,Open 后需保活进程直到播放完
    PS_CMD="Add-Type -AssemblyName presentationCore;\$p=New-Object System.Windows.Media.MediaPlayer;\$p.Open([Uri]::new('$WIN_PATH_PS'));\$p.Play();\$end=(Get-Date).AddSeconds(15);while((Get-Date) -lt \$end -and (-not \$p.NaturalDuration.HasTimeSpan -or \$p.Position -lt \$p.NaturalDuration.TimeSpan)){Start-Sleep -Milliseconds 200}"
fi

# 后台异步,不阻塞 hook 返回
powershell -NoProfile -WindowStyle Hidden -Command "$PS_CMD" >/dev/null 2>&1 &
disown 2>/dev/null
exit 0
