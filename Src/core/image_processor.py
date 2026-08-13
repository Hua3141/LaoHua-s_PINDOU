"""图像处理模块"""

from PIL import Image, ImageFilter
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
    
    def resize_image(self, image_path: str, maintain_aspect: bool = True, 
                    auto_crop: bool = True, edge_enhance: bool = False,
                    downsample_method: str = 'lanczos', colorspace: str = 'rgb',
                    block_scale: int = 1) -> Image.Image:
        """
        调整图像大小到指定尺寸
                
        Args:
            image_path: 输入图像路径
            maintain_aspect: 是否保持宽高比
            auto_crop: 是否自动裁剪白边（仅在maintain_aspect=True时有效）
            edge_enhance: 是否在下采样前进行边缘加强（Unsharp Mask）
            downsample_method: 下采样方法，可选 'lanczos', 'mean', 'median', 'mode', 'direct'
            colorspace: 直接映射时使用的颜色空间，可选 'rgb' 或 'lab'
            block_scale: 块聚合倍数，1表示不启用，2/4/8表示先缩放到目标尺寸*倍数再分块聚合
                
        Returns:
            调整后的PIL图像对象
        """
        try:
            img = Image.open(image_path)
            
            # 转换为RGB模式
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # 边缘加强：在下采样前锐化，缓解模糊
            if edge_enhance:
                img = ImageProcessor.apply_edge_enhance(img)
            
            if maintain_aspect:
                # 保持宽高比，计算目标尺寸内的最大缩放尺寸
                src_w, src_h = img.size
                scale = min(self.width / src_w, self.height / src_h)
                new_w = max(1, int(src_w * scale))
                new_h = max(1, int(src_h * scale))
                
                resized = self._resize_to_target(img, new_w, new_h, downsample_method, colorspace, block_scale)
                
                if auto_crop:
                    # 自动裁剪：直接使用缩放后的图像，不添加白边
                    # 重新调整模板尺寸以匹配缩放后的图像
                    self.width = resized.width
                    self.height = resized.height
                else:
                    # 创建目标尺寸的白色背景
                    background = Image.new('RGB', (self.width, self.height), (255, 255, 255))
                    
                    # 计算居中位置
                    x = (self.width - resized.width) // 2
                    y = (self.height - resized.height) // 2
                    
                    # 粘贴到中心
                    background.paste(resized, (x, y))
                    resized = background
            else:
                # 直接拉伸到目标尺寸
                resized = self._resize_to_target(img, self.width, self.height, downsample_method, colorspace, block_scale)
            
            return resized
            
        except Exception as e:
            raise Exception(f"调整图像大小失败: {str(e)}")
    
    def _resize_to_target(self, image: Image.Image, target_width: int, target_height: int,
                          downsample_method: str, colorspace: str, block_scale: int) -> Image.Image:
        """
        将图像缩放到目标尺寸，支持块聚合
        
        Args:
            image: 输入图像
            target_width: 目标宽度
            target_height: 目标高度
            downsample_method: 下采样方法
            colorspace: 颜色空间
            block_scale: 块聚合倍数
        
        Returns:
            缩放后的图像
        """
        if block_scale <= 1:
            # 不使用块聚合，直接缩放
            if downsample_method == 'lanczos':
                return image.resize((target_width, target_height), Image.Resampling.LANCZOS)
            elif downsample_method == 'direct':
                return self.downsample_direct(image, target_width, target_height, colorspace=colorspace)
            else:
                return ImageProcessor.downsample(image, target_width, target_height, downsample_method)
        else:
            # 使用块聚合：先缩放到中间尺寸，再聚合到目标尺寸
            intermediate_width = target_width * block_scale
            intermediate_height = target_height * block_scale
            intermediate = image.resize((intermediate_width, intermediate_height), Image.Resampling.LANCZOS)
            
            if downsample_method == 'lanczos':
                return intermediate.resize((target_width, target_height), Image.Resampling.LANCZOS)
            elif downsample_method == 'direct':
                return self.downsample_direct(intermediate, target_width, target_height, colorspace=colorspace)
            else:
                return ImageProcessor.downsample(intermediate, target_width, target_height, downsample_method)
    
    @staticmethod
    def downsample(image: Image.Image, target_width: int, target_height: int, 
                   method: str = 'mean') -> Image.Image:
        """
        使用区域采样方法下采样图像
        
        Args:
            image: 输入图像
            target_width: 目标宽度
            target_height: 目标高度
            method: 采样方法，可选 'mean'(区域均值), 'median'(区域中值), 'mode'(区域众数)
        
        Returns:
            下采样后的PIL图像
        """
        src_array = np.array(image)
        src_h, src_w = src_array.shape[:2]
        
        result = np.zeros((target_height, target_width, 3), dtype=np.uint8)
        
        for y in range(target_height):
            y_start = int(y * src_h / target_height)
            y_end = int((y + 1) * src_h / target_height)
            if y_end <= y_start:
                y_end = y_start + 1
            
            for x in range(target_width):
                x_start = int(x * src_w / target_width)
                x_end = int((x + 1) * src_w / target_width)
                if x_end <= x_start:
                    x_end = x_start + 1
                
                region = src_array[y_start:y_end, x_start:x_end]
                
                if method == 'mean':
                    pixel = np.mean(region, axis=(0, 1)).astype(np.uint8)
                elif method == 'median':
                    pixel = np.median(region, axis=(0, 1)).astype(np.uint8)
                elif method == 'mode':
                    pixels = region.reshape(-1, 3)
                    encoded = pixels[:, 0] * 65536 + pixels[:, 1] * 256 + pixels[:, 2]
                    unique, counts = np.unique(encoded, return_counts=True)
                    mode_encoded = unique[np.argmax(counts)]
                    r = (mode_encoded // 65536) % 256
                    g = (mode_encoded // 256) % 256
                    b = mode_encoded % 256
                    pixel = np.array([r, g, b], dtype=np.uint8)
                else:
                    raise ValueError(f"不支持下采样方法: {method}")
                
                result[y, x] = pixel
        
        return Image.fromarray(result)
    
    def downsample_direct(self, image: Image.Image, target_width: int, target_height: int,
                         colorspace: str = 'rgb') -> Image.Image:
        """
        直接映射下采样：将区域内每个像素先映射到拼豆颜色，再取众数
        
        Args:
            image: 输入图像
            target_width: 目标宽度
            target_height: 目标高度
            colorspace: 颜色映射空间，可选 'rgb' 或 'lab'
        
        Returns:
            下采样后的PIL图像
        """
        src_array = np.array(image)
        src_h, src_w = src_array.shape[:2]
        
        result = np.zeros((target_height, target_width, 3), dtype=np.uint8)
        
        for y in range(target_height):
            y_start = int(y * src_h / target_height)
            y_end = int((y + 1) * src_h / target_height)
            if y_end <= y_start:
                y_end = y_start + 1
            
            for x in range(target_width):
                x_start = int(x * src_w / target_width)
                x_end = int((x + 1) * src_w / target_width)
                if x_end <= x_start:
                    x_end = x_start + 1
                
                region = src_array[y_start:y_end, x_start:x_end]
                pixels = region.reshape(-1, 3)
                
                # 每个像素直接映射到拼豆颜色
                mard_pixels = []
                for pixel in pixels:
                    mard_rgb, _, _ = self.color_loader.find_closest_color(
                        tuple(pixel), colorspace=colorspace
                    )
                    mard_pixels.append(mard_rgb)
                
                mard_pixels = np.array(mard_pixels, dtype=np.uint8)
                
                # 对映射后的拼豆颜色取众数
                encoded = mard_pixels[:, 0] * 65536 + mard_pixels[:, 1] * 256 + mard_pixels[:, 2]
                unique, counts = np.unique(encoded, return_counts=True)
                mode_encoded = unique[np.argmax(counts)]
                r = (mode_encoded // 65536) % 256
                g = (mode_encoded // 256) % 256
                b = mode_encoded % 256
                
                result[y, x] = [r, g, b]
        
        return Image.fromarray(result)
    
    @staticmethod
    def apply_edge_enhance(image: Image.Image) -> Image.Image:
        """
        对图像应用边缘加强（Unsharp Mask）
        
        Args:
            image: PIL图像对象
        
        Returns:
            边缘加强后的图像
        """
        return image.filter(ImageFilter.UnsharpMask(radius=2, percent=150, threshold=3))
    
    def map_to_mard_colors(self, image: Image.Image, colorspace: str = 'rgb',
                           dither: bool = False) -> Tuple[np.ndarray, Dict[str, Dict]]:
        """
        将图像映射到MARD拼豆颜色
            
        Args:
            image: PIL图像对象
            colorspace: 距离计算颜色空间，可选 'rgb' 或 'lab'
            dither: 是否启用Lab空间Floyd-Steinberg抖动（仅在colorspace='lab'时有效）
            
        Returns:
            (映射后的颜色数组, 颜色统计字典)
        """
        if dither and colorspace == 'lab':
            return self._map_with_lab_dither(image)
        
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
                mard_rgb, color_id, color_name = self.color_loader.find_closest_color(rgb, colorspace=colorspace)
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
    
    def _map_with_lab_dither(self, image: Image.Image) -> Tuple[np.ndarray, Dict[str, Dict]]:
        """
        使用Lab空间Floyd-Steinberg抖动映射到MARD拼豆颜色
        
        Args:
            image: PIL图像对象
        
        Returns:
            (映射后的颜色数组, 颜色统计字典)
        """
        from .color_loader import rgb_to_lab
        
        img_array = np.array(image)
        height, width = img_array.shape[:2]
        
        # 将图像转换到Lab空间
        lab_image = rgb_to_lab(img_array).copy()
        
        # 创建结果数组
        mard_array = np.zeros_like(img_array)
        color_count = {}
        color_ids = list(self.color_loader.colors.keys())
        lab_palette = self.color_loader.lab_palette
        
        # Floyd-Steinberg抖动
        for y in range(height):
            for x in range(width):
                current_lab = lab_image[y, x]
                
                # 在Lab空间找到最接近的拼豆颜色
                distances = np.sqrt(np.sum((lab_palette - current_lab) ** 2, axis=1))
                closest_idx = int(np.argmin(distances))
                
                # 获取拼豆颜色和Lab值
                color_id = color_ids[closest_idx]
                color_info = self.color_loader.colors[color_id]
                mard_rgb = color_info['rgb']
                mard_lab = lab_palette[closest_idx]
                
                mard_array[y, x] = mard_rgb
                
                # 统计颜色使用次数
                if color_id not in color_count:
                    color_count[color_id] = {
                        'count': 0,
                        'name': color_info['name'],
                        'rgb': mard_rgb
                    }
                color_count[color_id]['count'] += 1
                
                # 计算Lab误差并扩散
                error = current_lab - mard_lab
                
                if x + 1 < width:
                    lab_image[y, x + 1] += error * 7.0 / 16.0
                if y + 1 < height:
                    if x - 1 >= 0:
                        lab_image[y + 1, x - 1] += error * 3.0 / 16.0
                    lab_image[y + 1, x] += error * 5.0 / 16.0
                    if x + 1 < width:
                        lab_image[y + 1, x + 1] += error * 1.0 / 16.0
        
        return mard_array, color_count
