"""PyInstaller onefile 打包入口 (作为顶层脚本,不能用相对导入)"""
from claude_sounds.gui import main

if __name__ == "__main__":
    main()
