"""MARD颜色加载模块"""

import csv
import numpy as np
from typing import Dict, Tuple


def lab_to_rgb(lab: np.ndarray) -> np.ndarray:
    """
    将Lab颜色转换回RGB颜色空间（D65标准）
    
    Args:
        lab: Lab颜色数组，形状(..., 3)
    
    Returns:
        RGB颜色数组，值域[0, 255]
    """
    lab = np.array(lab, dtype=np.float64)
    l = lab[..., 0]
    a_val = lab[..., 1]
    b_val = lab[..., 2]
    
    # 参考白点 D65
    xn, yn, zn = 0.95047, 1.00000, 1.08883
    
    # Lab 到 XYZ
    fy = (l + 16.0) / 116.0
    fx = a_val / 500.0 + fy
    fz = fy - b_val / 200.0
    
    def f_inv(t):
        delta = 6.0 / 29.0
        return np.where(t > delta, t ** 3, 3 * delta ** 2 * (t - 4.0 / 29.0))
    
    x = xn * f_inv(fx)
    y = yn * f_inv(fy)
    z = zn * f_inv(fz)
    
    # XYZ 到 RGB (sRGB D65)
    r = x *  3.2404542 + y * -1.5371385 + z * -0.4985314
    g = x * -0.9692660 + y *  1.8760108 + z *  0.0415560
    b = x *  0.0556434 + y * -0.2040259 + z *  1.0572252
    
    normalized = np.stack([r, g, b], axis=-1)
    
    # sRGB gamma 变换
    mask = normalized > 0.0031308
    normalized = np.where(mask, 1.055 * (normalized ** (1.0 / 2.4)) - 0.055, 12.92 * normalized)
    
    rgb = normalized * 255.0
    return np.clip(rgb, 0, 255)


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """
    将RGB颜色转换到Lab颜色空间（D65标准）
    
    Args:
        rgb: RGB颜色数组，值域[0, 255]，形状可以是(..., 3)
    
    Returns:
        Lab颜色数组
    """
    rgb = np.array(rgb, dtype=np.float64)
    normalized = rgb / 255.0
    
    # sRGB gamma 反变换
    mask = normalized > 0.04045
    normalized = np.where(mask, ((normalized + 0.055) / 1.055) ** 2.4, normalized / 12.92)
    
    # RGB 到 XYZ (sRGB D65)
    r = normalized[..., 0]
    g = normalized[..., 1]
    b = normalized[..., 2]
    
    x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
    y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
    z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041
    
    # 参考白点 D65
    xn, yn, zn = 0.95047, 1.00000, 1.08883
    
    # XYZ 到 Lab
    def f(t):
        return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16.0 / 116.0)
    
    l = 116.0 * f(y / yn) - 16.0
    a_val = 500.0 * (f(x / xn) - f(y / yn))
    b_val = 200.0 * (f(y / yn) - f(z / zn))
    
    return np.stack([l, a_val, b_val], axis=-1)


class ColorLoader:
    """MARD拼豆颜色加载器"""
    
    def __init__(self, csv_path: str = "Colour/MARD_Color.csv"):
        """
        初始化颜色加载器
        
        Args:
            csv_path: MARD颜色CSV文件路径
        """
        self.csv_path = csv_path
        self.colors = self._load_colors()
        self.color_palette = self._prepare_palette()
        self.lab_palette = self._prepare_lab_palette()
    
    def _load_colors(self) -> Dict[str, Dict]:
        """
        从CSV文件加载颜色数据
        
        Returns:
            颜色字典 {色号: {series, hex, rgb, name}}
        """
        colors = {}
        try:
            with open(self.csv_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    color_id = row['色号']
                    colors[color_id] = {
                        'series': row['色系'],
                        'hex': row['Hex'],
                        'rgb': (int(row['R']), int(row['G']), int(row['B'])),
                        'name': row['色名']
                    }
            return colors
        except Exception as e:
            raise Exception(f"加载颜色CSV文件失败: {str(e)}")
    
    def _prepare_palette(self) -> np.ndarray:
        """
        准备颜色调色板为numpy数组
        
        Returns:
            RGB颜色数组
        """
        rgb_list = [info['rgb'] for info in self.colors.values()]
        return np.array(rgb_list)
    
    def _prepare_lab_palette(self) -> np.ndarray:
        """
        准备Lab颜色调色板
        
        Returns:
            Lab颜色数组
        """
        return rgb_to_lab(self.color_palette)
    
    def find_closest_color(self, rgb: Tuple[int, int, int], 
                          colorspace: str = 'rgb') -> Tuple[Tuple[int, int, int], str, str]:
        """
        找到最接近的MARD颜色
        
        Args:
            rgb: RGB颜色元组 (r, g, b)
            colorspace: 距离计算颜色空间，可选 'rgb' 或 'lab'
        
        Returns:
            (拼豆RGB颜色, 色号, 颜色名称)
        """
        if colorspace == 'lab':
            # 在Lab空间计算欧氏距离
            lab_color = rgb_to_lab(np.array(rgb))
            distances = np.sqrt(np.sum((self.lab_palette - lab_color) ** 2, axis=1))
        else:
            # 在RGB空间计算欧氏距离
            rgb_array = np.array(rgb)
            distances = np.sqrt(np.sum((self.color_palette - rgb_array) ** 2, axis=1))
        
        # 找到最接近的颜色索引
        closest_idx = np.argmin(distances)
        
        # 获取色号、颜色名称和RGB值
        color_id = list(self.colors.keys())[closest_idx]
        color_info = self.colors[color_id]
        
        return color_info['rgb'], color_id, color_info['name']
    
    def get_color_count(self) -> int:
        """获取颜色总数"""
        return len(self.colors)
