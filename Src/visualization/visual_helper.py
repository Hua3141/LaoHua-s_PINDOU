"""可视化模板辅助模块"""

import re
from PIL import Image, ImageDraw
from typing import Dict
from .visual_utils import load_font, combine_vertical


__all__ = ['create_color_statistics_image', 'combine_vertical']


def create_color_statistics_image(color_count: Dict[str, Dict], 
                                 total_beads: int,
                                 columns: int = 4) -> Image.Image:
    """
    创建颜色统计图像
    
    Args:
        color_count: 颜色统计字典
        total_beads: 拼豆总数
        columns: 列数
    
    Returns:
        统计表图像
    """
    # 按色号排序：先按字母分组，再按数字排序
    def _sort_key(item):
        color_id = item[0]
        match = re.match(r'([A-Za-z]+)(\d+)', color_id)
        if match:
            return (match.group(1), int(match.group(2)))
        return (color_id, 0)
    
    sorted_colors = sorted(color_count.items(), key=_sort_key)
    
    # 计算行数
    item_count = len(sorted_colors)
    rows = (item_count + columns - 1) // columns
    
    # 每个统计项的尺寸
    item_width = 150
    item_height = 30
    
    # 标题区域
    title_height = 50
    padding = 20
    
    # 图像尺寸
    img_width = columns * item_width + padding * 2
    img_height = rows * item_height + title_height + padding * 2
    
    # 创建白色背景
    img = Image.new('RGB', (img_width, img_height), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    # 加载字体
    font = load_font(16)
    title_font = load_font(22)
    
    # 绘制标题
    draw.text((img_width // 2, padding), "拼豆颜色统计", font=title_font, 
             fill=(0, 0, 0), anchor="mt")
    
    # 绘制统计项
    for index, (color_id, info) in enumerate(sorted_colors):
        col = index % columns
        row = index // columns
        
        x = padding + col * item_width
        y = title_height + padding + row * item_height
        
        # 绘制颜色方块
        square_size = 20
        draw.rectangle([x, y, x + square_size, y + square_size], 
                      fill=info['rgb'], outline=(100, 100, 100), width=1)
        
        # 绘制文字信息（仅色号和数量）
        text = f"{color_id} -> {info['count']}"
        draw.text((x + square_size + 8, y + square_size // 2), text, 
                 font=font, fill=(0, 0, 0), anchor="lm")
    
    # 绘制底部汇总
    summary_y = img_height - padding // 2
    summary_text = f"总计: {total_beads} 颗 | 使用颜色: {item_count} 种"
    draw.text((img_width // 2, summary_y), summary_text, font=font, 
             fill=(80, 80, 80), anchor="md")
    
    return img
