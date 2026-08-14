"""裁剪旋转对话框模块"""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from .icon_utils import set_window_icon


class CropRotateDialog:
    """图像裁剪与旋转对话框"""
    
    def __init__(self, parent, image):
        """
        初始化裁剪旋转对话框
        
        Args:
            parent: 父窗口
            image: 原始PIL图像
        """
        self.parent = parent
        self.original_image = image.copy().convert('RGB')
        self.work_image = self.original_image.copy()
        self.crop_box = None  # (x1, y1, x2, y2) in work_image coordinates
        self.result = None
        
        # 拖拽状态
        self._drag_start = None
        self._drag_rect = None
        
        # 预览画布配置
        self.canvas_size = 450
        self.preview_image = None
        self.display_offset = (0, 0)
        self.display_scale = 1.0
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("裁剪旋转")
        self.dialog.geometry("950x750")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 设置窗口图标
        set_window_icon(self.dialog)
        
        self.setup_ui()
        self.update_preview()
    
    def setup_ui(self):
        """设置UI界面"""
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧预览区域
        preview_frame = ttk.LabelFrame(main_frame, text="预览（拖动鼠标框选裁剪区域）", padding="10")
        preview_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        self.canvas = tk.Canvas(preview_frame, width=self.canvas_size, height=self.canvas_size,
                               bg="gray", relief=tk.SUNKEN, borderwidth=2)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        
        # 右侧控制面板
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=10)
        
        # 旋转与翻转
        rotate_frame = ttk.LabelFrame(control_frame, text="旋转与翻转", padding="10")
        rotate_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(rotate_frame, text="水平翻转", command=self._flip_horizontal).pack(fill=tk.X, pady=2)
        ttk.Button(rotate_frame, text="垂直翻转", command=self._flip_vertical).pack(fill=tk.X, pady=2)
        ttk.Button(rotate_frame, text="左旋 90°", command=self._rotate_90_ccw).pack(fill=tk.X, pady=2)
        ttk.Button(rotate_frame, text="右旋 90°", command=self._rotate_90_cw).pack(fill=tk.X, pady=2)
        ttk.Button(rotate_frame, text="旋转 180°", command=self._rotate_180).pack(fill=tk.X, pady=2)
        
        # 裁剪操作
        crop_frame = ttk.LabelFrame(control_frame, text="裁剪", padding="10")
        crop_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(crop_frame, text="应用裁剪", command=self._apply_crop).pack(fill=tk.X, pady=2)
        ttk.Button(crop_frame, text="清除选区", command=self._clear_crop).pack(fill=tk.X, pady=2)
        
        # 信息显示
        info_frame = ttk.LabelFrame(control_frame, text="当前尺寸", padding="10")
        info_frame.pack(fill=tk.X, pady=5)
        
        self.info_var = tk.StringVar(value=f"{self.work_image.width} x {self.work_image.height}")
        ttk.Label(info_frame, textvariable=self.info_var).pack()
        
        # 按钮区域
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(fill=tk.X, pady=20)
        
        ttk.Button(button_frame, text="重置", command=self.reset).pack(fill=tk.X, pady=2)
        ttk.Button(button_frame, text="取消", command=self.cancel).pack(fill=tk.X, pady=2)
        ttk.Button(button_frame, text="确定", command=self.confirm).pack(fill=tk.X, pady=2)
    
    def _create_preview_image(self, image):
        """创建预览用的缩略图"""
        img = image.copy()
        img.thumbnail((self.canvas_size, self.canvas_size), Image.Resampling.LANCZOS)
        return img
    
    def _image_to_canvas_coord(self, x, y):
        """将图像坐标转换为画布坐标"""
        offset_x, offset_y = self.display_offset
        scale = self.display_scale
        return offset_x + x * scale, offset_y + y * scale
    
    def _canvas_to_image_coord(self, cx, cy):
        """将画布坐标转换为图像坐标"""
        offset_x, offset_y = self.display_offset
        scale = self.display_scale
        x = (cx - offset_x) / scale
        y = (cy - offset_y) / scale
        return max(0, min(self.work_image.width, x)), max(0, min(self.work_image.height, y))
    
    def update_preview(self):
        """更新预览图像"""
        self.canvas.delete("all")
        
        # 创建缩略图
        thumb = self._create_preview_image(self.work_image)
        self.preview_image = thumb
        
        # 计算显示偏移和缩放
        offset_x = (self.canvas_size - thumb.width) // 2
        offset_y = (self.canvas_size - thumb.height) // 2
        self.display_offset = (offset_x, offset_y)
        self.display_scale = thumb.width / self.work_image.width
        
        # 显示图像
        photo = ImageTk.PhotoImage(thumb)
        self.canvas.create_image(offset_x, offset_y, anchor=tk.NW, image=photo)
        self.canvas.image = photo
        
        # 绘制裁剪框
        if self.crop_box is not None:
            x1, y1, x2, y2 = self.crop_box
            cx1, cy1 = self._image_to_canvas_coord(x1, y1)
            cx2, cy2 = self._image_to_canvas_coord(x2, y2)
            
            # 确保顺序正确
            cx1, cx2 = min(cx1, cx2), max(cx1, cx2)
            cy1, cy2 = min(cy1, cy2), max(cy1, cy2)
            
            self.canvas.create_rectangle(
                cx1, cy1, cx2, cy2,
                outline="red", width=2,
                stipple="gray50", fill=""
            )
        
        # 更新尺寸信息
        self.info_var.set(f"{self.work_image.width} x {self.work_image.height}")
    
    def _on_mouse_down(self, event):
        """鼠标按下开始拖拽"""
        self._drag_start = (event.x, event.y)
        if self._drag_rect is not None:
            self.canvas.delete(self._drag_rect)
            self._drag_rect = None
    
    def _on_mouse_drag(self, event):
        """鼠标拖拽更新选区"""
        if self._drag_start is None:
            return
        
        x1, y1 = self._drag_start
        x2, y2 = event.x, event.y
        
        if self._drag_rect is not None:
            self.canvas.delete(self._drag_rect)
        
        self._drag_rect = self.canvas.create_rectangle(
            x1, y1, x2, y2,
            outline="red", width=2,
            stipple="gray50", fill=""
        )
    
    def _on_mouse_up(self, event):
        """鼠标释放确定选区"""
        if self._drag_start is None:
            return
        
        x1, y1 = self._drag_start
        x2, y2 = event.x, event.y
        self._drag_start = None
        
        if self._drag_rect is not None:
            self.canvas.delete(self._drag_rect)
            self._drag_rect = None
        
        # 忽略过小的选区
        if abs(x2 - x1) < 5 or abs(y2 - y1) < 5:
            self.crop_box = None
            self.update_preview()
            return
        
        # 转换为图像坐标
        ix1, iy1 = self._canvas_to_image_coord(x1, y1)
        ix2, iy2 = self._canvas_to_image_coord(x2, y2)
        
        # 确保顺序正确并裁剪到图像范围
        ix1, ix2 = max(0, min(ix1, ix2)), min(self.work_image.width, max(ix1, ix2))
        iy1, iy2 = max(0, min(iy1, iy2)), min(self.work_image.height, max(iy1, iy2))
        
        if ix2 - ix1 > 5 and iy2 - iy1 > 5:
            self.crop_box = (int(ix1), int(iy1), int(ix2), int(iy2))
        else:
            self.crop_box = None
        
        self.update_preview()
    
    def _apply_crop(self):
        """应用裁剪"""
        if self.crop_box is None:
            return
        
        x1, y1, x2, y2 = self.crop_box
        self.work_image = self.work_image.crop((x1, y1, x2, y2))
        self.crop_box = None
        self.update_preview()
    
    def _clear_crop(self):
        """清除裁剪选区"""
        self.crop_box = None
        self.update_preview()
    
    def _flip_horizontal(self):
        """水平翻转"""
        self.work_image = self.work_image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        self.crop_box = None
        self.update_preview()
    
    def _flip_vertical(self):
        """垂直翻转"""
        self.work_image = self.work_image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        self.crop_box = None
        self.update_preview()
    
    def _rotate_90_cw(self):
        """顺时针旋转90度"""
        self.work_image = self.work_image.transpose(Image.Transpose.ROTATE_270)
        self.crop_box = None
        self.update_preview()
    
    def _rotate_90_ccw(self):
        """逆时针旋转90度"""
        self.work_image = self.work_image.transpose(Image.Transpose.ROTATE_90)
        self.crop_box = None
        self.update_preview()
    
    def _rotate_180(self):
        """旋转180度"""
        self.work_image = self.work_image.transpose(Image.Transpose.ROTATE_180)
        self.crop_box = None
        self.update_preview()
    
    def reset(self):
        """重置所有操作"""
        self.work_image = self.original_image.copy()
        self.crop_box = None
        self.update_preview()
    
    def confirm(self):
        """确认并返回结果"""
        self._apply_crop()
        self.result = self.work_image
        self.dialog.destroy()
    
    def cancel(self):
        """取消操作"""
        self.result = None
        self.dialog.destroy()
    
    def show(self):
        """
        显示对话框并等待结果
        
        Returns:
            处理后的图像，取消则返回None
        """
        self.parent.wait_window(self.dialog)
        return self.result
