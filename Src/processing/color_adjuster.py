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
        self.vibrance = 0.0
        self.hue = 0.0
        self.hue_red = 0.0
        self.hue_green = 0.0
        self.hue_blue = 0.0
        self.temperature = 0.0
        self.highlights = 0.0
        self.shadows = 0.0
        self.sharpness = 1.0
        self.vignette = 0.0
    
    def set_parameters(self, brightness: float = 1.0, contrast: float = 1.0,
                      saturation: float = 1.0, vibrance: float = 0.0,
                      hue: float = 0.0, hue_red: float = 0.0,
                      hue_green: float = 0.0, hue_blue: float = 0.0,
                      temperature: float = 0.0, highlights: float = 0.0,
                      shadows: float = 0.0, sharpness: float = 1.0,
                      vignette: float = 0.0):
        """
        设置调整参数
        
        Args:
            brightness: 亮度因子（0.0-3.0，1.0为原图）
            contrast: 对比度因子（0.0-3.0，1.0为原图）
            saturation: 饱和度因子（0.0-3.0，1.0为原图）
            vibrance: 自然饱和度偏移（-1.0到1.0，0.0为原图）
            hue: 全局色相偏移（-0.5到0.5，0.0为原图）
            hue_red: 红色相偏移（-0.5到0.5，0.0为原图）
            hue_green: 绿色相偏移（-0.5到0.5，0.0为原图）
            hue_blue: 蓝色相偏移（-0.5到0.5，0.0为原图）
            temperature: 色温偏移（-1.0到1.0，0.0为原图，正值偏暖）
            highlights: 高光调整（-1.0到1.0，0.0为原图）
            shadows: 阴影调整（-1.0到1.0，0.0为原图）
            sharpness: 锐度因子（0.0-3.0，1.0为原图）
            vignette: 暗角强度（0.0到1.0，0.0为无暗角）
        """
        self.brightness = max(0.0, min(3.0, brightness))
        self.contrast = max(0.0, min(3.0, contrast))
        self.saturation = max(0.0, min(3.0, saturation))
        self.vibrance = max(-1.0, min(1.0, vibrance))
        self.hue = max(-0.5, min(0.5, hue))
        self.hue_red = max(-0.5, min(0.5, hue_red))
        self.hue_green = max(-0.5, min(0.5, hue_green))
        self.hue_blue = max(-0.5, min(0.5, hue_blue))
        self.temperature = max(-1.0, min(1.0, temperature))
        self.highlights = max(-1.0, min(1.0, highlights))
        self.shadows = max(-1.0, min(1.0, shadows))
        self.sharpness = max(0.0, min(3.0, sharpness))
        self.vignette = max(0.0, min(1.0, vignette))
    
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
        
        # 自然饱和度
        if self.vibrance != 0.0:
            result = self._adjust_vibrance(result)
        
        # 色温
        if self.temperature != 0.0:
            result = self._adjust_temperature(result)
        
        # 高光
        if self.highlights != 0.0:
            result = self._adjust_highlights(result)
        
        # 阴影
        if self.shadows != 0.0:
            result = self._adjust_shadows(result)
        
        # 色相
        if self.hue != 0.0 or self.hue_red != 0.0 or self.hue_green != 0.0 or self.hue_blue != 0.0:
            result = self._adjust_hue(result)
        
        # 锐度
        if self.sharpness != 1.0:
            enhancer = ImageEnhance.Sharpness(result)
            result = enhancer.enhance(self.sharpness)
        
        # 暗角
        if self.vignette != 0.0:
            result = self._apply_vignette(result)
        
        return result
    
    def _adjust_hue(self, image: Image.Image) -> Image.Image:
        """
        调整色相（支持全局色相和按颜色范围的色相偏移）
        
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
        
        # 应用全局色相偏移
        h = (h + self.hue) % 1.0
        
        # 应用按颜色范围的色相偏移
        if self.hue_red != 0.0 or self.hue_green != 0.0 or self.hue_blue != 0.0:
            # 红色范围：h < 0.083 或 h > 0.917
            red_mask = (h < 0.083) | (h > 0.917)
            # 绿色范围：0.25 <= h < 0.417
            green_mask = (h >= 0.25) & (h < 0.417)
            # 蓝色范围：0.5 <= h < 0.667
            blue_mask = (h >= 0.5) & (h < 0.667)
            
            h = np.where(red_mask, (h + self.hue_red) % 1.0, h)
            h = np.where(green_mask, (h + self.hue_green) % 1.0, h)
            h = np.where(blue_mask, (h + self.hue_blue) % 1.0, h)
        
        # 转换回RGB
        r_new, g_new, b_new = self._hsv_to_rgb(h, s, v)
        
        # 组合并转换回uint8
        result_array = np.stack([r_new, g_new, b_new], axis=2)
        result_array = np.clip(result_array * 255, 0, 255).astype(np.uint8)
        
        return Image.fromarray(result_array)
    
    def _adjust_vibrance(self, image: Image.Image) -> Image.Image:
        """
        调整自然饱和度
        
        对低饱和度区域增强更明显，高饱和度区域增强较少，
        避免颜色过饱和。
        
        Args:
            image: 输入图像
        
        Returns:
            调整后的图像
        """
        img_array = np.array(image).astype(np.float32) / 255.0
        r, g, b = img_array[:, :, 0], img_array[:, :, 1], img_array[:, :, 2]
        h, s, v = self._rgb_to_hsv(r, g, b)
        
        if self.vibrance > 0:
            # 正向：低饱和度区域增强更多
            delta = self.vibrance * (1.0 - s)
        else:
            # 负向：高饱和度区域降低更多
            delta = -self.vibrance * (s - 1.0)
        
        s = np.clip(s + delta, 0.0, 1.0)
        
        r_new, g_new, b_new = self._hsv_to_rgb(h, s, v)
        result_array = np.stack([r_new, g_new, b_new], axis=2)
        result_array = np.clip(result_array * 255, 0, 255).astype(np.uint8)
        
        return Image.fromarray(result_array)
    
    def _adjust_temperature(self, image: Image.Image) -> Image.Image:
        """
        调整色温
        
        正值偏暖（增加红色、减少蓝色），负值偏冷（增加蓝色、减少红色）。
        
        Args:
            image: 输入图像
        
        Returns:
            调整后的图像
        """
        img_array = np.array(image).astype(np.float32)
        temp = self.temperature
        
        # 暖色：+红 -蓝；冷色：-红 +蓝
        # 调整幅度与亮度相关，避免阴影区域过偏
        luminance = np.mean(img_array, axis=2, keepdims=True) / 255.0
        intensity = 30.0 * (0.5 + 0.5 * luminance)
        
        img_array[:, :, 0] += temp * intensity[:, :, 0]
        img_array[:, :, 2] -= temp * intensity[:, :, 0]
        
        return Image.fromarray(np.clip(img_array, 0, 255).astype(np.uint8))
    
    def _adjust_highlights(self, image: Image.Image) -> Image.Image:
        """
        调整高光
        
        正值提亮高光区域，负值压暗高光区域。
        
        Args:
            image: 输入图像
        
        Returns:
            调整后的图像
        """
        img_array = np.array(image).astype(np.float32)
        gray = np.mean(img_array, axis=2)
        # 亮度越高的像素受影响越大（加法偏移，平方加权让效果更集中于亮部）
        mask = (gray / 255.0) ** 2
        offset = self.highlights * 60.0 * mask
        
        result_array = img_array + offset[:, :, np.newaxis]
        return Image.fromarray(np.clip(result_array, 0, 255).astype(np.uint8))
    
    def _adjust_shadows(self, image: Image.Image) -> Image.Image:
        """
        调整阴影
        
        正值提亮阴影区域，负值压暗阴影区域。
        使用加法偏移，确保纯黑像素也能被提亮。
        
        Args:
            image: 输入图像
        
        Returns:
            调整后的图像
        """
        img_array = np.array(image).astype(np.float32)
        gray = np.mean(img_array, axis=2)
        # 亮度越低的像素受影响越大（加法偏移，平方加权让效果更集中于暗部）
        mask = (1.0 - (gray / 255.0)) ** 2
        offset = self.shadows * 60.0 * mask
        
        result_array = img_array + offset[:, :, np.newaxis]
        return Image.fromarray(np.clip(result_array, 0, 255).astype(np.uint8))
    
    def _apply_vignette(self, image: Image.Image) -> Image.Image:
        """
        应用暗角效果
        
        从中心到四角逐渐压暗图像。
        
        Args:
            image: 输入图像
        
        Returns:
            应用暗角后的图像
        """
        img_array = np.array(image).astype(np.float32)
        h, w = img_array.shape[:2]
        
        # 计算每个像素到中心的归一化距离
        y, x = np.ogrid[:h, :w]
        center_y, center_x = h / 2.0, w / 2.0
        max_dist = np.sqrt(center_y**2 + center_x**2)
        dist = np.sqrt((x - center_x)**2 + (y - center_y)**2) / max_dist
        
        # 中心为1，四角为 1 - vignette
        mask = 1.0 - self.vignette * dist
        
        result_array = img_array * mask[:, :, np.newaxis]
        return Image.fromarray(np.clip(result_array, 0, 255).astype(np.uint8))
    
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
            'vibrance': self.vibrance,
            'hue': self.hue,
            'hue_red': self.hue_red,
            'hue_green': self.hue_green,
            'hue_blue': self.hue_blue,
            'temperature': self.temperature,
            'highlights': self.highlights,
            'shadows': self.shadows,
            'sharpness': self.sharpness,
            'vignette': self.vignette
        }
