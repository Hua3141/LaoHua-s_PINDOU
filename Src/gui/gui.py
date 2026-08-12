"""拼豆模板生成器GUI模块"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import os
from .gui_helper import GUIHelper
from .gui_generator import GUIGenerator


class PerlerBeadGUI:
    """拼豆模板生成器GUI界面"""
    
    def __init__(self, root):
        """初始化GUI"""
        self.root = root
        self.root.title("拼豆模板生成器 - MARD色彩系统")
        self.root.geometry("900x900")
        
        self.input_dir = "Data_Waiting"
        self.output_dir = "Result"
        self.color_csv = "Colour/MARD_Color.csv"
        self.generator = None
        self.current_image_path = None
        self.adjusted_image = None
        self.original_aspect_ratio = None
        self._updating_ratio = False
        
        self.helper = GUIHelper(self)
        self.generator_helper = GUIGenerator(self)
        self.setup_ui()
        
    def setup_ui(self):
        """设置UI界面"""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        self._create_settings_panel(main_frame)
        self._create_file_panel(main_frame)
        self._create_button_panel(main_frame)
        self._create_preview_panel(main_frame)
        self._create_status_bar(main_frame)
        self._create_log_panel(main_frame)
        
    def _create_settings_panel(self, parent):
        """创建参数设置面板"""
        frame = ttk.LabelFrame(parent, text="参数设置", padding="10")
        frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(frame, text="模板宽度:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.width_var = tk.IntVar(value=50)
        self.width_spinbox = ttk.Spinbox(frame, from_=10, to=200, textvariable=self.width_var, width=10)
        self.width_spinbox.grid(row=0, column=1, sticky=tk.W, padx=5)
        self.width_var.trace_add('write', self._on_width_change)
        
        ttk.Label(frame, text="模板高度:").grid(row=0, column=2, sticky=tk.W, padx=5)
        self.height_var = tk.IntVar(value=50)
        self.height_spinbox = ttk.Spinbox(frame, from_=10, to=200, textvariable=self.height_var, width=10)
        self.height_spinbox.grid(row=0, column=3, sticky=tk.W, padx=5)
        self.height_var.trace_add('write', self._on_height_change)
        
        self.aspect_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="保持宽高比", variable=self.aspect_var, command=self._on_aspect_toggle).grid(row=0, column=4, sticky=tk.W, padx=5)
        self.aspect_var.trace_add('write', self._on_aspect_trace)
        
        self.auto_crop_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="自动裁剪白边", variable=self.auto_crop_var).grid(row=0, column=5, sticky=tk.W, padx=5)
        
        ttk.Label(frame, text="输出分辨率:").grid(row=0, column=6, sticky=tk.W, padx=5)
        self.bead_size_var = tk.IntVar(value=25)
        ttk.Spinbox(frame, from_=15, to=50, textvariable=self.bead_size_var, width=10).grid(row=0, column=7, sticky=tk.W, padx=5)
        ttk.Label(frame, text="(像素/格)", foreground="gray").grid(row=0, column=8, sticky=tk.W, padx=2)
        
    def _create_file_panel(self, parent):
        """创建文件选择面板"""
        frame = ttk.LabelFrame(parent, text="文件选择", padding="10")
        frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(frame, text="输入图像:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.file_path_var = tk.StringVar(value="未选择文件")
        ttk.Label(frame, textvariable=self.file_path_var, foreground="blue").grid(row=0, column=1, sticky=tk.W, padx=5)
        ttk.Button(frame, text="浏览...", command=self.helper.browse_file).grid(row=0, column=2, padx=5)
        ttk.Button(frame, text="从Data_Waiting选择", command=self.helper.browse_input_dir).grid(row=0, column=3, padx=5)
        self.adjust_status_var = tk.StringVar(value="未调色")
        ttk.Label(frame, textvariable=self.adjust_status_var, foreground="green").grid(row=0, column=4, sticky=tk.W, padx=5)
        
    def _create_button_panel(self, parent):
        """创建操作按钮面板"""
        frame = ttk.Frame(parent)
        frame.grid(row=2, column=0, columnspan=2, pady=10)
        
        ttk.Button(frame, text="调色", command=self.helper.open_color_dialog).pack(side=tk.LEFT, padx=5)
        ttk.Button(frame, text="生成模板", command=self.generate_template).pack(side=tk.LEFT, padx=5)
        ttk.Button(frame, text="打开输出目录", command=self.helper.open_output_dir).pack(side=tk.LEFT, padx=5)
        ttk.Button(frame, text="查看颜色报告", command=self.helper.show_color_report).pack(side=tk.LEFT, padx=5)
        
    def _create_preview_panel(self, parent):
        """创建预览面板"""
        frame = ttk.LabelFrame(parent, text="预览", padding="10")
        frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)
        parent.rowconfigure(3, weight=1)
        
        original_frame = ttk.Frame(frame)
        original_frame.grid(row=0, column=0, padx=5, pady=5, sticky=(tk.W, tk.E, tk.N, tk.S))
        ttk.Label(original_frame, text="原始图像").pack()
        self.original_canvas = tk.Canvas(original_frame, width=300, height=300, bg="white", relief=tk.SUNKEN, borderwidth=2)
        self.original_canvas.pack()
        
        template_frame = ttk.Frame(frame)
        template_frame.grid(row=0, column=1, padx=5, pady=5, sticky=(tk.W, tk.E, tk.N, tk.S))
        ttk.Label(template_frame, text="拼豆模板").pack()
        self.template_canvas = tk.Canvas(template_frame, width=300, height=300, bg="white", relief=tk.SUNKEN, borderwidth=2)
        self.template_canvas.pack()
        
    def _create_status_bar(self, parent):
        """创建状态栏"""
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(parent, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
    def _create_log_panel(self, parent):
        """创建日志面板"""
        frame = ttk.LabelFrame(parent, text="日志", padding="5")
        frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        self.log_text = tk.Text(frame, height=8, wrap=tk.WORD)
        scrollbar = ttk.Scrollbar(frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
    def set_original_image(self, image_path):
        """
        设置原始图像并记录宽高比
        
        Args:
            image_path: 图像文件路径
        """
        try:
            img = Image.open(image_path)
            self.original_aspect_ratio = img.width / img.height
            self.current_image_path = image_path
            self.adjusted_image = None
            self.adjust_status_var.set("未调色")
            self.file_path_var.set(os.path.basename(image_path))
            
            # 根据当前宽度和宽高比自动调整高度
            if self.aspect_var.get() and self.original_aspect_ratio is not None:
                self._update_height_from_width()
            
            self.helper.show_image(image_path, self.original_canvas)
        except Exception as e:
            self.log(f"加载图像失败: {str(e)}")
    
    def _update_height_from_width(self):
        """根据宽度更新高度（保持宽高比）"""
        if self.original_aspect_ratio is None or self._updating_ratio:
            return
        
        self._updating_ratio = True
        try:
            width = self.width_var.get()
            height = round(width / self.original_aspect_ratio)
            height = max(10, min(200, height))
            self.height_var.set(height)
        except Exception:
            pass
        finally:
            self._updating_ratio = False
    
    def _update_width_from_height(self):
        """根据高度更新宽度（保持宽高比）"""
        if self.original_aspect_ratio is None or self._updating_ratio:
            return
        
        self._updating_ratio = True
        try:
            height = self.height_var.get()
            width = round(height * self.original_aspect_ratio)
            width = max(10, min(200, width))
            self.width_var.set(width)
        except Exception:
            pass
        finally:
            self._updating_ratio = False
    
    def _on_width_change(self, *args):
        """宽度变化时的回调"""
        if not self.aspect_var.get() or self.original_aspect_ratio is None:
            return
        if not self._updating_ratio:
            self._update_height_from_width()
    
    def _on_height_change(self, *args):
        """高度变化时的回调"""
        if not self.aspect_var.get() or self.original_aspect_ratio is None:
            return
        if not self._updating_ratio:
            self._update_width_from_height()
    
    def _on_aspect_toggle(self):
        """保持宽高比选项切换时的回调"""
        if self.aspect_var.get() and self.original_aspect_ratio is not None:
            self._update_height_from_width()
    
    def _on_aspect_trace(self, *args):
        """保持宽高比变量变化时的回调"""
        self._on_aspect_toggle()
    
    def log(self, message):
        """添加日志"""
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
    def generate_template(self):
        """生成拼豆模板"""
        if not self.current_image_path:
            messagebox.showwarning("警告", "请先选择图像文件！")
            return
            
        if not os.path.exists(self.color_csv):
            messagebox.showerror("错误", f"颜色配置文件 {self.color_csv} 不存在！")
            return
        
        self.generator_helper.generate_template()
