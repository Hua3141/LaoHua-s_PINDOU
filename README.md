# 拼豆模板生成器

一个将普通图像转换为拼豆模板（Perler Beads Template）的工具，支持图像尺寸调整、颜色映射、可视化输出和交互式调色。

## 功能特性

- **图像尺寸调整**：将输入图像调整到指定的拼豆网格尺寸
- **MARD色彩映射**：使用 `Colour/MARD_Color.csv` 中的221种标准拼豆颜色进行RGB色彩映射
- **自动裁剪白边**：保持宽高比时自动去除多余白边
- **宽高比联动**：修改宽度时高度自动按原图比例调整
- **交互式调色**：提供亮度、对比度、饱和度、色相、锐度调整
- **边缘加强**：使用Unsharp Mask锐化缓解下采样模糊
- **多种下采样方法**：
  - `lanczos`：高质量插值，平滑过渡
  - `mean`：区域均值，适合渐变图像
  - `median`：区域中值，抗噪性好
  - `mode`：区域众数，保留主导色
  - `direct`：直接映射到拼豆颜色后取众数
- **块聚合**：先缩放到目标尺寸的2x/4x/8x中间尺寸，再分块聚合，保留更多细节
- **Lab颜色空间**：在感知均匀的Lab空间计算颜色距离，匹配更符合人眼感知
- **Lab抖动**：使用Floyd-Steinberg误差扩散，在渐变区域模拟更多中间色调
- **可视化模板输出**：
  - 每个拼豆格子标注色号
  - 行列坐标标注
  - 每5格加粗网格线
  - 底部颜色统计表（按色号字母+数字分组排序）
- **独立输出目录**：每次生成结果保存在独立的子目录中

## 项目结构

```
PINDOU/
├── main.py                      # 程序入口
├── requirements.txt             # Python依赖
├── README.md                    # 项目说明
├── LICENSE                      # WTFPL许可证
├── build.bat                    # PyInstaller打包脚本
├── Src/                         # 源代码目录
│   ├── core/                    # 核心算法模块
│   │   ├── color_loader.py      # MARD颜色加载
│   │   ├── image_processor.py   # 图像处理
│   │   └── template_generator.py # 模板生成
│   ├── gui/                     # 图形界面模块
│   │   ├── gui.py               # 主界面
│   │   ├── gui_helper.py        # GUI辅助功能
│   │   ├── gui_generator.py     # GUI模板生成逻辑
│   │   └── color_dialog.py      # 调色对话框
│   ├── processing/              # 图像处理模块
│   │   └── color_adjuster.py    # 颜色调整算法
│   └── visualization/           # 可视化模块
│       ├── visual_grid.py       # 拼豆网格渲染
│       ├── visual_helper.py     # 颜色统计表
│       └── visual_utils.py      # 可视化工具函数
├── Colour/
│   └── MARD_Color.csv           # MARD拼豆颜色配置
├── Data_Waiting/                # 输入图像目录
└── Result/                      # 输出结果目录
```

## 安装

1. 克隆或下载项目到本地
2. 安装Python 3.8或更高版本
3. 安装依赖：

```bash
pip install -r requirements.txt
```

## 使用方法

### 图形界面方式（推荐）

```bash
python main.py
```

操作步骤：
1. 点击"浏览..."选择图像，或点击"从Data_Waiting选择"从输入目录选择
2. （可选）点击"调色"按钮调整图像颜色
3. 设置模板宽度、高度、输出分辨率等参数
4. 选择下采样方法、颜色空间等高级选项
5. 点击"生成模板"
6. 在 `Result` 目录中查看生成的结果

### 编程方式

```python
from Src import TemplateGenerator

# 创建生成器（50x50模板）
generator = TemplateGenerator(width=50, height=50, color_csv_path="Colour/MARD_Color.csv")

# 生成模板
result = generator.generate(
    image_path="Data_Waiting/your_image.jpg",
    output_dir="Result",
    maintain_aspect=True,
    bead_size=25,
    auto_crop=True,
    edge_enhance=False,
    downsample_method="lanczos",
    colorspace="rgb",
    block_scale=1,
    dither=False
)

print(f"输出目录: {result['output_dir']}")
```

## 输出文件

每次生成会在 `Result` 目录下创建一个以图像名和时间戳命名的子目录，包含：

- `mapped_template.png`：映射后的拼豆颜色图像
- `visual_template.png`：带网格、坐标、色号标注和统计表的可视化模板
- `color_report.txt`：详细的颜色统计报告

## 参数说明

### 尺寸与输出
- **模板宽度/高度**：输出模板的拼豆网格尺寸
- **保持宽高比**：是否保持原图比例（超出部分填充白边，或开启自动裁剪）
- **自动裁剪白边**：保持宽高比时自动去除填充的白边
- **输出分辨率**：每个拼豆格子的像素大小，数值越大输出图像越清晰

