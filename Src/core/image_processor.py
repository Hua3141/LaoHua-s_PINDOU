"""图像处理模块"""

from PIL import Image
import numpy as np
from typing import Tuple, Dict
from .color_loader import ColorLoader


class ImageProcessor:
    """图像处理器"""
    
    def __init__(self, width: int, height: int, color_loader: ColorLoader):
        """
        初始化图像处理器
        
        Args:
            width: 目标宽度
            height: 目标高度
            color_loader: 颜色加载器实例
        """
        self.width = width
        self.height = height
        self.color_loader = color_loader
    
    def resize_image(self, image_path: str, maintain_aspect: bool = True, auto_crop: bool = True) -> Image.Image:
        """
        调整图像大小到指定尺寸
        
        Args:
            image_path: 输入图像路径
            maintain_aspect: 是否保持宽高比
            auto_crop: 是否自动裁剪白边（仅在maintain_aspect=True时有效）
        
        Returns:
            调整后的PIL图像对象
        """
        try:
            img = Image.open(image_path)
            
            # 转换为RGB模式
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            if maintain_aspect:
                # 保持宽高比
                img.thumbnail((self.width, self.height), Image.Resampling.LANCZOS)
                
                if auto_crop:
                    # 自动裁剪：直接使用缩放后的图像，不添加白边
                    # 重新调整模板尺寸以匹配缩放后的图像
                    self.width = img.width
                    self.height = img.height
                    resized = img
                else:
                    # 创建目标尺寸的白色背景
                    resized = Image.new('RGB', (self.width, self.height), (255, 255, 255))
                    
                    # 计算居中位置
                    x = (self.width - img.width) // 2
                    y = (self.height - img.height) // 2
                    
                    # 粘贴到中心
                    resized.paste(img, (x, y))
            else:
                # 直接拉伸到目标尺寸
                resized = img.resize((self.width, self.height), Image.Resampling.LANCZOS)
            
            return resized
            
        except Exception as e:
            raise Exception(f"调整图像大小失败: {str(e)}")
    
    def map_to_mard_colors(self, image: Image.Image) -> Tuple[np.ndarray, Dict[str, Dict]]:
        """
        将图像映射到MARD拼豆颜色
        
        Args:
            image: PIL图像对象
        
        Returns:
            (映射后的颜色数组, 颜色统计字典)
        """
        # 转换为numpy数组
        img_array = np.array(image)
        height, width = img_array.shape[:2]
        
        # 创建结果数组
        mard_array = np.zeros_like(img_array)
        color_count = {}
        
        # 逐像素映射
        for y in range(height):
            for x in range(width):
                rgb = tuple(img_array[y, x])
                mard_rgb, color_id, color_name = self.color_loader.find_closest_color(rgb)
                mard_array[y, x] = mard_rgb
                
                # 统计颜色使用次数
                if color_id not in color_count:
                    color_count[color_id] = {
                        'count': 0,
                        'name': color_name,
                        'rgb': mard_rgb
                    }
                color_count[color_id]['count'] += 1
        
        return mard_array, color_count
