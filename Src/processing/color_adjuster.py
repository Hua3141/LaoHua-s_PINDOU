"""颜色调整模块"""

from PIL import Image, ImageEnhance
import numpy as np
from typing import Dict


class ColorAdjuster:
    """图像颜色调整器"""
    
    def __init__(self):
        """初始化颜色调整器"""
        self.reset()
    
    def reset(self):
        """重置所有调整参数"""
        self.brightness = 1.0
        self.contrast = 1.0
        self.saturation = 1.0
        self.hue = 0.0
        self.sharpness = 1.0
    
    def set_parameters(self, brightness: float = 1.0, contrast: float = 1.0,
                      saturation: float = 1.0, hue: float = 0.0,
                      sharpness: float = 1.0):
        """
        设置调整参数
        
        Args:
            brightness: 亮度因子（0.0-3.0，1.0为原图）
            contrast: 对比度因子（0.0-3.0，1.0为原图）
            saturation: 饱和度因子（0.0-3.0，1.0为原图）
            hue: 色相偏移（-0.5到0.5，0.0为原图）
            sharpness: 锐度因子（0.0-3.0，1.0为原图）
        """
        self.brightness = max(0.0, min(3.0, brightness))
        self.contrast = max(0.0, min(3.0, contrast))
        self.saturation = max(0.0, min(3.0, saturation))
        self.hue = max(-0.5, min(0.5, hue))
        self.sharpness = max(0.0, min(3.0, sharpness))
    
    def adjust(self, image: Image.Image) -> Image.Image:
        """
        应用所有颜色调整
        
        Args:
            image: 输入图像
        
        Returns:
            调整后的图像
        """
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        result = image.copy()
        
        # 亮度
        if self.brightness != 1.0:
            enhancer = ImageEnhance.Brightness(result)
            result = enhancer.enhance(self.brightness)
        
        # 对比度
        if self.contrast != 1.0:
            enhancer = ImageEnhance.Contrast(result)
            result = enhancer.enhance(self.contrast)
        
        # 饱和度
        if self.saturation != 1.0:
            enhancer = ImageEnhance.Color(result)
            result = enhancer.enhance(self.saturation)
        
        # 色相
        if self.hue != 0.0:
            result = self._adjust_hue(result)
        
        # 锐度
        if self.sharpness != 1.0:
            enhancer = ImageEnhance.Sharpness(result)
            result = enhancer.enhance(self.sharpness)
        
        return result
    
    def _adjust_hue(self, image: Image.Image) -> Image.Image:
        """
        调整色相（使用numpy向量化加速）
        
        Args:
            image: 输入图像
        
        Returns:
            调整色相后的图像
        """
        # 转换为numpy数组，归一化到[0, 1]
        img_array = np.array(image).astype(np.float32) / 255.0
        r, g, b = img_array[:, :, 0], img_array[:, :, 1], img_array[:, :, 2]
        
        # 计算HSV
        h, s, v = self._rgb_to_hsv(r, g, b)
        
        # 调整色相
        h = (h + self.hue) % 1.0
        
        # 转换回RGB
        r_new, g_new, b_new = self._hsv_to_rgb(h, s, v)
        
        # 组合并转换回uint8
        result_array = np.stack([r_new, g_new, b_new], axis=2)
        result_array = np.clip(result_array * 255, 0, 255).astype(np.uint8)
        
        return Image.fromarray(result_array)
    
    def _rgb_to_hsv(self, r: np.ndarray, g: np.ndarray, b: np.ndarray) -> tuple:
        """
        将RGB数组转换为HSV数组（向量化）
        
        Args:
            r: 红色通道
            g: 绿色通道
            b: 蓝色通道
        
        Returns:
            (h, s, v)
        """
        maxc = np.maximum(np.maximum(r, g), b)
        minc = np.minimum(np.minimum(r, g), b)
        delta = maxc - minc
        
        # 计算V
        v = maxc
        
        # 计算S
        s = np.zeros_like(v)
        nonzero_mask = maxc > 0
        s[nonzero_mask] = delta[nonzero_mask] / maxc[nonzero_mask]
        
        # 计算H
        h = np.zeros_like(v)
        
        # 避免除以0
        delta_safe = np.where(delta == 0, 1e-10, delta)
        
        # maxc == r
        mask_r = (maxc == r) & (delta > 0)
        h[mask_r] = ((g[mask_r] - b[mask_r]) / delta_safe[mask_r]) % 6
        
        # maxc == g
        mask_g = (maxc == g) & (delta > 0)
        h[mask_g] = ((b[mask_g] - r[mask_g]) / delta_safe[mask_g]) + 2
        
        # maxc == b
        mask_b = (maxc == b) & (delta > 0)
        h[mask_b] = ((r[mask_b] - g[mask_b]) / delta_safe[mask_b]) + 4
        
        # 转换为[0, 1]范围
        h = h / 6.0
        
        return h, s, v
    
    def _hsv_to_rgb(self, h: np.ndarray, s: np.ndarray, v: np.ndarray) -> tuple:
        """
        将HSV数组转换为RGB数组（向量化）
        
        Args:
            h: 色相通道
            s: 饱和度通道
            v: 明度通道
        
        Returns:
            (r, g, b)
        """
        h = h * 6.0
        i = np.floor(h).astype(np.int32)
        f = h - i
        
        p = v * (1.0 - s)
        q = v * (1.0 - f * s)
        t = v * (1.0 - (1.0 - f) * s)
        
        # 初始化RGB
        r = np.zeros_like(h)
        g = np.zeros_like(h)
        b = np.zeros_like(h)
        
        # 根据i的值选择对应的公式
        mask0 = i % 6 == 0
        r[mask0], g[mask0], b[mask0] = v[mask0], t[mask0], p[mask0]
        
        mask1 = i % 6 == 1
        r[mask1], g[mask1], b[mask1] = q[mask1], v[mask1], p[mask1]
        
        mask2 = i % 6 == 2
        r[mask2], g[mask2], b[mask2] = p[mask2], v[mask2], t[mask2]
        
        mask3 = i % 6 == 3
        r[mask3], g[mask3], b[mask3] = p[mask3], q[mask3], v[mask3]
        
        mask4 = i % 6 == 4
        r[mask4], g[mask4], b[mask4] = t[mask4], p[mask4], v[mask4]
        
        mask5 = i % 6 == 5
        r[mask5], g[mask5], b[mask5] = v[mask5], p[mask5], q[mask5]
        
        return r, g, b
    
    def get_parameters(self) -> Dict[str, float]:
        """获取当前调整参数"""
        return {
            'brightness': self.brightness,
            'contrast': self.contrast,
            'saturation': self.saturation,
            'hue': self.hue,
            'sharpness': self.sharpness
        }
