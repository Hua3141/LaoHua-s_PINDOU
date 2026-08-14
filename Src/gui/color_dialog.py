"""调色对话框模块"""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from ..processing.color_adjuster import ColorAdjuster
from .icon_utils import set_window_icon


class ColorAdjustmentDialog:
    """颜色调整对话框"""
    
    def __init__(self, parent, original_image):
        """
        初始化调色对话框
        
        Args:
            parent: 父窗口
            original_image: 原始PIL图像
        """
        self.parent = parent
        self.original_image = original_image.copy().convert('RGB')
        # 创建预览用的缩略图，提高实时预览性能
        self.preview_image = self._create_preview_image(self.original_image)
        self.adjusted_image = self.original_image.copy()
        self.preview_adjusted = self.preview_image.copy()
        self.color_adjuster = ColorAdjuster()
        self.result = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("图像调色")
        self.dialog.geometry("950x850")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 设置窗口图标
        set_window_icon(self.dialog)
        
        self.setup_ui()
        self.update_preview()
    
    def _create_preview_image(self, image, max_size=350):
        """
        创建预览用的缩略图
        
        Args:
            image: 原始图像
            max_size: 最大边长
        
        Returns:
            缩略图
        """
        img = image.copy()
        img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        return img
    
    def setup_ui(self):
        """设置UI"""
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 预览区域
        preview_frame = ttk.LabelFrame(main_frame, text="预览", padding="10")
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 原始图像预览
        original_frame = ttk.Frame(preview_frame)
        original_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        ttk.Label(original_frame, text="原始图像").pack()
        self.original_canvas = tk.Canvas(original_frame, width=350, height=350, bg="white", relief=tk.SUNKEN, borderwidth=2)
        self.original_canvas.pack(fill=tk.BOTH, expand=True)
        
        # 调整后图像预览
        adjusted_frame = ttk.Frame(preview_frame)
        adjusted_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        ttk.Label(adjusted_frame, text="调色后预览").pack()
        self.adjusted_canvas = tk.Canvas(adjusted_frame, width=350, height=350, bg="white", relief=tk.SUNKEN, borderwidth=2)
        self.adjusted_canvas.pack(fill=tk.BOTH, expand=True)
        
        # 控制面板
        control_frame = ttk.LabelFrame(main_frame, text="调整参数", padding="10")
        control_frame.pack(fill=tk.X, pady=5)
        
        # 参数配置（两列布局）
        self.sliders = {}
        slider_configs = [
            ('brightness', '亮度', 0.0, 3.0, 1.0, 0.1),
            ('contrast', '对比度', 0.0, 3.0, 1.0, 0.1),
            ('highlights', '高光', -1.0, 1.0, 0.0, 0.05),
            ('shadows', '阴影', -1.0, 1.0, 0.0, 0.05),
            ('saturation', '饱和度', 0.0, 3.0, 1.0, 0.1),
            ('vibrance', '自然饱和度', -1.0, 1.0, 0.0, 0.05),
            ('sharpness', '锐度', 0.0, 3.0, 1.0, 0.1),
            ('vignette', '暗角', 0.0, 1.0, 0.0, 0.05),
            ('temperature', '色温', -1.0, 1.0, 0.0, 0.05),
            ('hue', '全局色相', -0.5, 0.5, 0.0, 0.05),
            ('hue_red', '红色相', -0.5, 0.5, 0.0, 0.05),
            ('hue_green', '绿色相', -0.5, 0.5, 0.0, 0.05),
            ('hue_blue', '蓝色相', -0.5, 0.5, 0.0, 0.05),
        ]
        
        for i, (key, label, min_val, max_val, default, step) in enumerate(slider_configs):
            # 两列布局：每列包含 标签 | 滑块 | 输入框
            row = i // 2
            col_base = (i % 2) * 4
            
            ttk.Label(control_frame, text=f"{label}:", width=8).grid(
                row=row, column=col_base, sticky=tk.W, padx=5, pady=3)
            
            value_var = tk.DoubleVar(value=default)
            entry_var = tk.StringVar(value=f"{default:.2f}")
            
            # 滑块
            slider = ttk.Scale(control_frame, from_=min_val, to=max_val, orient=tk.HORIZONTAL,
                             variable=value_var, length=250,
                             command=lambda v, k=key: self._on_slider_change(v, k))
            slider.grid(row=row, column=col_base + 1, sticky=tk.EW, padx=5, pady=3)
            
            # 数字输入框
            entry = ttk.Entry(control_frame, textvariable=entry_var, width=7, justify=tk.CENTER)
            entry.grid(row=row, column=col_base + 2, sticky=tk.W, padx=5, pady=3)
            entry.bind('<Return>', lambda e, k=key: self._on_entry_confirm(k))
            entry.bind('<FocusOut>', lambda e, k=key: self._on_entry_confirm(k))
            
            self.sliders[key] = {
                'var': value_var,
                'entry_var': entry_var,
                'min': min_val,
                'max': max_val,
                'step': step
            }
        
        # 让两列滑块可以扩展
        control_frame.columnconfigure(1, weight=1)
        control_frame.columnconfigure(5, weight=1)
        
        # 按钮区域
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        # 实时预览选项
        self.live_preview_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(button_frame, text="实时预览", variable=self.live_preview_var).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="重置", command=self.reset).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=self.cancel).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="确定调色", command=self.confirm).pack(side=tk.RIGHT, padx=5)
    
    def _on_slider_change(self, value, key):
        """滑块值改变时的回调"""
        # 根据步长取整
        step = self.sliders[key]['step']
        val = round(float(value) / step) * step
        val = max(self.sliders[key]['min'], min(self.sliders[key]['max'], val))
        
        self.sliders[key]['var'].set(val)
        self._update_parameter_and_preview(key)
    
    def _on_entry_confirm(self, key):
        """输入框确认时的回调"""
        try:
            val = float(self.sliders[key]['entry_var'].get())
            val = max(self.sliders[key]['min'], min(self.sliders[key]['max'], val))
            
            # 根据步长取整
            step = self.sliders[key]['step']
            val = round(val / step) * step
            
            self.sliders[key]['var'].set(val)
            self._update_parameter_and_preview(key)
        except ValueError:
            # 如果输入无效，恢复到当前值
            self._update_entry_text(key)
    
    def _update_parameter_and_preview(self, key):
        """更新参数和预览"""
        self._update_entry_text(key)
        
        # 更新颜色调整器参数
        params = {k: self.sliders[k]['var'].get() for k in self.sliders}
        self.color_adjuster.set_parameters(**params)
        
        # 如果开启实时预览，则更新预览
        if self.live_preview_var.get():
            self.update_preview()
    
    def _update_entry_text(self, key):
        """更新输入框显示文本"""
        val = self.sliders[key]['var'].get()
        self.sliders[key]['entry_var'].set(f"{val:.2f}")
    
    def update_preview(self):
        """更新预览图像"""
        # 使用缩略图进行实时预览
        self.preview_adjusted = self.color_adjuster.adjust(self.preview_image)
        
        # 显示原始图像
        self._show_image(self.preview_image, self.original_canvas)
        
        # 显示调整后图像
        self._show_image(self.preview_adjusted, self.adjusted_canvas)
    
    def _show_image(self, image, canvas):
        """在画布上显示图像"""
        try:
            img = image.copy()
            img.thumbnail((350, 350), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            
            canvas.delete("all")
            x = (350 - img.width) // 2
            y = (350 - img.height) // 2
            canvas.create_image(x, y, anchor=tk.NW, image=photo)
            canvas.image = photo
        except Exception as e:
            print(f"显示图像失败: {str(e)}")
    
    def reset(self):
        """重置所有参数"""
        self.color_adjuster.reset()
        default_one_params = {'brightness', 'contrast', 'saturation', 'sharpness'}
        for key, info in self.sliders.items():
            if key in default_one_params:
                info['var'].set(1.0)
            else:
                info['var'].set(0.0)
            self._update_entry_text(key)
        self.update_preview()
    
    def confirm(self):
        """确定调色：应用调整并关闭对话框"""
        # 使用完整分辨率图像应用调色
        self.adjusted_image = self.color_adjuster.adjust(self.original_image)
        self.result = self.adjusted_image
        self.dialog.destroy()
    
    def cancel(self):
        """取消并关闭对话框"""
        self.result = None
        self.dialog.destroy()
    
    def show(self):
        """
        显示对话框并等待结果
        
        Returns:
            调整后的图像，如果取消则返回None
        """
        self.parent.wait_window(self.dialog)
        return self.result
