"""Claude Code 音效管理器"""

__version__ = "0.1.2"

EVENTS = [
    ("session-start", "会话启动/恢复"),
    ("stop", "Claude 完成回答"),
    ("notification", "等待用户输入"),
    ("permission", "权限请求"),
    ("prompt-submit", "用户提交提示词"),
    ("post-tool-use", "工具调用结束 (高频)"),
]

SUPPORTED_EXTS = ["wav", "mp3", "m4a", "wma", "aac", "flac", "ogg"]