"""颜色调整模块"""

from PIL import Image, ImageEnhance
import colorsys
from typing import Dict


class ColorAdjuster:
    """图像颜色调整器"""
    
    def __init__(self):
        """初始化颜色调整器"""
        self.reset()
    
    def reset(self):
        """重置所有调整参数"""
        self.brightness = 1.0
        self.contrast = 1.0
        self.saturation = 1.0
        self.hue = 0.0
        self.sharpness = 1.0
    
    def set_parameters(self, brightness: float = 1.0, contrast: float = 1.0,
                      saturation: float = 1.0, hue: float = 0.0,
                      sharpness: float = 1.0):
        """
        设置调整参数
        
        Args:
            brightness: 亮度因子（0.0-3.0，1.0为原图）
            contrast: 对比度因子（0.0-3.0，1.0为原图）
            saturation: 饱和度因子（0.0-3.0，1.0为原图）
            hue: 色相偏移（-0.5到0.5，0.0为原图）
            sharpness: 锐度因子（0.0-3.0，1.0为原图）
        """
        self.brightness = max(0.0, min(3.0, brightness))
        self.contrast = max(0.0, min(3.0, contrast))
        self.saturation = max(0.0, min(3.0, saturation))
        self.hue = max(-0.5, min(0.5, hue))
        self.sharpness = max(0.0, min(3.0, sharpness))
    
    def adjust(self, image: Image.Image) -> Image.Image:
        """
        应用所有颜色调整
        
        Args:
            image: 输入图像
        
        Returns:
            调整后的图像
        """
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        result = image.copy()
        
        # 亮度
        if self.brightness != 1.0:
            enhancer = ImageEnhance.Brightness(result)
            result = enhancer.enhance(self.brightness)
        
        # 对比度
        if self.contrast != 1.0:
            enhancer = ImageEnhance.Contrast(result)
            result = enhancer.enhance(self.contrast)
        
        # 饱和度
        if self.saturation != 1.0:
            enhancer = ImageEnhance.Color(result)
            result = enhancer.enhance(self.saturation)
        
        # 色相
        if self.hue != 0.0:
            result = self._adjust_hue(result)
        
        # 锐度
        if self.sharpness != 1.0:
            enhancer = ImageEnhance.Sharpness(result)
            result = enhancer.enhance(self.sharpness)
        
        return result
    
    def _adjust_hue(self, image: Image.Image) -> Image.Image:
        """
        调整色相
        
        Args:
            image: 输入图像
        
        Returns:
            调整色相后的图像
        """
        img_array = image.copy().convert('RGB')
        pixels = img_array.load()
        
        for y in range(img_array.height):
            for x in range(img_array.width):
                r, g, b = pixels[x, y]
                # 转换到HSV
                h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                # 调整色相
                h = (h + self.hue) % 1.0
                # 转换回RGB
                r, g, b = colorsys.hsv_to_rgb(h, s, v)
                pixels[x, y] = (int(r * 255), int(g * 255), int(b * 255))
        
        return img_array
    
    def get_parameters(self) -> Dict[str, float]:
        """获取当前调整参数"""
        return {
            'brightness': self.brightness,
            'contrast': self.contrast,
            'saturation': self.saturation,
            'hue': self.hue,
            'sharpness': self.sharpness
        }
