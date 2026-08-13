"""拼豆模板生成器主入口"""

import os
import sys
import tkinter as tk
from Src.gui import PerlerBeadGUI


def main():
    """主函数"""
    # 设置工作目录为程序所在目录，确保打包后能正确读取相对路径资源
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后的可执行文件
        os.chdir(os.path.dirname(sys.executable))
    else:
        # 普通 Python 运行
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    root = tk.Tk()
    app = PerlerBeadGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
