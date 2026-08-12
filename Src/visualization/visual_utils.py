"""可视化工具模块"""

from PIL import Image, ImageFont


def load_font(size: int):
    """
    加载字体
    
    Args:
        size: 字体大小
    
    Returns:
        PIL字体对象
    """
    font_paths = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/arial.ttf",
    ]
    
    for font_path in font_paths:
        try:
            return ImageFont.truetype(font_path, size)
        except:
            continue
    
    return ImageFont.load_default()


def combine_vertical(top_img: Image.Image, bottom_img: Image.Image) -> Image.Image:
    """
    垂直拼接两张图像
    
    Args:
        top_img: 上方图像
        bottom_img: 下方图像
    
    Returns:
        拼接后的图像
    """
    max_width = max(top_img.width, bottom_img.width)
    
    combined = Image.new('RGB', (max_width, top_img.height + bottom_img.height), (255, 255, 255))
    
    x1 = (max_width - top_img.width) // 2
    combined.paste(top_img, (x1, 0))
    
    x2 = (max_width - bottom_img.width) // 2
    combined.paste(bottom_img, (x2, top_img.height))
    
    return combined
