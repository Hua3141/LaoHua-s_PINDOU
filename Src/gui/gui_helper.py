"""GUI辅助功能模块"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import os
from .color_dialog import ColorAdjustmentDialog
from .crop_rotate_dialog import CropRotateDialog
from .bg_removal_dialog import BackgroundRemovalDialog


class GUIHelper:
    """GUI辅助类"""
    
    def __init__(self, gui):
        """
        初始化辅助类
        
        Args:
            gui: PerlerBeadGUI实例
        """
        self.gui = gui
        
    def browse_file(self):
        """浏览选择文件"""
        filename = filedialog.askopenfilename(
            title="选择图像文件",
            filetypes=[("图像文件", "*.jpg *.jpeg *.png *.bmp *.gif"), ("所有文件", "*.*")]
        )
        if filename:
            self.gui.set_original_image(filename)
            self.gui.log(f"已选择文件: {filename}")
            
    def browse_input_dir(self):
        """从Data_Waiting目录选择文件"""
        if not os.path.exists(self.gui.input_dir):
            messagebox.showwarning("警告", f"输入目录 {self.gui.input_dir} 不存在！")
            return
            
        files = [f for f in os.listdir(self.gui.input_dir) 
                if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.gif'))]
        
        if not files:
            messagebox.showinfo("提示", f"{self.gui.input_dir} 目录中没有图像文件！")
            return
            
        dialog = tk.Toplevel(self.gui.root)
        dialog.title("选择图像")
        dialog.geometry("300x400")
        
        ttk.Label(dialog, text="选择要处理的图像:").pack(pady=10)
        
        listbox = tk.Listbox(dialog)
        listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        for f in files:
            listbox.insert(tk.END, f)
            
        def on_select():
            selection = listbox.curselection()
            if selection:
                filename = files[selection[0]]
                filepath = os.path.join(self.gui.input_dir, filename)
                self.gui.set_original_image(filepath)
                self.gui.log(f"已选择文件: {filepath}")
                dialog.destroy()
                
        ttk.Button(dialog, text="确定", command=on_select).pack(pady=10)
        
    def show_image(self, image_path, canvas):
        """
        在画布上显示图像
        
        Args:
            image_path: 图像路径
            canvas: 画布对象
        """
        try:
            img = Image.open(image_path)
            img.thumbnail((300, 300), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            
            canvas.delete("all")
            x = (300 - img.width) // 2
            y = (300 - img.height) // 2
            canvas.create_image(x, y, anchor=tk.NW, image=photo)
            canvas.image = photo
            
        except Exception as e:
            self.gui.log(f"显示图像失败: {str(e)}")
    
    def open_color_dialog(self):
        """打开调色对话框"""
        if not self.gui.current_image_path:
            messagebox.showwarning("警告", "请先选择图像文件！")
            return
        
        try:
            # 加载基础图像（裁剪旋转后的图像优先）
            original_img = self.gui.base_image.copy() if self.gui.base_image is not None \
                          else Image.open(self.gui.current_image_path).convert('RGB')
            
            # 打开调色对话框
            dialog = ColorAdjustmentDialog(self.gui.root, original_img)
            adjusted = dialog.show()
            
            if adjusted is not None:
                self.gui.adjusted_image = adjusted
                self.gui.adjust_status_var.set("已调色")
                self.gui.log("✓ 图像调色已应用")
                
                # 更新输入预览（会同步应用边缘加强状态）
                self.gui._update_input_preview()
            else:
                self.gui.log("  取消调色")
                
        except Exception as e:
            self.gui.log(f"✗ 打开调色对话框失败: {str(e)}")
            messagebox.showerror("错误", f"调色失败:\n{str(e)}")
    
    def open_crop_rotate_dialog(self):
        """打开裁剪旋转对话框"""
        if not self.gui.current_image_path:
            messagebox.showwarning("警告", "请先选择图像文件！")
            return
        
        try:
            # 加载基础图像
            original_img = self.gui.base_image.copy() if self.gui.base_image is not None \
                          else Image.open(self.gui.current_image_path).convert('RGB')
            
            # 打开裁剪旋转对话框
            dialog = CropRotateDialog(self.gui.root, original_img)
            result = dialog.show()
            
            if result is not None:
                self.gui.apply_crop_rotate(result)
            else:
                self.gui.log("  取消裁剪旋转")
                
        except Exception as e:
            self.gui.log(f"✗ 打开裁剪旋转对话框失败: {str(e)}")
            messagebox.showerror("错误", f"裁剪旋转失败:\n{str(e)}")
    
    def open_bg_removal_dialog(self):
        """打开背景去除对话框"""
        if not self.gui.current_image_path:
            messagebox.showwarning("警告", "请先选择图像文件！")
            return
        
        try:
            # 加载基础图像
            original_img = self.gui.base_image.copy() if self.gui.base_image is not None \
                          else Image.open(self.gui.current_image_path).convert('RGB')
            
            # 打开背景去除对话框
            dialog = BackgroundRemovalDialog(self.gui.root, original_img)
            result = dialog.show()
            
            if result is not None:
                self.gui.apply_bg_removal(result)
            else:
                self.gui.log("  取消背景去除")
                
        except Exception as e:
            self.gui.log(f"✗ 打开背景去除对话框失败: {str(e)}")
            messagebox.showerror("错误", f"背景去除失败:\n{str(e)}")
    
    def _show_pil_image(self, image, canvas):
        """
        在画布上显示PIL图像
        
        Args:
            image: PIL图像对象
            canvas: 画布对象
        """
        try:
            img = image.copy()
            img.thumbnail((300, 300), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            
            canvas.delete("all")
            x = (300 - img.width) // 2
            y = (300 - img.height) // 2
            canvas.create_image(x, y, anchor=tk.NW, image=photo)
            canvas.image = photo
            
        except Exception as e:
            self.gui.log(f"显示图像失败: {str(e)}")
            
    def open_output_dir(self):
        """打开输出目录（打开最新生成的子目录）"""
        if not os.path.exists(self.gui.output_dir):
            messagebox.showwarning("警告", f"输出目录 {self.gui.output_dir} 不存在！")
            return
        
        # 获取所有子目录
        subdirs = [os.path.join(self.gui.output_dir, d) for d in os.listdir(self.gui.output_dir)
                  if os.path.isdir(os.path.join(self.gui.output_dir, d))]
        
        if subdirs:
            # 按修改时间排序，打开最新的
            latest_dir = max(subdirs, key=os.path.getmtime)
            os.startfile(latest_dir)
        else:
            # 如果没有子目录，打开主输出目录
            os.startfile(self.gui.output_dir)
            
    def show_color_report(self):
        """显示颜色报告（显示最新生成的报告）"""
        if not os.path.exists(self.gui.output_dir):
            messagebox.showwarning("警告", "颜色报告不存在，请先生成模板！")
            return
        
        # 获取所有子目录
        subdirs = [os.path.join(self.gui.output_dir, d) for d in os.listdir(self.gui.output_dir)
                  if os.path.isdir(os.path.join(self.gui.output_dir, d))]
        
        if subdirs:
            # 按修改时间排序，查找最新的报告
            latest_dir = max(subdirs, key=os.path.getmtime)
            report_path = os.path.join(latest_dir, "color_report.txt")
            if os.path.exists(report_path):
                os.startfile(report_path)
            else:
                messagebox.showwarning("警告", "颜色报告不存在，请先生成模板！")
        else:
            messagebox.showwarning("警告", "颜色报告不存在，请先生成模板！")
