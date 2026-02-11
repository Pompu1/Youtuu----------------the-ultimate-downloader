import tkinter as tk
from tkinter import ttk, messagebox, Menu
import yt_dlp
import threading
import os
import sys
import subprocess
import time

# --- Helper: Convert HH:MM:SS to Seconds ---
def time_to_seconds(time_str):
    try:
        parts = list(map(int, time_str.split(':')))
        if len(parts) == 3: return parts[0]*3600 + parts[1]*60 + parts[2]
        elif len(parts) == 2: return parts[0]*60 + parts[1]
        else: return parts[0]
    except: return None

class YoutubeDownloaderUI:
    def __init__(self, root):
        self.root = root
        self.root.title("youtuu (^--^)") 
        self.root.geometry("650x700")
        self.root.resizable(False, False)

        # --- THEME DEFINITIONS ---
        self.themes = {
            "Matrix": {
                "bg": "#000000", "fg": "#00FF41",
                "field_bg": "#0d1117", "field_fg": "#00FF41",
                "bar_bg": "#003B00", "bar_fg": "#00FF41"
            },
            "Light": {
                "bg": "#f0f0f0", "fg": "#000000",
                "field_bg": "#ffffff", "field_fg": "#000000",
                "bar_bg": "#e1e1e1", "bar_fg": "#0078d7"
            },
            "Dark": {
                "bg": "#2b2b2b", "fg": "#ffffff",
                "field_bg": "#3c3f41", "field_fg": "#ffffff",
                "bar_bg": "#3c3f41", "bar_fg": "#4b6eaf"
            },
            # --- VALORANT THEMES ---
            "Jett (Windwalker)": {
                "bg": "#E3E8F0", "fg": "#3E546A",
                "field_bg": "#FFFFFF", "field_fg": "#3E546A",
                "bar_bg": "#B0C4DE", "bar_fg": "#58A7D8"
            },
            "Phoenix (Ignite)": {
                "bg": "#212121", "fg": "#FF8C00",
                "field_bg": "#303030", "field_fg": "#FF8C00",
                "bar_bg": "#4D2C19", "bar_fg": "#FF4500"
            },
            "Sage (Healer)": {
                "bg": "#F0F5F1", "fg": "#005F4B",
                "field_bg": "#FFFFFF", "field_fg": "#005F4B",
                "bar_bg": "#A3C9C0", "bar_fg": "#00BFA5"
            },
            "Reyna (Empress)": {
                "bg": "#1A0F24", "fg": "#D64693",
                "field_bg": "#2A1A38", "field_fg": "#D64693",
                "bar_bg": "#4A2A57", "bar_fg": "#FF00FF"
            },
            "Cypher (Surveillance)": {
                "bg": "#F5F5F5", "fg": "#1C3F6E",
                "field_bg": "#FFFFFF", "field_fg": "#1C3F6E",
                "bar_bg": "#D4AF37", "bar_fg": "#1C3F6E"
            }
        }

        # --- MENU ---
        menubar = Menu(root)
        root.config(menu=menubar)
        view_menu = Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        
        # Standard Themes
        view_menu.add_command(label="Matrix Theme", command=lambda: self.apply_theme("Matrix"))
        view_menu.add_command(label="Light Theme", command=lambda: self.apply_theme("Light"))
        view_menu.add_command(label="Dark Theme", command=lambda: self.apply_theme("Dark"))
        view_menu.add_separator()
        
        # Valorant Themes
        view_menu.add_command(label="Jett (Windwalker)", command=lambda: self.apply_theme("Jett (Windwalker)"))
        view_menu.add_command(label="Phoenix (Ignite)", command=lambda: self.apply_theme("Phoenix (Ignite)"))
        view_menu.add_command(label="Sage (Healer)", command=lambda: self.apply_theme("Sage (Healer)"))
        view_menu.add_command(label="Reyna (Empress)", command=lambda: self.apply_theme("Reyna (Empress)"))
        view_menu.add_command(label="Cypher (Surveillance)", command=lambda: self.apply_theme("Cypher (Surveillance)"))

        # --- UI LAYOUT ---
        # 1. URL Section
        self.url_frame = tk.LabelFrame(root, text=" Video Source ")
        self.url_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Label(self.url_frame, text="YouTube URL:").pack(anchor="w", padx=5)
        self.url_entry = tk.Entry(self.url_frame, width=70, relief="flat") 
        self.url_entry.pack(fill="x", pady=5, padx=5)

        self.src_opts = tk.Frame(self.url_frame)
        self.src_opts.pack(fill="x", padx=5, pady=(0, 5))
        
        self.playlist_var = tk.BooleanVar(value=False)
        self.playlist_check = tk.Checkbutton(self.src_opts, text="Download Playlist", variable=self.playlist_var)
        self.playlist_check.pack(side="left", padx=(0, 15))

        self.live_wait_var = tk.BooleanVar(value=False)
        self.live_check = tk.Checkbutton(self.src_opts, text="Wait for Livestream", variable=self.live_wait_var)
        self.live_check.pack(side="left")

        # 2. Options Section
        self.opts_frame = tk.LabelFrame(root, text=" Download Options ")
        self.opts_frame.pack(fill="x", padx=10, pady=5)

        row1 = tk.Frame(self.opts_frame)
        row1.pack(fill="x", pady=5)
        
        tk.Label(row1, text="Format:").pack(side="left", padx=5)
        self.format_var = tk.StringVar(value="MP4 (Video + Audio)")
        self.format_combo = ttk.Combobox(row1, textvariable=self.format_var, state="readonly", width=25)
        self.format_combo['values'] = ("MP4 (Video + Audio)", "MP3 (Audio Only)", "Video Only (No Audio)", "Thumbnail Only")
        self.format_combo.pack(side="left", padx=(0, 20))
        self.format_combo.bind("<<ComboboxSelected>>", self.toggle_quality_options)

        tk.Label(row1, text="Quality:").pack(side="left", padx=5)
        self.quality_var = tk.StringVar(value="Best Available")
        self.quality_combo = ttk.Combobox(row1, textvariable=self.quality_var, state="readonly", width=15)
        self.quality_combo['values'] = ("Best Available", "1080p", "720p", "480p", "360p")
        self.quality_combo.pack(side="left", padx=5)

        # 3. Clipping Section
        self.clip_frame = tk.LabelFrame(root, text=" Clipper ")
        self.clip_frame.pack(fill="x", padx=10, pady=5)

        self.clip_enabled = tk.BooleanVar(value=False)
        self.clip_check = tk.Checkbutton(self.clip_frame, text="Enable Time Range", variable=self.clip_enabled, command=self.toggle_clip_inputs)
        self.clip_check.pack(anchor="w", pady=(0, 5), padx=5)

        time_frame = tk.Frame(self.clip_frame)
        time_frame.pack(fill="x", padx=5)
        
        tk.Label(time_frame, text="Start:").pack(side="left")
        self.start_time = tk.Entry(time_frame, width=10, state="disabled")
        self.start_time.pack(side="left", padx=(5, 15))
        
        tk.Label(time_frame, text="End:").pack(side="left")
        self.end_time = tk.Entry(time_frame, width=10, state="disabled")
        self.end_time.pack(side="left", padx=5)

        # 4. Progress Section
        self.prog_frame = tk.LabelFrame(root, text=" Progress ")
        self.prog_frame.pack(fill="x", padx=10, pady=5)
        
        self.progress_bar = ttk.Progressbar(self.prog_frame, orient="horizontal", length=100, mode="determinate")
        self.progress_bar.pack(fill="x", padx=10, pady=(5, 0))
        
        self.stats_label = tk.Label(self.prog_frame, text="Ready to download", font=("Consolas", 10))
        self.stats_label.pack(anchor="e", padx=10, pady=5)

        # 5. Buttons
        self.btn_frame = tk.Frame(root)
        self.btn_frame.pack(fill="x", padx=10, pady=10)
        
        self.update_btn = tk.Button(self.btn_frame, text="UPDATE CORE", command=self.on_update_click)
        self.update_btn.pack(side="left")
        
        self.download_btn = tk.Button(self.btn_frame, text="START DOWNLOAD", command=self.start_download_thread, font=("Arial", 10, "bold"))
        self.download_btn.pack(side="right", ipadx=20)

        # 6. Log
        self.log_text = tk.Text(root, height=6, state="disabled", font=("Consolas", 8))
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.apply_theme("Matrix")

    # --- THEME ENGINE ---
    def apply_theme(self, theme_name):
        c = self.themes[theme_name]
        self.root.config(bg=c["bg"])
        
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Horizontal.TProgressbar", troughcolor=c["bar_bg"], background=c["bar_fg"], bordercolor=c["bg"], lightcolor=c["bar_fg"], darkcolor=c["bar_fg"])
        style.configure("TCombobox", fieldbackground=c["field_bg"], background=c["bg"], foreground=c["fg"], arrowcolor=c["fg"])
        
        def style_w(w, t):
            try:
                if t=="lbl": w.config(bg=c["bg"], fg=c["fg"])
                elif t=="ent": w.config(bg=c["field_bg"], fg=c["field_fg"], insertbackground=c["fg"])
                elif t=="btn": w.config(bg=c["bg"], fg=c["fg"], activebackground=c["fg"], activeforeground=c["bg"])
                elif t=="chk": w.config(bg=c["bg"], fg=c["fg"], selectcolor=c["bg"], activebackground=c["bg"])
                elif t=="txt": w.config(bg=c["field_bg"], fg=c["field_fg"])
                elif t=="lfr": w.config(bg=c["bg"], fg=c["fg"])
                elif t=="frm": w.config(bg=c["bg"])
            except: pass

        for widget in self.root.winfo_children():
            if isinstance(widget, tk.LabelFrame):
                style_w(widget, "lfr")
                for child in widget.winfo_children():
                    if isinstance(child, tk.Label): style_w(child, "lbl")
                    if isinstance(child, tk.Entry): style_w(child, "ent")
                    if isinstance(child, tk.Checkbutton): style_w(child, "chk")
                    if isinstance(child, tk.Frame):
                        style_w(child, "frm")
                        for gchild in child.winfo_children():
                             if isinstance(gchild, tk.Label): style_w(gchild, "lbl")
                             if isinstance(gchild, tk.Entry): style_w(gchild, "ent")
                             if isinstance(gchild, tk.Checkbutton): style_w(gchild, "chk")
                    if isinstance(child, ttk.Progressbar): pass 
            elif isinstance(widget, tk.Frame):
                style_w(widget, "frm")
                for child in widget.winfo_children():
                    if isinstance(child, tk.Button): style_w(child, "btn")
            elif isinstance(widget, tk.Text): style_w(widget, "txt")
        
        style_w(self.stats_label, "lbl")

    # --- LOGIC ---
    def toggle_clip_inputs(self):
        s = "normal" if self.clip_enabled.get() else "disabled"
        self.start_time.config(state=s)
        self.end_time.config(state=s)

    def toggle_quality_options(self, event=None):
        fmt = self.format_var.get()
        if "Audio Only" in fmt or "Thumbnail" in fmt:
            self.quality_combo.config(state="disabled")
        else:
            self.quality_combo.config(state="readonly")

    def log(self, msg):
        self.root.after(0, lambda: self._log_impl(msg))
    
    def _log_impl(self, msg):
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"> {msg}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def update_progress_ui(self, percent, speed, eta):
        self.progress_bar['value'] = percent
        self.stats_label.config(text=f"{percent:.1f}% | {speed} | ETA: {eta}")

    def on_update_click(self):
        def task():
            self.log("Updating yt-dlp...")
            subprocess.call([sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp"])
            self.log("Update complete.")
        threading.Thread(target=task, daemon=True).start()

    def start_download_thread(self):
        url = self.url_entry.get()
        if not url: return
        self.download_btn.config(state="disabled", text="RUNNING...")
        self.progress_bar['value'] = 0
        self.stats_label.config(text="Initializing...")
        threading.Thread(target=self.run_download, args=(url,), daemon=True).start()

    def run_download(self, url):
        try:
            safe_folder = os.path.join(os.path.expanduser("~"), "Downloads")
            
            opts = {
                'outtmpl': os.path.join(safe_folder, '%(title)s.%(ext)s'),
                'noplaylist': not self.playlist_var.get(),
                'progress_hooks': [self.progress_hook],
                'quiet': True, 'no_warnings': True,
                'overwrites': True,
            }

            fmt = self.format_var.get()
            if "Audio Only" in fmt:
                opts['format'] = 'bestaudio/best'
                opts['postprocessors'] = [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3'}]
            elif "Thumbnail" in fmt:
                opts['writethumbnail'] = True
                opts['skip_download'] = True
            elif "Video Only" in fmt:
                opts['format'] = 'bestvideo'
            else:
                opts['format'] = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best'

            if self.clip_enabled.get():
                s, e = time_to_seconds(self.start_time.get()), time_to_seconds(self.end_time.get())
                if s and e: opts['download_ranges'] = yt_dlp.utils.download_range_func(None, [(s, e)])

            self.log(f"Starting: {url}")
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            
            self.log(f"Done! Check folder: {safe_folder}")
            self.root.after(0, lambda: self.stats_label.config(text="Download Complete!"))
            self.root.after(0, lambda: self.progress_bar.configure(value=100))

        except Exception as e:
            self.log(f"Error: {e}")
        finally:
            self.root.after(0, lambda: self.download_btn.config(state="normal", text="START DOWNLOAD"))

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            try:
                if d.get('total_bytes'):
                    p = d['downloaded_bytes'] / d['total_bytes'] * 100
                elif d.get('total_bytes_estimate'):
                    p = d['downloaded_bytes'] / d['total_bytes_estimate'] * 100
                else: p = 0
                
                speed = d.get('_speed_str', 'N/A')
                eta = d.get('_eta_str', 'N/A')
                self.root.after(0, lambda: self.update_progress_ui(p, speed, eta))
            except: pass
        elif d['status'] == 'finished':
            self.root.after(0, lambda: self.stats_label.config(text="Processing/Converting..."))

if __name__ == "__main__":
    root = tk.Tk()
    app = YoutubeDownloaderUI(root)
    root.mainloop()
