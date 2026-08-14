"""背景去除对话框模块"""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import numpy as np
import cv2
from .icon_utils import set_window_icon


class BackgroundRemovalDialog:
    """背景去除对话框"""
    
    # 方法常量
    METHOD_OTSU = 'otsu'
    METHOD_KMEANS = 'kmeans'
    METHOD_GRABCUT = 'grabcut'
    METHOD_HANDDRAWN = 'handdrawn'
    
    def __init__(self, parent, image):
        """
        初始化背景去除对话框
        
        Args:
            parent: 父窗口
            image: 原始PIL图像
        """
        self.parent = parent
        self.original_image = image.copy().convert('RGB')
        self.work_image = np.array(self.original_image)
        self.height, self.width = self.work_image.shape[:2]
        
        # 当前最终分割掩码：0=背景，255=前景
        self.mask = np.zeros((self.height, self.width), dtype=np.uint8)
        # 算法生成的掩码
        self.algorithm_mask = np.zeros((self.height, self.width), dtype=np.uint8)
        # 手动修正蒙版：0=手动背景，255=手动前景，128=未修改（使用算法结果）
        self.manual_mask = np.full((self.height, self.width), 128, dtype=np.uint8)
        
        self.result = None
        self.current_method = self.METHOD_OTSU
        self.brush_mode = 'fg'  # 'fg'、'bg' 或 'eraser'
        self.brush_size = 15
        self.kmeans_k = 2
        self.grabcut_iter = 5
        self.show_result = False  # False=显示掩码叠加，True=显示去除结果
        
        # 绘制状态
        self._is_drawing = False
        self._last_pos = None
        
        # 显示参数
        self.canvas_size = 600
        self.display_offset = (0, 0)
        self.display_scale = 1.0
        self.preview_photo = None
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("背景去除")
        self.dialog.geometry("1100x800")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        set_window_icon(self.dialog)
        
        self.setup_ui()
        self._update_method()
    
    def setup_ui(self):
        """设置UI界面"""
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧预览区域
        preview_frame = ttk.LabelFrame(main_frame, text="预览", padding="10")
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
        
        # 方法选择
        method_frame = ttk.LabelFrame(control_frame, text="分割方法", padding="10")
        method_frame.pack(fill=tk.X, pady=5)
        
        self.method_var = tk.StringVar(value=self.METHOD_OTSU)
        methods = [
            (self.METHOD_OTSU, 'Otsu'),
            (self.METHOD_KMEANS, 'K-means'),
            (self.METHOD_GRABCUT, 'GrabCut'),
            (self.METHOD_HANDDRAWN, '纯手动'),
        ]
        for val, text in methods:
            ttk.Radiobutton(method_frame, text=text, variable=self.method_var,
                          value=val, command=self._on_method_change).pack(anchor=tk.W, pady=2)
        
        # 参数面板
        self.params_frame = ttk.LabelFrame(control_frame, text="参数", padding="10")
        self.params_frame.pack(fill=tk.X, pady=5)
        
        # K-means K值
        ttk.Label(self.params_frame, text="K-means 聚类数:").grid(row=0, column=0, sticky=tk.W, pady=3)
        self.kmeans_var = tk.IntVar(value=self.kmeans_k)
        self.kmeans_slider = ttk.Scale(self.params_frame, from_=2, to=5, orient=tk.HORIZONTAL,
                                      variable=self.kmeans_var, command=self._on_kmeans_change)
        self.kmeans_slider.grid(row=0, column=1, sticky=tk.EW, padx=5, pady=3)
        self.kmeans_label = ttk.Label(self.params_frame, text=str(self.kmeans_k))
        self.kmeans_label.grid(row=0, column=2, pady=3)
        
        # GrabCut 迭代次数
        ttk.Label(self.params_frame, text="GrabCut 迭代:").grid(row=1, column=0, sticky=tk.W, pady=3)
        self.grabcut_var = tk.IntVar(value=self.grabcut_iter)
        self.grabcut_slider = ttk.Scale(self.params_frame, from_=1, to=10, orient=tk.HORIZONTAL,
                                       variable=self.grabcut_var, command=self._on_grabcut_change)
        self.grabcut_slider.grid(row=1, column=1, sticky=tk.EW, padx=5, pady=3)
        self.grabcut_label = ttk.Label(self.params_frame, text=str(self.grabcut_iter))
        self.grabcut_label.grid(row=1, column=2, pady=3)
        
        # 手绘画笔大小
        ttk.Label(self.params_frame, text="画笔大小:").grid(row=2, column=0, sticky=tk.W, pady=3)
        self.brush_var = tk.IntVar(value=self.brush_size)
        self.brush_slider = ttk.Scale(self.params_frame, from_=3, to=50, orient=tk.HORIZONTAL,
                                     variable=self.brush_var, command=self._on_brush_change)
        self.brush_slider.grid(row=2, column=1, sticky=tk.EW, padx=5, pady=3)
        self.brush_label = ttk.Label(self.params_frame, text=str(self.brush_size))
        self.brush_label.grid(row=2, column=2, pady=3)
        
        # 画笔模式
        self.brush_mode_var = tk.StringVar(value=self.brush_mode)
        ttk.Radiobutton(self.params_frame, text="前景画笔（+）", variable=self.brush_mode_var,
                       value='fg', command=self._on_brush_mode_change).grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=2)
        ttk.Radiobutton(self.params_frame, text="背景画笔（-）", variable=self.brush_mode_var,
                       value='bg', command=self._on_brush_mode_change).grid(row=4, column=0, columnspan=2, sticky=tk.W, pady=2)
        ttk.Radiobutton(self.params_frame, text="橡皮擦（恢复算法结果）", variable=self.brush_mode_var,
                       value='eraser', command=self._on_brush_mode_change).grid(row=5, column=0, columnspan=2, sticky=tk.W, pady=2)
        
        self.params_frame.columnconfigure(1, weight=1)
        
        # 显示模式
        display_frame = ttk.LabelFrame(control_frame, text="显示", padding="10")
        display_frame.pack(fill=tk.X, pady=5)
        
        self.show_result_var = tk.BooleanVar(value=self.show_result)
        ttk.Checkbutton(display_frame, text="显示去除结果", variable=self.show_result_var,
                       command=self._on_show_result_change).pack(anchor=tk.W)
        
        # 信息
        info_frame = ttk.LabelFrame(control_frame, text="说明", padding="10")
        info_frame.pack(fill=tk.X, pady=5)
        self.info_var = tk.StringVar(value="Otsu：自动阈值分割")
        ttk.Label(info_frame, textvariable=self.info_var, wraplength=220).pack()
        
        # 按钮区域
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="重置手动修正", command=self._clear_manual).pack(fill=tk.X, pady=2)
        ttk.Button(button_frame, text="重置全部", command=self.reset).pack(fill=tk.X, pady=2)
        ttk.Button(button_frame, text="取消", command=self.cancel).pack(fill=tk.X, pady=2)
        ttk.Button(button_frame, text="确定", command=self.confirm).pack(fill=tk.X, pady=2)
    
    def _on_method_change(self):
        """方法切换回调"""
        self.current_method = self.method_var.get()
        # 切换方法时清除手动修正，避免旧修正与新算法结果冲突
        self.manual_mask.fill(128)
        self._update_info()
        self._update_method()
    
    def _update_info(self):
        """更新方法说明"""
        info_map = {
            self.METHOD_OTSU: 'Otsu：自动颜色距离阈值分割，可用手动修正细化',
            self.METHOD_KMEANS: 'K-means：Lab颜色空间聚类分割，可用手动修正细化',
            self.METHOD_GRABCUT: 'GrabCut：图割分割，可用手动修正细化',
            self.METHOD_HANDDRAWN: '纯手动：算法掩码为空，完全依赖画笔涂抹',
        }
        self.info_var.set(info_map.get(self.current_method, ''))
    
    def _on_kmeans_change(self, value):
        """K-means K值变化"""
        self.kmeans_k = int(float(value))
        self.kmeans_label.config(text=str(self.kmeans_k))
        if self.current_method == self.METHOD_KMEANS:
            self._update_method()
    
    def _on_grabcut_change(self, value):
        """GrabCut迭代变化"""
        self.grabcut_iter = int(float(value))
        self.grabcut_label.config(text=str(self.grabcut_iter))
        if self.current_method == self.METHOD_GRABCUT:
            self._update_method()
    
    def _on_brush_change(self, value):
        """画笔大小变化"""
        self.brush_size = int(float(value))
        self.brush_label.config(text=str(self.brush_size))
    
    def _on_brush_mode_change(self):
        """画笔模式变化"""
        self.brush_mode = self.brush_mode_var.get()
    
    def _on_show_result_change(self):
        """显示模式变化"""
        self.show_result = self.show_result_var.get()
        self.update_preview()
    
    def _update_method(self):
        """根据当前方法更新算法掩码，并结合手动修正生成最终掩码"""
        if self.current_method == self.METHOD_OTSU:
            self.algorithm_mask = self._segment_otsu()
        elif self.current_method == self.METHOD_KMEANS:
            self.algorithm_mask = self._segment_kmeans()
        elif self.current_method == self.METHOD_GRABCUT:
            self.algorithm_mask = self._segment_grabcut()
        elif self.current_method == self.METHOD_HANDDRAWN:
            self.algorithm_mask = np.zeros((self.height, self.width), dtype=np.uint8)
        
        self.mask = self._combine_masks()
        self.update_preview()
    
    def _combine_masks(self) -> np.ndarray:
        """
        合并算法掩码和手动修正蒙版
        
        手动修正优先级高于算法结果：
        - manual_mask == 255：强制前景
        - manual_mask == 0：强制背景
        - manual_mask == 128：使用算法结果
        """
        mask = self.algorithm_mask.copy()
        mask[self.manual_mask == 255] = 255
        mask[self.manual_mask == 0] = 0
        return mask
    
    def _segment_otsu(self) -> np.ndarray:
        """
        Otsu自动阈值分割（基于颜色距离）
        
        先根据图像边缘像素估计背景色，再计算每个像素与背景色的距离，
        最后对距离图应用Otsu阈值。这样即使前景背景亮度相近，
        只要颜色不同就能有效分割。
        """
        # 采集边缘像素估计背景色
        edge_pixels = np.concatenate([
            self.work_image[:5, :].reshape(-1, 3),
            self.work_image[-5:, :].reshape(-1, 3),
            self.work_image[:, :5].reshape(-1, 3),
            self.work_image[:, -5:].reshape(-1, 3)
        ]).astype(np.float32)
        bg_color = np.median(edge_pixels, axis=0)
        
        # 计算每个像素到背景色的欧氏距离
        dist = np.linalg.norm(self.work_image.astype(np.float32) - bg_color, axis=2)
        dist = np.clip(dist, 0, 255).astype(np.uint8)
        
        # 对距离图应用Otsu阈值：距离背景色远的为前景
        _, binary = cv2.threshold(dist, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        return self._clean_mask(binary)
    
    def _segment_kmeans(self) -> np.ndarray:
        """
        K-means颜色聚类分割（基于Lab颜色空间）
        
        在感知均匀的Lab空间聚类，比RGB更符合人眼对颜色差异的感知。
        通过边缘像素投票确定哪些聚类属于背景。
        """
        # 转换到Lab空间
        lab_image = cv2.cvtColor(self.work_image, cv2.COLOR_RGB2LAB)
        pixels = lab_image.reshape((-1, 3)).astype(np.float32)
        
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
        _, labels, centers = cv2.kmeans(pixels, self.kmeans_k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
        labels = labels.reshape(self.height, self.width)
        
        # 通过边缘像素投票确定背景类
        edge_mask = np.zeros_like(labels, dtype=bool)
        edge_mask[:5, :] = True
        edge_mask[-5:, :] = True
        edge_mask[:, :5] = True
        edge_mask[:, -5:] = True
        
        edge_labels = labels[edge_mask]
        if len(edge_labels) == 0:
            return np.full((self.height, self.width), 255, dtype=np.uint8)
        
        # 找到边缘出现最多的类作为背景
        unique, counts = np.unique(edge_labels, return_counts=True)
        bg_label = unique[np.argmax(counts)]
        
        mask = (labels != bg_label).astype(np.uint8) * 255
        return self._clean_mask(mask)
    
    def _clean_mask(self, mask: np.ndarray) -> np.ndarray:
        """
        清理掩码中的小噪点和空洞
        
        Args:
            mask: 二值掩码
        
        Returns:
            清理后的掩码
        """
        # 闭运算填充前景小空洞
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        # 开运算去除孤立噪点
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        return mask
    
    def _segment_grabcut(self) -> np.ndarray:
        """GrabCut分割"""
        mask = np.zeros((self.height, self.width), np.uint8)
        bgd_model = np.zeros((1, 65), np.float64)
        fgd_model = np.zeros((1, 65), np.float64)
        
        # 初始矩形为图像内接矩形（留边距）
        margin = 5
        rect = (margin, margin, max(1, self.width - 2 * margin), max(1, self.height - 2 * margin))
        
        try:
            cv2.grabCut(self.work_image, mask, rect, bgd_model, fgd_model,
                       self.grabcut_iter, cv2.GC_INIT_WITH_RECT)
            # 0和2为背景，1和3为前景
            result_mask = np.where((mask == 2) | (mask == 0), 0, 1).astype(np.uint8) * 255
            return result_mask
        except Exception:
            return np.full((self.height, self.width), 255, dtype=np.uint8)
    
    def _image_to_canvas_coord(self, x, y):
        """图像坐标转画布坐标"""
        offset_x, offset_y = self.display_offset
        scale = self.display_scale
        return offset_x + x * scale, offset_y + y * scale
    
    def _canvas_to_image_coord(self, cx, cy):
        """画布坐标转图像坐标"""
        offset_x, offset_y = self.display_offset
        scale = self.display_scale
        x = (cx - offset_x) / scale
        y = (cy - offset_y) / scale
        return (max(0, min(self.width - 1, x)),
                max(0, min(self.height - 1, y)))
    
    def _get_preview_image(self) -> Image.Image:
        """生成预览图像"""
        if self.show_result:
            # 显示去除背景后的结果（前景保留，背景变白）
            result = self.work_image.copy()
            bg_mask = (self.mask == 0)
            result[bg_mask] = [255, 255, 255]
            return Image.fromarray(result)
        else:
            # 显示原图叠加半透明掩码（前景绿色，背景红色）
            overlay = self.work_image.copy().astype(np.float32)
            fg_mask = (self.mask == 255)
            bg_mask = (self.mask == 0)
            overlay[fg_mask] = overlay[fg_mask] * 0.7 + np.array([0, 255, 0]) * 0.3
            overlay[bg_mask] = overlay[bg_mask] * 0.7 + np.array([255, 0, 0]) * 0.3
            overlay = np.clip(overlay, 0, 255).astype(np.uint8)
            return Image.fromarray(overlay)
    
    def update_preview(self):
        """更新画布预览"""
        self.canvas.delete("all")
        
        preview = self._get_preview_image()
        preview.thumbnail((self.canvas_size, self.canvas_size), Image.Resampling.LANCZOS)
        
        offset_x = (self.canvas_size - preview.width) // 2
        offset_y = (self.canvas_size - preview.height) // 2
        self.display_offset = (offset_x, offset_y)
        self.display_scale = preview.width / self.width
        
        self.preview_photo = ImageTk.PhotoImage(preview)
        self.canvas.create_image(offset_x, offset_y, anchor=tk.NW, image=self.preview_photo)
        self.canvas.image = self.preview_photo
    
    def _on_mouse_down(self, event):
        """鼠标按下开始绘制"""
        self._is_drawing = True
        self._last_pos = self._canvas_to_image_coord(event.x, event.y)
        self._paint_at(self._last_pos)
        self._update_mask_from_manual()
    
    def _on_mouse_drag(self, event):
        """鼠标拖拽绘制"""
        if not self._is_drawing:
            return
        current_pos = self._canvas_to_image_coord(event.x, event.y)
        self._paint_line(self._last_pos, current_pos)
        self._last_pos = current_pos
        self._update_mask_from_manual()
    
    def _on_mouse_up(self, event):
        """鼠标释放结束绘制"""
        self._is_drawing = False
        self._last_pos = None
    
    def _paint_at(self, pos):
        """在指定位置绘制圆"""
        x, y = int(pos[0]), int(pos[1])
        if self.brush_mode == 'fg':
            value = 255
        elif self.brush_mode == 'bg':
            value = 0
        else:  # eraser
            value = 128
        cv2.circle(self.manual_mask, (x, y), self.brush_size, value, -1)
    
    def _paint_line(self, pos1, pos2):
        """绘制线段"""
        x1, y1 = int(pos1[0]), int(pos1[1])
        x2, y2 = int(pos2[0]), int(pos2[1])
        if self.brush_mode == 'fg':
            value = 255
        elif self.brush_mode == 'bg':
            value = 0
        else:  # eraser
            value = 128
        cv2.line(self.manual_mask, (x1, y1), (x2, y2), value, self.brush_size * 2)
    
    def _update_mask_from_manual(self):
        """根据手动修正更新最终掩码并刷新预览"""
        self.mask = self._combine_masks()
        self.update_preview()
    
    def _clear_manual(self):
        """清除手动修正"""
        self.manual_mask.fill(128)
        self._update_mask_from_manual()
    
    def reset(self):
        """重置所有操作"""
        self.manual_mask.fill(128)
        self.current_method = self.METHOD_OTSU
        self.method_var.set(self.METHOD_OTSU)
        self._update_info()
        self._update_method()
    
    def confirm(self):
        """确认并返回结果"""
        # 找到前景区域的边界框
        ys, xs = np.where(self.mask == 255)
        if len(xs) == 0:
            # 没有前景，返回原图
            self.result = Image.fromarray(self.work_image)
            self.dialog.destroy()
            return
        
        x1, x2 = int(xs.min()), int(xs.max()) + 1
        y1, y2 = int(ys.min()), int(ys.max()) + 1
        
        # 裁剪原图和掩码到前景边界框
        cropped_image = self.work_image[y1:y2, x1:x2].copy()
        cropped_mask = self.mask[y1:y2, x1:x2].copy()
        
        # 边界框内非前景像素填充白色（清理残留背景）
        cropped_image[cropped_mask == 0] = [255, 255, 255]
        
        self.result = Image.fromarray(cropped_image)
        self.dialog.destroy()
    
    def cancel(self):
        """取消操作"""
        self.result = None
        self.dialog.destroy()
    
    def show(self):
        """
        显示对话框并等待结果
        
        Returns:
            处理后的图像（背景变白），取消则返回None
        """
        self.parent.wait_window(self.dialog)
        return self.result
