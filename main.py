"""拼豆模板生成器主入口"""

import os
import sys
import tkinter as tk
from Src.gui import PerlerBeadGUI
from Src.gui.icon_utils import set_window_icon, set_taskbar_icon


def main():
    """主函数"""
    # 设置工作目录为程序所在目录，确保打包后能正确读取相对路径资源
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后的可执行文件
        os.chdir(os.path.dirname(sys.executable))
    else:
        # 普通 Python 运行
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # 设置 Windows 任务栏图标分组 ID（必须在创建窗口前调用）
    set_taskbar_icon('PINDOU.PerlerBeadGenerator')
    
    root = tk.Tk()
    
    # 设置窗口图标
    set_window_icon(root)
    
    app = PerlerBeadGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
