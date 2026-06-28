#!/bin/bash
# Claude Code 自定义音效播放器
# 用法: play-sound.sh <event>
#
# 约定: 在 ~/.claude/sounds/ 下放 <event>.<ext> 即可生效
#   支持的事件名:
#     session-start | stop | notification | permission | prompt-submit | post-tool-use
#   支持的扩展名(按优先级): wav > mp3 > m4a > wma > aac > flac > ogg
#
# 找不到文件 → 静音(不播放任何声音)
# 自定义目录: 设置环境变量 CLAUDE_SOUND_DIR

EVENT="${1:-default}"
SOUND_DIR="${CLAUDE_SOUND_DIR:-$HOME/.claude/sounds}"

SOUND_FILE=""
for ext in wav mp3 m4a wma aac flac ogg; do
    candidate="$SOUND_DIR/$EVENT.$ext"
    if [ -f "$candidate" ]; then
        SOUND_FILE="$candidate"
        break
    fi
done

[ -z "$SOUND_FILE" ] && exit 0

if command -v cygpath >/dev/null 2>&1; then
    WIN_PATH=$(cygpath -w "$SOUND_FILE")
else
    WIN_PATH="$SOUND_FILE"
fi

EXT_LOWER=$(echo "${SOUND_FILE##*.}" | tr '[:upper:]' '[:lower:]')

# 生成临时 .ps1 脚本
PS1_FILE="$(mktemp /tmp/play-sound-XXXXXX.ps1)"

if [ "$EXT_LOWER" = "wav" ]; then
    cat > "$PS1_FILE" <<INNEREOF
(New-Object Media.SoundPlayer '$WIN_PATH').Play()
Start-Sleep -Seconds 3
INNEREOF
else
    cat > "$PS1_FILE" <<INNEREOF
Add-Type -AssemblyName presentationCore
\$p = New-Object System.Windows.Media.MediaPlayer
\$p.Open([Uri]::new('$WIN_PATH'))
\$p.Play()
\$end = (Get-Date).AddSeconds(15)
while ((Get-Date) -lt \$end -and (-not \$p.NaturalDuration.HasTimeSpan -or \$p.Position -lt \$p.NaturalDuration.TimeSpan)) {
    Start-Sleep -Milliseconds 200
}
INNEREOF
fi

PS1_WIN=$(cygpath -w "$PS1_FILE")

# 用 wscript + VBScript 包装启动 PowerShell，彻底避免窗口闪现
# PowerShell -WindowStyle Hidden 有已知 bug：启动瞬间窗口会闪一帧
VBS_FILE="$(mktemp /tmp/play-sound-XXXXXX.vbs)"
cat > "$VBS_FILE" <<VBSEOF
Set sh = CreateObject("WScript.Shell")
sh.Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File ""${PS1_WIN}""", 0, True
VBSEOF

VBS_WIN=$(cygpath -w "$VBS_FILE")

# 后台异步，不阻塞 hook 返回
wscript "$VBS_WIN" >/dev/null 2>&1 &
disown 2>/dev/null

# 延迟清理临时文件
(sleep 30 && rm -f "$PS1_FILE" "$VBS_FILE") >/dev/null 2>&1 &
disown 2>/dev/null
exit 0
