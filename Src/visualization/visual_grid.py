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
    
    # 添加网格线（每5格加粗）——在转PIL之前用numpy操作，显著提速
    if show_grid:
        _draw_grid(vis_array, mard_array, bead_size, coord_margin)
    
    vis_image = Image.fromarray(vis_array)
    draw = ImageDraw.Draw(vis_image)
    
    # 加载字体
    font_size = max(10, int(bead_size * 0.4))
    coord_font_size = max(12, int(bead_size * 0.5))
    font = load_font(font_size)
    coord_font = load_font(coord_font_size)
    
    # 添加坐标标注
    if show_coordinates:
        _draw_coordinates(draw, width, height, bead_size, coord_margin, coord_font)
    
    # 添加色号标注
    if show_labels and bead_size >= 15:
        _draw_color_labels(vis_image, mard_array, rgb_to_id, bead_size, coord_margin, font)
    
    return vis_image


def _draw_grid(vis_array: np.ndarray, mard_array: np.ndarray, bead_size: int, coord_margin: int):
    """
    在numpy数组上绘制网格线（避免大量PIL draw.line调用）
    
    每5格的分界线会根据相邻拼豆颜色的亮度自动选择黑色或白色，
    确保在浅色和深色区域都能清晰可见。
    绘制顺序：先细线，后粗线，避免后绘制的细线覆盖粗线。
    """
    height, width = mard_array.shape[:2]
    bead_area_bottom = coord_margin + height * bead_size
    bead_area_right = coord_margin + width * bead_size
    thin_color = (200, 200, 200)
    
    # 第一轮：绘制所有细垂直线（跳过图像右边界）
    for x in range(width + 1):
        if x % 5 != 0:
            x_pos = x * bead_size + coord_margin
            if x_pos >= vis_array.shape[1]:
                continue
            vis_array[coord_margin:bead_area_bottom, x_pos, :] = thin_color
    
    # 第二轮：绘制所有细水平线（跳过图像下边界）
    for y in range(height + 1):
        if y % 5 != 0:
            y_pos = y * bead_size + coord_margin
            if y_pos >= vis_array.shape[0]:
                continue
            vis_array[y_pos, coord_margin:bead_area_right, :] = thin_color
    
    # 第三轮：绘制加粗垂直线（每5格一根），按相邻格子颜色自适应
    for x in range(0, width + 1, 5):
        x_pos = x * bead_size + coord_margin
        # 限制粗线范围在有效区域内
        x_slice_start = max(0, x_pos - 1)
        x_slice_end = min(vis_array.shape[1], x_pos + 2)
        for y in range(height):
            y_start = y * bead_size + coord_margin
            y_end = (y + 1) * bead_size + coord_margin
            
            # 根据相邻格子的颜色决定分界线颜色
            if x == 0:
                ref_color = mard_array[y, 0]
            elif x == width:
                ref_color = mard_array[y, width - 1]
            else:
                left = mard_array[y, x - 1].astype(np.float32)
                right = mard_array[y, x].astype(np.float32)
                ref_color = ((left + right) / 2).astype(np.uint8)
            
            line_color = _get_contrast_color(ref_color)
            vis_array[y_start:y_end, x_slice_start:x_slice_end, :] = line_color
    
    # 第四轮：绘制加粗水平线（每5格一根），按相邻格子颜色自适应
    for y in range(0, height + 1, 5):
        y_pos = y * bead_size + coord_margin
        y_slice_start = max(0, y_pos - 1)
        y_slice_end = min(vis_array.shape[0], y_pos + 2)
        for x in range(width):
            x_start = x * bead_size + coord_margin
            x_end = (x + 1) * bead_size + coord_margin
            
            # 根据相邻格子的颜色决定分界线颜色
            if y == 0:
                ref_color = mard_array[0, x]
            elif y == height:
                ref_color = mard_array[height - 1, x]
            else:
                top = mard_array[y - 1, x].astype(np.float32)
                bottom = mard_array[y, x].astype(np.float32)
                ref_color = ((top + bottom) / 2).astype(np.uint8)
            
            line_color = _get_contrast_color(ref_color)
            vis_array[y_slice_start:y_slice_end, x_start:x_end, :] = line_color


def _get_contrast_color(color) -> tuple:
    """
    根据颜色亮度返回对比色（黑或白）
    
    Args:
        color: RGB颜色数组或元组
    
    Returns:
        亮度高返回黑色，亮度低返回白色
    """
    brightness = int(np.mean(color))
    if brightness > 128:
        return (0, 0, 0)
    else:
        return (255, 255, 255)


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


def _draw_color_labels(image: Image.Image, mard_array: np.ndarray, 
                       rgb_to_id: Dict, bead_size: int, coord_margin: int, font):
    """
    绘制色号标注
    
    优化策略：
    - 每个色号只渲染一次文字位图（带描边）并缓存
    - 然后在每个出现该颜色的格子中心批量 paste
    避免对成千上万个格子重复调用 draw.text，显著提速。
    """
    height, width = mard_array.shape[:2]
    stroke_width = max(1, bead_size // 20)
    
    # 临时 Draw 用于测量文字包围盒
    tmp_draw = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    
    # 缓存每个色号的文字位图（RGBA透明背景）
    text_cache = {}
    for rgb, color_id in rgb_to_id.items():
        text = str(color_id)
        bbox = tmp_draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
        txt_w = bbox[2] - bbox[0]
        txt_h = bbox[3] - bbox[1]
        
        brightness = int(np.mean(rgb))
        if brightness > 128:
            text_color = (0, 0, 0, 255)
            outline_color = (255, 255, 255, 255)
        else:
            text_color = (255, 255, 255, 255)
            outline_color = (0, 0, 0, 255)
        
        txt_img = Image.new('RGBA', (txt_w, txt_h), (255, 255, 255, 0))
        txt_draw = ImageDraw.Draw(txt_img)
        txt_draw.text((-bbox[0], -bbox[1]), text, font=font,
                     fill=text_color, stroke_width=stroke_width,
                     stroke_fill=outline_color)
        text_cache[rgb] = txt_img
    
    # 批量 paste 到每个格子中心
    for y in range(height):
        for x in range(width):
            rgb = tuple(mard_array[y, x])
            if rgb not in text_cache:
                continue
            txt_img = text_cache[rgb]
            text_x = x * bead_size + bead_size // 2 + coord_margin
            text_y = y * bead_size + bead_size // 2 + coord_margin
            paste_x = text_x - txt_img.width // 2
            paste_y = text_y - txt_img.height // 2
            image.paste(txt_img, (paste_x, paste_y), txt_img)
