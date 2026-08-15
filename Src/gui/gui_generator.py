"""GUI模板生成模块"""

import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image
from ..core.template_generator import TemplateGenerator


class GUIGenerator:
    """GUI模板生成器（支持后台线程生成与进度反馈）"""
    
    def __init__(self, gui):
        """
        初始化GUI生成器
        
        Args:
            gui: PerlerBeadGUI实例
        """
        self.gui = gui
        self._is_generating = False
        self._progress_window = None
        self._progress_var = None
        self._progress_label = None
        self._progress_bar = None
    
    def generate_template(self):
        """生成拼豆模板（后台线程执行，带进度窗口）"""
        if self._is_generating:
            messagebox.showinfo("提示", "正在生成模板，请稍候...")
            return
        
        try:
            self._is_generating = True
            self._create_progress_window()
            
            self.gui.status_var.set("正在生成模板...")
            self.gui.log("=" * 50)
            self.gui.log("开始生成拼豆模板...")
            
            width = self.gui.width_var.get()
            height = self.gui.height_var.get()
            self.gui.log(f"模板尺寸: {width} x {height}")
            
            self._update_progress(0.0, "初始化生成器...")
            self.gui.generator = TemplateGenerator(width, height, self.gui.color_csv)
            self.gui.log(f"已加载 {self.gui.generator.color_loader.get_color_count()} 种MARD颜色")
            
            # 准备通用参数
            kwargs = {
                'output_dir': self.gui.output_dir,
                'maintain_aspect': self.gui.aspect_var.get(),
                'bead_size': self.gui.bead_size_var.get(),
                'auto_crop': self.gui.auto_crop_var.get(),
                'edge_enhance': self.gui.edge_enhance_var.get(),
                'downsample_method': self.gui.downsample_var.get(),
                'colorspace': self.gui.colorspace_var.get(),
                'block_scale': int(self.gui.block_scale_var.get()),
                'dither': self.gui.dither_var.get(),
                'quantize': self.gui.quantize_var.get(),
                'quantize_colors': self.gui.quantize_colors_var.get(),
                'progress_callback': self._progress
            }
            
            # 确定生成用的图像：调色后 > 裁剪旋转后 > 原始图像
            source_image = None
            if self.gui.adjusted_image is not None:
                self.gui.log("使用调色后的图像生成模板...")
                source_image = self.gui.adjusted_image.copy()
            elif self.gui.base_image is not None:
                self.gui.log("使用裁剪旋转后的图像生成模板...")
                source_image = self.gui.base_image.copy()
            
            if source_image is not None:
                resized = self._resize_source_image(source_image)
                thread_kwargs = {**kwargs, 'image': resized}
            else:
                thread_kwargs = {**kwargs, 'image_path': self.gui.current_image_path}
            
            # 启动后台线程执行生成，避免阻塞GUI主线程
            threading.Thread(
                target=self._generate_thread,
                kwargs=thread_kwargs,
                daemon=True
            ).start()
            
        except Exception as e:
            self._is_generating = False
            self._close_progress_window()
            self.gui.status_var.set("生成失败")
            self.gui.log(f"✗ 错误: {str(e)}")
            messagebox.showerror("错误", f"生成模板失败:\n{str(e)}")
    
    def _generate_thread(self, **kwargs):
        """后台线程执行生成"""
        try:
            result = self.gui.generator.generate(**kwargs)
            self._safe_after(self._on_success, result)
        except Exception as e:
            self._safe_after(self._on_error, e)
        finally:
            self._safe_after(self._on_finish)
    
    def _safe_after(self, callback, *args):
        """安全地在主线程调度回调（兼容无 mainloop 的测试环境）"""
        try:
            self.gui.root.after(0, lambda cb=callback, a=args: cb(*a))
        except RuntimeError:
            # 测试环境未进入 mainloop，直接在当前线程调用
            try:
                callback(*args)
            except Exception:
                pass
    
    def _progress(self, value, message):
        """线程安全的进度回调（供后台线程调用）"""
        self._safe_after(self._update_progress, value, message)
    
    def _update_progress(self, value, message):
        """在主线程更新进度 UI"""
        percent = int(value * 100)
        self.gui.status_var.set(f"{message} ({percent}%)")
        self.gui.log(f"  [{percent}%] {message}")
        
        if self._progress_window and self._progress_window.winfo_exists():
            self._progress_var.set(percent)
            self._progress_label.config(text=f"{percent}% {message}")
            self._progress_window.update_idletasks()
    
    def _on_success(self, result):
        """生成成功后在主线程执行"""
        self.gui.log("✓ 模板生成完成！")
        self.gui.log(f"  - 输出目录: {result['output_dir']}")
        self.gui.log(f"  - 映射图像: {os.path.basename(result['mapped_image'])}")
        self.gui.log(f"  - 可视化模板: {os.path.basename(result['visual_template'])}")
        self.gui.log(f"  - 颜色报告: {os.path.basename(result['color_report'])}")
        self.gui.log(f"  - 使用颜色数: {len(result['color_count'])}")
        
        self.gui.helper.show_image(result['visual_template'], self.gui.template_canvas)
        self.gui.status_var.set("生成完成！")
        messagebox.showinfo("成功", "拼豆模板生成完成！")
    
    def _on_error(self, e):
        """生成失败后在主线程执行"""
        self.gui.status_var.set("生成失败")
        self.gui.log(f"✗ 错误: {str(e)}")
        messagebox.showerror("错误", f"生成模板失败:\n{str(e)}")
    
    def _on_finish(self):
        """生成结束（成功或失败）"""
        self._is_generating = False
        self._close_progress_window()
    
    def _create_progress_window(self):
        """创建进度窗口"""
        self._progress_window = tk.Toplevel(self.gui.root)
        self._progress_window.title("生成进度")
        self._progress_window.geometry("420x150")
        self._progress_window.resizable(False, False)
        self._progress_window.transient(self.gui.root)
        
        self._progress_var = tk.DoubleVar(value=0)
        
        ttk.Label(self._progress_window, text="正在生成拼豆模板，请稍候...").pack(pady=(15, 5))
        
        self._progress_bar = ttk.Progressbar(
            self._progress_window,
            variable=self._progress_var,
            maximum=100,
            length=380,
            mode='determinate'
        )
        self._progress_bar.pack(padx=20, pady=5)
        
        self._progress_label = ttk.Label(self._progress_window, text="准备...")
        self._progress_label.pack(pady=5)
        
        ttk.Button(
            self._progress_window,
            text="隐藏窗口",
            command=self._close_progress_window
        ).pack(pady=5)
        
        self._progress_window.update()
    
    def _close_progress_window(self):
        """关闭进度窗口"""
        if self._progress_window and self._progress_window.winfo_exists():
            self._progress_window.destroy()
        self._progress_window = None
        self._progress_var = None
        self._progress_label = None
        self._progress_bar = None
    
    def _resize_source_image(self, image: Image.Image) -> Image.Image:
        """调整源图像的大小"""
        target_width = self.gui.width_var.get()
        target_height = self.gui.height_var.get()
        
        # 复制图像，避免修改原始图像
        image_copy = image.copy()
        
        if self.gui.aspect_var.get():
            image_copy.thumbnail((target_width, target_height), Image.Resampling.LANCZOS)
            resized = Image.new('RGB', (target_width, target_height), (255, 255, 255))
            x = (target_width - image_copy.width) // 2
            y = (target_height - image_copy.height) // 2
            resized.paste(image_copy, (x, y))
        else:
            resized = image_copy.resize((target_width, target_height), Image.Resampling.LANCZOS)
        
        return resized
