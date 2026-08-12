"""拼豆模板生成器主入口"""

import tkinter as tk
from Src.gui import PerlerBeadGUI


def main():
    """主函数"""
    root = tk.Tk()
    app = PerlerBeadGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
