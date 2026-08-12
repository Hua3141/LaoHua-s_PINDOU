"""MARD颜色加载模块"""

import csv
import numpy as np
from typing import Dict, Tuple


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
    
    def find_closest_color(self, rgb: Tuple[int, int, int]) -> Tuple[Tuple[int, int, int], str, str]:
        """
        找到最接近的MARD颜色
        
        Args:
            rgb: RGB颜色元组 (r, g, b)
        
        Returns:
            (拼豆RGB颜色, 色号, 颜色名称)
        """
        rgb_array = np.array(rgb)
        
        # 计算与所有拼豆颜色的欧氏距离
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
