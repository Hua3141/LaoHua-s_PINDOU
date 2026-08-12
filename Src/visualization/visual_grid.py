"""可视化拼豆模板网格模块"""

from PIL import Image, ImageDraw, ImageFont
import numpy as np
from typing import Dict
from .visual_utils import load_font


def create_visual_template(mard_array: np.ndarray, 
                          color_count: Dict[str, Dict],
                          bead_size: int = 20, 
                          show_grid: bool = True,
                          show_labels: bool = True,
                          show_coordinates: bool = True) -> Image.Image:
    """
    创建可视化的拼豆模板（带网格、色号标注和坐标）
    
    Args:
        mard_array: 拼豆颜色数组
        color_count: 颜色统计字典（包含色号信息）
        bead_size: 每个拼豆在输出图像中的像素大小
        show_grid: 是否显示网格线
        show_labels: 是否显示色号标注
        show_coordinates: 是否显示行列坐标
    
    Returns:
        可视化模板图像
    """
    height, width = mard_array.shape[:2]
    
    # 计算坐标标注区域的大小
    coord_margin = bead_size * 2 if show_coordinates else 0
    
    # 创建放大后的图像（包含坐标标注区域）
    vis_width = width * bead_size + coord_margin
    vis_height = height * bead_size + coord_margin
    vis_array = np.ones((vis_height, vis_width, 3), dtype=np.uint8) * 255
    
    # 创建RGB到色号的映射
    rgb_to_id = {}
    for color_id, info in color_count.items():
        rgb_to_id[tuple(info['rgb'])] = color_id
    
    # 填充每个拼豆（偏移坐标标注区域）
    for y in range(height):
        for x in range(width):
            color = mard_array[y, x]
            y_start = y * bead_size + coord_margin
            y_end = (y + 1) * bead_size + coord_margin
            x_start = x * bead_size + coord_margin
            x_end = (x + 1) * bead_size + coord_margin
            
            vis_array[y_start:y_end, x_start:x_end] = color
    
    vis_image = Image.fromarray(vis_array)
    draw = ImageDraw.Draw(vis_image)
    
    # 加载字体
    font_size = max(10, int(bead_size * 0.4))
    coord_font_size = max(12, int(bead_size * 0.5))
    font = load_font(font_size)
    coord_font = load_font(coord_font_size)
    
    # 添加网格线（每5格加粗）
    if show_grid:
        _draw_grid(draw, width, height, bead_size, coord_margin, vis_width, vis_height)
    
    # 添加坐标标注
    if show_coordinates:
        _draw_coordinates(draw, width, height, bead_size, coord_margin, coord_font)
    
    # 添加色号标注
    if show_labels and bead_size >= 15:
        _draw_color_labels(draw, mard_array, rgb_to_id, bead_size, coord_margin, font)
    
    return vis_image


def _draw_grid(draw, width, height, bead_size, coord_margin, vis_width, vis_height):
    """绘制网格线"""
    # 绘制垂直线
    for x in range(width + 1):
        x_pos = x * bead_size + coord_margin
        if x % 5 == 0:
            draw.line([(x_pos, coord_margin), (x_pos, vis_height)], 
                    fill=(100, 100, 100), width=3)
        else:
            draw.line([(x_pos, coord_margin), (x_pos, vis_height)], 
                    fill=(200, 200, 200), width=1)
    
    # 绘制水平线
    for y in range(height + 1):
        y_pos = y * bead_size + coord_margin
        if y % 5 == 0:
            draw.line([(coord_margin, y_pos), (vis_width, y_pos)], 
                    fill=(100, 100, 100), width=3)
        else:
            draw.line([(coord_margin, y_pos), (vis_width, y_pos)], 
                    fill=(200, 200, 200), width=1)


def _draw_coordinates(draw, width, height, bead_size, coord_margin, coord_font):
    """绘制行列坐标"""
    # 顶部列坐标（1到width）
    for x in range(width):
        coord_x = x * bead_size + bead_size // 2 + coord_margin
        coord_y = coord_margin // 2
        draw.text((coord_x, coord_y), str(x + 1), font=coord_font, 
                fill=(0, 0, 0), anchor="mm")
    
    # 左侧行坐标（1到height）
    for y in range(height):
        coord_x = coord_margin // 2
        coord_y = y * bead_size + bead_size // 2 + coord_margin
        draw.text((coord_x, coord_y), str(y + 1), font=coord_font, 
                fill=(0, 0, 0), anchor="mm")


def _draw_color_labels(draw, mard_array, rgb_to_id, bead_size, coord_margin, font):
    """绘制色号标注"""
    height, width = mard_array.shape[:2]
    
    for y in range(height):
        for x in range(width):
            color = tuple(mard_array[y, x])
            if color in rgb_to_id:
                color_id = rgb_to_id[color]
                
                text_x = x * bead_size + bead_size // 2 + coord_margin
                text_y = y * bead_size + bead_size // 2 + coord_margin
                
                brightness = sum(color) / 3
                if brightness > 128:
                    text_color = (0, 0, 0)
                    outline_color = (255, 255, 255)
                else:
                    text_color = (255, 255, 255)
                    outline_color = (0, 0, 0)
                
                outline_width = max(1, bead_size // 20)
                for adj_x in range(-outline_width, outline_width + 1):
                    for adj_y in range(-outline_width, outline_width + 1):
                        if adj_x != 0 or adj_y != 0:
                            draw.text((text_x + adj_x, text_y + adj_y), 
                                    color_id, font=font, 
                                    fill=outline_color,
                                    anchor="mm")
                draw.text((text_x, text_y), color_id, font=font, 
                        fill=text_color, anchor="mm")
