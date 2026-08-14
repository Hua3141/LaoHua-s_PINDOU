"""窗口图标工具模块"""

import os
import sys


def get_icon_path() -> str:
    """
    获取 win.ico 图标的绝对路径
    
    Returns:
        图标路径，不存在则返回 None
    """
    try:
        if getattr(sys, 'frozen', False):
            # PyInstaller 打包后，资源在 exe 所在目录
            base_dir = os.path.dirname(sys.executable)
        else:
            # 从 Src/gui/icon_utils.py 向上两级到项目根目录
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        icon_path = os.path.join(base_dir, 'win.ico')
        if os.path.exists(icon_path):
            return icon_path
    except Exception:
        pass
    return None


def set_window_icon(window) -> bool:
    """
    设置窗口图标
    
    Args:
        window: tkinter 窗口对象（Tk 或 Toplevel）
    
    Returns:
        是否设置成功
    """
    icon_path = get_icon_path()
    if not icon_path:
        return False
    
    try:
        window.iconbitmap(icon_path)
        return True
    except Exception:
        return False


def set_taskbar_icon(app_id: str = 'PINDOU.PerlerBeadGenerator') -> bool:
    """
    设置 Windows 任务栏图标分组 ID
    
    调用 SetCurrentProcessExplicitAppUserModelID，避免任务栏显示为 python.exe，
    让任务栏正确显示程序自身图标。
    
    Args:
        app_id: 应用唯一标识
    
    Returns:
        是否设置成功
    """
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        return True
    except Exception:
        return False
