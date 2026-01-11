import os
import re
import json
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import ctypes
import shutil

# --- 配置常量 ---
COLOR_BG = "#1e1e1e"
COLOR_CARD = "#2d2d2d"
COLOR_ACCENT = "#68c0fe"  # 替换器主题色
COLOR_TEXT = "#eeeeee"
COLOR_TEXT_DIM = "#b0b0b0"
COLOR_SUCCESS = "#4caf50"
CONFIG_FILE = "replacer_config.json"

class Replacer:
    def __init__(self, root):
        self.root = root
        self.root.title("AkiACG TeaGFX Injection Toolkit")
        self.root.geometry("750x1000")
        self.root.configure(bg=COLOR_BG)

        self.font_main = ("Microsoft YaHei", 10)
        self.font_bold = ("Microsoft YaHei", 10, "bold")

        self.input_dir = tk.StringVar()  # 包含 svo/afb 的目录
        self.mod_dir = tk.StringVar()    # 包含修改后文件夹的目录
        self.output_dir = tk.StringVar() # 导出修改后文件的目录

        self.setup_ui()
        self.check_warning()

    def setup_ui(self):
        # Header
        header = tk.Frame(self.root, bg=COLOR_ACCENT, height=60)
        header.pack(fill="x", side="top")
        tk.Label(header, text="TEAGFX RESOURCE REPLACER", bg=COLOR_ACCENT, fg="white", 
                 font=("Consolas",14, "bold")).pack(pady=15)

        main_frame = tk.Frame(self.root, bg=COLOR_BG, padx=30, pady=10)
        main_frame.pack(fill="both", expand=True)

        self.create_path_row(main_frame, "原始资源目录 (Source SVO/AFB Dir):", self.input_dir, self.browse_input)
        self.create_path_row(main_frame, "修改贴图库 (Modded DDS Root):", self.mod_dir, self.browse_mod)
        self.create_path_row(main_frame, "保存输出目录 (Modified Export Dir):", self.output_dir, self.browse_output)

        # Progress
        tk.Label(main_frame, text="注入进度:", bg=COLOR_BG, fg=COLOR_TEXT_DIM, font=self.font_main).pack(anchor="w", pady=(15, 5))
        self.progress = ttk.Progressbar(main_frame, orient="horizontal", mode="determinate")
        self.progress.pack(fill="x")

        # Log
        tk.Label(main_frame, text="运行日志:", bg=COLOR_BG, fg=COLOR_TEXT_DIM, font=self.font_main).pack(anchor="w", pady=(15, 5))
        self.log_text = tk.Text(main_frame, bg=COLOR_CARD, fg=COLOR_TEXT, borderwidth=0, padx=10, pady=10, 
                                font=("Consolas", 9), insertbackground="white", height=15)
        self.log_text.pack(fill="both", expand=True)

        # Start Button
        btn_run = tk.Button(self.root, text="EXECUTE BATCH INJECTION", bg=COLOR_ACCENT, fg="white",
                           font=self.font_bold, relief="flat", height=2, cursor="hand2",
                           command=self.start_batch_injection)
        btn_run.pack(fill="x", side="bottom", padx=30, pady=20)

    def create_path_row(self, parent, label_text, var, command):
        tk.Label(parent, text=label_text, bg=COLOR_BG, fg=COLOR_TEXT, font=self.font_main).pack(anchor="w", pady=(10, 2))
        row = tk.Frame(parent, bg=COLOR_BG)
        row.pack(fill="x")
        tk.Entry(row, textvariable=var, bg=COLOR_CARD, fg=COLOR_TEXT, insertbackground="white", borderwidth=0).pack(side="left", fill="x", expand=True, ipady=5)
        tk.Button(row, text="BROWSE", bg="#444444", fg="white", relief="flat", command=command).pack(side="right", padx=(5, 0))

    def browse_input(self): self.input_dir.set(filedialog.askdirectory())
    def browse_mod(self): self.mod_dir.set(filedialog.askdirectory())
    def browse_output(self): self.output_dir.set(filedialog.askdirectory())

    def log(self, message, color=COLOR_TEXT):
        self.log_text.config(state="normal")
        self.log_text.insert(tk.END, f"> {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")
        self.root.update()

    def check_warning(self):
        """显示警告弹窗并阻塞主窗口交互"""
        # 1. 检查配置，决定是否跳过
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    if json.load(f).get("skip_warning"): return
            except: pass

        # 2. 创建弹窗
        warn_win = tk.Toplevel(self.root)
        warn_win.title("安全警告")
        
        # 设置弹窗尺寸并禁用缩放
        w_width, w_height = 400, 350
        warn_win.configure(bg=COLOR_CARD)
        warn_win.resizable(False, False)

        # 3. 让弹窗居中于主窗口
        self.root.update_idletasks()
        root_x = self.root.winfo_x()
        root_y = self.root.winfo_y()
        root_w = self.root.winfo_width()
        root_h = self.root.winfo_height()
        pos_x = root_x + (root_w // 2) - (w_width // 2)
        pos_y = root_y + (root_h // 2) - (w_height // 2)
        warn_win.geometry(f"{w_width}x{w_height}+{pos_x}+{pos_y}")

        # 4. 阻塞交互逻辑
        warn_win.transient(self.root) 
        warn_win.grab_set()          
        warn_win.focus_force()       

        # --- UI 内容 ---
        msg = "【关键警告】\n\n注入前请务必备份原始数据。替换的 DDS 大小必须与原图完全一致。"
        tk.Label(warn_win, text=msg, bg=COLOR_CARD, fg="#ffaa00", 
                 font=self.font_main, justify="left", wraplength=350).pack(pady=25)
        
        var = tk.BooleanVar()
        tk.Checkbutton(warn_win, text="下次不再提示", variable=var, 
                       bg=COLOR_CARD, fg=COLOR_TEXT_DIM, selectcolor=COLOR_BG,
                       activebackground=COLOR_CARD, activeforeground="white").pack()

        # 5. 定义内部关闭函数（确保能访问 warn_win 和 var）
        def close_warn():
            if var.get():
                try:
                    with open(CONFIG_FILE, "w") as f: 
                        json.dump({"skip_warning": True}, f)
                except: pass
            warn_win.grab_release() 
            warn_win.destroy()

        # 6. 确认按钮
        tk.Button(warn_win, text="朕知道了。", bg=COLOR_ACCENT, fg="white", 
                  font=self.font_bold, relief="flat", width=15,
                  command=close_warn, cursor="hand2").pack(pady=20)
        
    def start_batch_injection(self):
        src_root, mod_root, dst_root = self.input_dir.get(), self.mod_dir.get(), self.output_dir.get()
        if not all([src_root, mod_root, dst_root]):
            messagebox.showwarning("Warning", "请完整填写所有路径！")
            return

        # 扫描 svo, afb
        files_to_process = []
        for root, _, files in os.walk(src_root):
            for f in files:
                if f.lower().endswith((".svo", ".afb")):
                    files_to_process.append(os.path.join(root, f))

        self.progress["maximum"] = len(files_to_process)
        
        for idx, fpath in enumerate(files_to_process):
            # 计算输出路径，保持原结构
            rel_path = os.path.relpath(fpath, src_root)
            out_fpath = os.path.join(dst_root, rel_path)
            os.makedirs(os.path.dirname(out_fpath), exist_ok=True)
            
            # 对应的修改文件夹名称（Extractor 生成的格式：文件名_后缀）
            mod_folder_name = os.path.basename(fpath).replace(".", "_")
            specific_mod_path = os.path.join(mod_root, mod_folder_name)

            self.log(f"正在处理: {rel_path}")
            self.process_single_container(fpath, out_fpath, specific_mod_path)
            self.progress["value"] = idx + 1
        
        messagebox.showinfo("Success", "批量注入完成！")

    def process_single_container(self, src, dst, mod_folder):
        """核心注入逻辑"""
        shutil.copy2(src, dst) # 先复制到输出位置
        if not os.path.exists(mod_folder):
            self.log(f"跳过: 未发现修改文件夹 {os.path.basename(mod_folder)}")
            return

        with open(dst, "rb") as f: data = f.read()
        matches = [m.start() for m in re.finditer(b'DDS ', data)]
        
        # AFB 文件名还原逻辑
        clean_names = []
        if src.lower().endswith(".afb"):
            names = re.findall(rb'[\w\-\.]+\.dds', data, re.IGNORECASE)
            for n in names:
                s = n.decode('utf-8', errors='ignore')
                if s not in clean_names: clean_names.append(s)

        with open(dst, "r+b") as f:
            for i, start in enumerate(matches):
                next_m = matches[i+1] if i+1 < len(matches) else len(data)
                chunk = data[start:next_m]
                pof = re.search(b'POF', chunk)
                end = (start + pof.start()) if pof else next_m
                orig_size = end - start

                fname = clean_names[i] if i < len(clean_names) else f"tex_{i:03d}.dds"
                mod_file = os.path.join(mod_folder, fname)

                if os.path.exists(mod_file):
                    new_data = open(mod_file, "rb").read()
                    if len(new_data) == orig_size:
                        f.seek(start)
                        f.write(new_data)
                        self.log(f"  [OK] 已替换: {fname}", COLOR_SUCCESS)
                    else:
                        self.log(f"  [ERR] 大小不符: {fname} (原:{orig_size} 新:{len(new_data)})", "#ff5555")
if __name__ == "__main__":
    import ctypes
    
    # --- 新增 DPI 自适应代码 ---
    try:
        # 告诉 Windows 该程序支持 DPI 感知
        # 针对 Windows 10/11
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            # 针对旧版 Windows (7/8)
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass # 如果非 Windows 系统则跳过

    app_root = tk.Tk()
    Replacer(app_root)
    app_root.mainloop()