### 图像处理
- **边缘加强**：使用Unsharp Mask锐化，缓解下采样导致的模糊
- **下采样方法**：选择缩放到目标尺寸时的像素聚合策略
- **颜色空间**：`rgb`直接比较RGB距离，`lab`在感知均匀空间匹配颜色
- **块聚合倍数**：1x为直接下采样，2x/4x/8x先缩放到中间尺寸再聚合
- **Lab抖动**：仅在Lab颜色空间可用，通过误差扩散模拟更多中间色调

## 调色功能

调色对话框提供以下参数：
- 亮度（0.0 - 3.0）
- 对比度（0.0 - 3.0）
- 饱和度（0.0 - 3.0）
- 色相（-0.5 - 0.5）
- 锐度（0.0 - 3.0）

支持滑块拖动和数字输入框精确输入，可关闭实时预览以提高性能。

## 打包为EXE

项目提供 `build.bat` 脚本，使用PyInstaller打包为Windows可执行文件：

```powershell
.\build.bat
```

打包输出位置：`E:\Out\模板生成器\`

## 依赖

- Pillow >= 10.0.0
- numpy >= 1.24.0

## 许可证

WTFPL（Do What The Fuck You Want To Public License）
# 拼豆模板生成器

一个将普通图像转换为拼豆模板（Perler Beads Template）的工具，支持图像尺寸调整、颜色映射、可视化输出和交互式调色。

## 功能特性

- **图像尺寸调整**：将输入图像调整到指定的拼豆网格尺寸
- **MARD色彩映射**：使用 `Colour/MARD_Color.csv` 中的221种标准拼豆颜色进行RGB色彩映射
- **自动裁剪白边**：保持宽高比时自动去除多余白边
- **交互式调色**：提供亮度、对比度、饱和度、色相、锐度调整
- **可视化模板输出**：
  - 每个拼豆格子标注色号
  - 行列坐标标注
  - 每5格加粗网格线
  - 底部颜色统计表
- **独立输出目录**：每次生成结果保存在独立的子目录中

## 项目结构

```
PINDOU/
├── main.py                      # 程序入口
├── requirements.txt             # Python依赖
├── README.md                    # 项目说明
├── Src/                         # 源代码目录
│   ├── core/                    # 核心算法模块
│   │   ├── color_loader.py      # MARD颜色加载
│   │   ├── image_processor.py   # 图像处理
│   │   └── template_generator.py # 模板生成
│   ├── gui/                     # 图形界面模块
│   │   ├── gui.py               # 主界面
│   │   ├── gui_helper.py        # GUI辅助功能
│   │   ├── gui_generator.py     # GUI模板生成逻辑
│   │   └── color_dialog.py      # 调色对话框
│   ├── processing/              # 图像处理模块
│   │   └── color_adjuster.py    # 颜色调整算法
│   └── visualization/           # 可视化模块
│       ├── visual_grid.py       # 拼豆网格渲染
│       ├── visual_helper.py     # 颜色统计表
│       └── visual_utils.py      # 可视化工具函数
├── Colour/
│   └── MARD_Color.csv           # MARD拼豆颜色配置
├── Data_Waiting/                # 输入图像目录
└── Result/                      # 输出结果目录
```

## 安装

1. 克隆或下载项目到本地
2. 安装Python 3.8或更高版本
3. 安装依赖：

```bash
pip install -r requirements.txt
```

## 使用方法

### 图形界面方式（推荐）

```bash
python main.py
```

操作步骤：
1. 点击"浏览..."选择图像，或点击"从Data_Waiting选择"从输入目录选择
2. （可选）点击"调色"按钮调整图像颜色
3. 设置模板宽度、高度、输出分辨率等参数
4. 点击"生成模板"
5. 在 `Result` 目录中查看生成的结果

### 编程方式

```python
from Src import TemplateGenerator

# 创建生成器（50x50模板）
generator = TemplateGenerator(width=50, height=50, color_csv_path="Colour/MARD_Color.csv")

# 生成模板
result = generator.generate(
    image_path="Data_Waiting/your_image.jpg",
    output_dir="Result",
    maintain_aspect=True,
    bead_size=25,
    auto_crop=True
)

print(f"输出目录: {result['output_dir']}")
```

## 输出文件

每次生成会在 `Result` 目录下创建一个以图像名和时间戳命名的子目录，包含：

- `mapped_template.png`：映射后的拼豆颜色图像
- `visual_template.png`：带网格、坐标、色号标注和统计表的可视化模板
- `color_report.txt`：详细的颜色统计报告

## 参数说明

- **模板宽度/高度**：输出模板的拼豆网格尺寸
- **保持宽高比**：是否保持原图比例（超出部分填充白边，或开启自动裁剪）
- **自动裁剪白边**：保持宽高比时自动去除填充的白边
- **输出分辨率**：每个拼豆格子的像素大小，数值越大输出图像越清晰

## 调色功能

调色对话框提供以下参数：
- 亮度（0.0 - 3.0）
- 对比度（0.0 - 3.0）
- 饱和度（0.0 - 3.0）
- 色相（-0.5 - 0.5）
- 锐度（0.0 - 3.0）

支持滑块拖动和数字输入框精确输入，可关闭实时预览以提高性能。

## 依赖

- Pillow >= 10.0.0
- numpy >= 1.24.0

## 许可证

MIT License
