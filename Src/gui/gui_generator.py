"""GUI模板生成模块"""

from tkinter import messagebox
import os
from PIL import Image
from ..core.template_generator import TemplateGenerator


class GUIGenerator:
    """GUI模板生成器"""
    
    def __init__(self, gui):
        """
        初始化GUI生成器
        
        Args:
            gui: PerlerBeadGUI实例
        """
        self.gui = gui
    
    def generate_template(self):
        """生成拼豆模板"""
        try:
            self.gui.status_var.set("正在生成模板...")
            self.gui.log("="*50)
            self.gui.log("开始生成拼豆模板...")
            
            width = self.gui.width_var.get()
            height = self.gui.height_var.get()
            self.gui.log(f"模板尺寸: {width} x {height}")
            
            self.gui.generator = TemplateGenerator(width, height, self.gui.color_csv)
            self.gui.log(f"已加载 {self.gui.generator.color_loader.get_color_count()} 种MARD颜色")
            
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
                result = self.gui.generator.generate(
                    image=resized,
                    output_dir=self.gui.output_dir,
                    maintain_aspect=self.gui.aspect_var.get(),
                    bead_size=self.gui.bead_size_var.get(),
                    auto_crop=self.gui.auto_crop_var.get(),
                    edge_enhance=self.gui.edge_enhance_var.get(),
                    downsample_method=self.gui.downsample_var.get(),
                    colorspace=self.gui.colorspace_var.get(),
                    block_scale=int(self.gui.block_scale_var.get()),
                    dither=self.gui.dither_var.get()
                )
            else:
                result = self.gui.generator.generate(
                    image_path=self.gui.current_image_path,
                    output_dir=self.gui.output_dir,
                    maintain_aspect=self.gui.aspect_var.get(),
                    bead_size=self.gui.bead_size_var.get(),
                    auto_crop=self.gui.auto_crop_var.get(),
                    edge_enhance=self.gui.edge_enhance_var.get(),
                    downsample_method=self.gui.downsample_var.get(),
                    colorspace=self.gui.colorspace_var.get(),
                    block_scale=int(self.gui.block_scale_var.get()),
                    dither=self.gui.dither_var.get()
                )
            
            self.gui.log(f"✓ 模板生成完成！")
            self.gui.log(f"  - 输出目录: {result['output_dir']}")
            self.gui.log(f"  - 映射图像: {os.path.basename(result['mapped_image'])}")
            self.gui.log(f"  - 可视化模板: {os.path.basename(result['visual_template'])}")
            self.gui.log(f"  - 颜色报告: {os.path.basename(result['color_report'])}")
            self.gui.log(f"  - 使用颜色数: {len(result['color_count'])}")
            
            self.gui.helper.show_image(result['visual_template'], self.gui.template_canvas)
            
            self.gui.status_var.set("生成完成！")
            messagebox.showinfo("成功", "拼豆模板生成完成！")
            
        except Exception as e:
            self.gui.status_var.set("生成失败")
            self.gui.log(f"✗ 错误: {str(e)}")
            messagebox.showerror("错误", f"生成模板失败:\n{str(e)}")
    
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
