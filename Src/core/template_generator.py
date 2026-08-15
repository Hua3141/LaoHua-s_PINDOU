"""拼豆模板生成模块"""

from PIL import Image
import numpy as np
from typing import Dict
import os
from datetime import datetime
from .color_loader import ColorLoader
from .image_processor import ImageProcessor
from ..visualization.visual_grid import create_visual_template
from ..visualization.visual_helper import create_color_statistics_image, combine_vertical


class TemplateGenerator:
    """拼豆模板生成器"""
    
    def __init__(self, width: int = 50, height: int = 50, 
                 color_csv_path: str = "Colour/MARD_Color.csv"):
        """
        初始化模板生成器
        
        Args:
            width: 模板宽度（拼豆数量）
            height: 模板高度（拼豆数量）
            color_csv_path: MARD颜色CSV文件路径
        """
        self.width = width
        self.height = height
        self.color_loader = ColorLoader(color_csv_path)
        self.image_processor = ImageProcessor(width, height, self.color_loader)
    
    def generate_report(self, color_count: Dict[str, Dict], output_path: str, 
                       actual_width: int = None, actual_height: int = None):
        """
        生成颜色统计报告
        
        Args:
            color_count: 颜色统计字典
            output_path: 报告输出路径
            actual_width: 实际宽度（如果与初始化宽度不同）
            actual_height: 实际高度（如果与初始化高度不同）
        """
        width = actual_width if actual_width is not None else self.width
        height = actual_height if actual_height is not None else self.height
        total_beads = width * height
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(f"拼豆模板生成报告 (MARD色彩系统)\n")
            f.write(f"{'='*60}\n")
            f.write(f"模板尺寸: {width} x {height}\n")
            f.write(f"总拼豆数: {total_beads}\n")
            f.write(f"使用颜色数: {len(color_count)}\n\n")
            f.write(f"颜色统计:\n")
            f.write(f"{'-'*60}\n")
            f.write(f"{'色号':8s} {'色名':12s} {'数量':>6s} {'占比':>8s}\n")
            f.write(f"{'-'*60}\n")
            
            sorted_colors = sorted(color_count.items(), 
                                 key=lambda x: x[1]['count'], reverse=True)
            for color_id, info in sorted_colors:
                count = info['count']
                percentage = (count / total_beads) * 100
                f.write(f"{color_id:8s} {info['name']:12s} {count:6d} {percentage:7.2f}%\n")
    
    def generate(self, image_path: str = None, 
                image: Image.Image = None,
                output_dir: str = "Result",
                maintain_aspect: bool = True,
                bead_size: int = 20,
                auto_crop: bool = True,
                edge_enhance: bool = False,
                downsample_method: str = 'lanczos',
                colorspace: str = 'rgb',
                block_scale: int = 1,
                dither: bool = False,
                quantize: bool = False,
                quantize_colors: int = 12,
                progress_callback=None) -> Dict:
        """
        生成完整的拼豆模板
                
        Args:
            image_path: 输入图像路径（与image参数二选一）
            image: PIL图像对象（与image_path参数二选一，优先使用）
            output_dir: 输出目录
            maintain_aspect: 是否保持宽高比
            bead_size: 可视化时每个拼豆的像素大小
            auto_crop: 是否自动裁剪白边
            edge_enhance: 是否对输入图像进行边缘加强
            downsample_method: 下采样方法，可选 'lanczos', 'mean', 'median', 'mode', 'direct'
            colorspace: 颜色映射距离空间，可选 'rgb' 或 'lab'
            block_scale: 块聚合倍数，1表示不启用
            dither: 是否启用Lab空间Floyd-Steinberg抖动（仅在colorspace='lab'时有效）
            quantize: 是否先对整图进行K-means色彩量化（动画风格，减少颜色种类）
            quantize_colors: 量化目标色数（6~32），仅在quantize=True时生效
            progress_callback: 进度回调函数(value, message)，value范围0~1
                
        Returns:
            包含生成结果信息的字典
        """
        # 创建带时间戳的子目录
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if image is not None:
            image_name = "adjusted"
            resized_img = image
            # 对调色后的图像也应用边缘加强
            if edge_enhance:
                resized_img = ImageProcessor.apply_edge_enhance(resized_img)
            if progress_callback is not None:
                progress_callback(0.05, "图像处理完成")
        else:
            image_name = os.path.splitext(os.path.basename(image_path))[0]
            # 调整图像大小（根据参数决定是否自动裁剪白边）
            resized_img = self.image_processor.resize_image(
                image_path, maintain_aspect, auto_crop=auto_crop, 
                edge_enhance=edge_enhance, downsample_method=downsample_method,
                colorspace=colorspace, block_scale=block_scale
            )
            if progress_callback is not None:
                progress_callback(0.05, "图像处理完成")
        
        sub_dir = f"{image_name}_{timestamp}"
        full_output_dir = os.path.join(output_dir, sub_dir)
        os.makedirs(full_output_dir, exist_ok=True)
        
        # 获取实际尺寸
        actual_width = resized_img.width
        actual_height = resized_img.height
        
        # 映射到拼豆颜色
        mard_array, color_count = self.image_processor.map_to_mard_colors(
            resized_img, colorspace=colorspace, dither=dither,
            quantize=quantize, quantize_colors=quantize_colors,
            progress_callback=progress_callback
        )
        
        if progress_callback is not None:
            progress_callback(0.75, "保存映射图像...")
        
        # 保存映射后的图像
        mapped_img = Image.fromarray(mard_array)
        mapped_path = os.path.join(full_output_dir, "mapped_template.png")
        mapped_img.save(mapped_path)
        
        if progress_callback is not None:
            progress_callback(0.80, "生成可视化模板...")
        
        # 创建可视化模板
        vis_img = create_visual_template(mard_array, color_count, bead_size, show_labels=True)
        
        if progress_callback is not None:
            progress_callback(0.92, "生成颜色统计表...")
        
        # 创建颜色统计表并拼接到图像底部
        total_beads = actual_width * actual_height
        stats_img = create_color_statistics_image(color_count, total_beads)
        final_img = combine_vertical(vis_img, stats_img)
        
        vis_path = os.path.join(full_output_dir, "visual_template.png")
        final_img.save(vis_path)
        
        if progress_callback is not None:
            progress_callback(0.97, "生成颜色报告...")
        
        # 生成颜色统计报告
        report_path = os.path.join(full_output_dir, "color_report.txt")
        self.generate_report(color_count, report_path, actual_width, actual_height)
        
        if progress_callback is not None:
            progress_callback(1.0, "生成完成")
        
        return {
            'output_dir': full_output_dir,
            'mapped_image': mapped_path,
            'visual_template': vis_path,
            'color_report': report_path,
            'color_count': color_count,
            'mard_array': mard_array
        }
