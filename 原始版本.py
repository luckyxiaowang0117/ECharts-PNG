import json
import os
import tkinter as tk
from tkinter import scrolledtext, filedialog, messagebox
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time

class EChartsExporter:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ECharts 图表导出工具")
        self.root.geometry("950x750")
        
        # 标题
        title = tk.Label(self.root, text="📊 ECharts 图表导出工具", 
                        font=("微软雅黑", 14, "bold"), fg="#2c3e50")
        title.pack(pady=10)
        
        # 说明
        info = tk.Label(self.root, text="粘贴 ECharts JSON 配置代码，点击导出即可获得图表图片", 
                       font=("微软雅黑", 9), fg="#7f8c8d")
        info.pack()
        
        # 代码编辑区
        frame = tk.Frame(self.root)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.text = scrolledtext.ScrolledText(frame, font=("Consolas", 11), 
                                              wrap=tk.NONE, undo=True)
        self.text.pack(fill=tk.BOTH, expand=True)
        
        # 按钮区域
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10)
        
        export_btn = tk.Button(btn_frame, text="🚀 导出图片", command=self.export_chart,
                              bg="#27ae60", fg="white", font=("微软雅黑", 11, "bold"),
                              width=15, height=1, cursor="hand2")
        export_btn.pack(side=tk.LEFT, padx=10)
        
        example_btn = tk.Button(btn_frame, text="📋 加载示例", command=self.load_example,
                               bg="#3498db", fg="white", font=("微软雅黑", 11),
                               width=15, height=1, cursor="hand2")
        example_btn.pack(side=tk.LEFT, padx=10)
        
        clear_btn = tk.Button(btn_frame, text="🗑️ 清空", command=self.clear_text,
                             bg="#95a5a6", fg="white", font=("微软雅黑", 11),
                             width=15, height=1, cursor="hand2")
        clear_btn.pack(side=tk.LEFT, padx=10)
        
        # 状态栏
        self.status = tk.Label(self.root, text="✅ 就绪，请粘贴代码", 
                               font=("微软雅黑", 9), fg="#27ae60", pady=5)
        self.status.pack()
        
    def load_example(self):
        """加载示例"""
        example = '''{
  "title": {
    "text": "超声波纵波在钢中传播的声压随距离衰减曲线",
    "left": "center",
    "top": "5px"
  },
  "tooltip": {
    "trigger": "axis"
  },
  "xAxis": {
    "type": "category",
    "name": "传播距离 (mm)",
    "data": [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
  },
  "yAxis": {
    "type": "value",
    "name": "归一化声压 (dB)"
  },
  "series": [
    {
      "name": "声压衰减",
      "type": "line",
      "data": [0, -1.5, -3.2, -5.1, -7.3, -9.8, -12.5, -15.4, -18.5, -21.8, -25.2],
      "label": {
        "show": true,
        "position": "top"
      }
    }
  ],
  "grid": {
    "left": "5%",
    "right": "5%",
    "top": "20%",
    "bottom": "5%",
    "containLabel": true
  }
}'''
        self.text.delete(1.0, tk.END)
        self.text.insert(1.0, example)
        self.status.config(text="✅ 已加载示例代码", fg="#27ae60")
        
    def clear_text(self):
        self.text.delete(1.0, tk.END)
        self.status.config(text="✅ 已清空", fg="#27ae60")
        
    def export_chart(self):
        code = self.text.get(1.0, tk.END).strip()
        
        if not code:
            messagebox.showwarning("警告", "请先粘贴或输入 ECharts 配置代码！")
            return
        
        # 验证 JSON
        try:
            json.loads(code)
        except json.JSONDecodeError as e:
            messagebox.showerror("JSON 格式错误", f"代码不是有效的 JSON 格式：\n\n{str(e)}")
            return
        
        # 选择保存路径
        save_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG 图片", "*.png"), ("JPEG 图片", "*.jpg")],
            initialfile="echarts_chart.png"
        )
        
        if not save_path:
            return
        
        # 更新状态
        self.status.config(text="⏳ 正在生成图表，请稍候...", fg="#f39c12")
        self.root.update()
        
        # 生成图表
        self._generate_image(code, save_path)
    
    def _generate_image(self, code, save_path):
        """生成图表图片"""
        driver = None
        try:
            # 配置 Chrome 选项
            chrome_options = Options()
            chrome_options.add_argument('--headless')  # 无头模式
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--window-size=1200,800')
            
            # 自动管理 ChromeDriver
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            
            # 创建 HTML 内容
            html_content = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; }}
        body {{ 
            background: white;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
        }}
        #chart {{ 
            width: 1000px; 
            height: 600px;
        }}
    </style>
</head>
<body>
    <div id="chart"></div>
    <script>
        var chart = echarts.init(document.getElementById('chart'));
        var option = {code};
        chart.setOption(option);
    </script>
</body>
</html>'''
            
            # 保存临时 HTML 文件
            temp_html = os.path.join(os.path.dirname(save_path), "temp_chart.html")
            with open(temp_html, "w", encoding="utf-8") as f:
                f.write(html_content)
            
            # 打开 HTML 文件
            driver.get(f"file:///{temp_html}")
            
            # 等待图表渲染
            time.sleep(2)
            
            # 截图
            driver.save_screenshot(save_path)
            
            # 关闭驱动
            driver.quit()
            
            # 删除临时文件
            os.remove(temp_html)
            
            # 更新 UI
            self.root.after(0, self._export_success, save_path)
            
        except Exception as e:
            if driver:
                driver.quit()
            self.root.after(0, self._export_error, str(e))
    
    def _export_success(self, save_path):
        self.status.config(text=f"✅ 导出成功！{os.path.basename(save_path)}", fg="#27ae60")
        messagebox.showinfo("导出成功", f"图片已保存至：\n{save_path}")
    
    def _export_error(self, error_msg):
        self.status.config(text="❌ 导出失败", fg="#e74c3c")
        messagebox.showerror("导出失败", f"错误信息：\n{error_msg}\n\n请确保：\n1. Chrome 浏览器已安装\n2. 网络连接正常")
    
    def run(self):
        """启动程序"""
        self.root.mainloop()

if __name__ == "__main__":
    print("正在启动 ECharts 导出工具...")
    print("首次运行会自动下载 ChromeDriver，请稍等...")
    app = EChartsExporter()
    app.run()