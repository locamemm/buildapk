import yt_dlp
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import re
import os
import subprocess

def download_thread(url, format_type, quality, status_var, progress_var, root, download_btn, open_folder_btn=None, file_path_var=None, force_reset=False):
    """Hàm chạy ngầm (thread) để xử lý việc tải video, tránh làm đơ giao diện"""
    
    def progress_hook(d):
        if d['status'] == 'downloading':
            p_str = d.get('_percent_str', '0.0%')
            speed_str = d.get('_speed_str', '---')
            eta_str = d.get('_eta_str', '---')
            
            # Loại bỏ các ký tự màu sắc (ANSI escape codes)
            p_str = re.sub(r'\x1b\[[0-9;]*m', '', p_str).replace('%', '').strip()
            speed_str = re.sub(r'\x1b\[[0-9;]*m', '', speed_str).strip()
            eta_str = re.sub(r'\x1b\[[0-9;]*m', '', eta_str).strip()
            
            try:
                percent = float(p_str)
                root.after(0, lambda p=percent: progress_var.set(p))
                root.after(0, lambda p=percent, s=speed_str, e=eta_str: status_var.set(f"Đang tải... {p:.1f}% | Tốc độ: {s} | Còn lại: {e}"))
            except ValueError:
                pass
        elif d['status'] == 'finished':
            root.after(0, lambda: progress_var.set(100))
            root.after(0, lambda: status_var.set("Trạng thái: Đang hoàn thiện/ghép file..."))

    ydl_opts = {
        'concurrent_fragment_downloads': 10, 
        'noplaylist': True, 
        'quiet': False, 
        'external_downloader': 'aria2c',
        'external_downloader_args': ['-x', '16', '-k', '1M'],
        'progress_hooks': [progress_hook],
    }

    if force_reset:
        ydl_opts['continuedl'] = False
        ydl_opts['overwrites'] = True

    if format_type == "MP3":
        ydl_opts['outtmpl'] = '%(title)s.%(ext)s'
        ydl_opts['format'] = 'bestaudio/best'
        ydl_opts['postprocessors'] = [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }]
    else: # MP4
        ydl_opts['outtmpl'] = f'%(title)s_{quality}.%(ext)s'
        quality_map = {
            'Best': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            '1080p': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            '720p': 'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            '480p': 'bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            '360p': 'bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        }
        ydl_opts['format'] = quality_map.get(quality, quality_map['Best'])

    try:
        root.after(0, lambda: status_var.set("Trạng thái: Đang kiểm tra thông tin..."))
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            downloaded_file = ydl.prepare_filename(info)
            if format_type == "MP3":
                downloaded_file = os.path.splitext(downloaded_file)[0] + ".mp3"
            abs_path = os.path.abspath(downloaded_file)
        
        should_download = True
        
        if os.path.exists(abs_path) and not force_reset:
            user_response = []
            prompt_event = threading.Event()
            
            def ask_user():
                ans = messagebox.askyesno("File đã tồn tại", 
                                          f"File '{os.path.basename(abs_path)}' đã có sẵn trong thư mục.\nBạn có muốn tải lại (ghi đè) file này không?")
                user_response.append(ans)
                prompt_event.set()
                
            root.after(0, ask_user)
            prompt_event.wait()
            
            if not user_response[0]:
                should_download = False
            else:
                ydl_opts['overwrites'] = True
                
        if should_download:
            root.after(0, lambda: status_var.set("Trạng thái: Bắt đầu tải..."))
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.extract_info(url, download=True)
            
            root.after(0, lambda: status_var.set("Trạng thái: Hoàn thành! Đã tải xong file."))
        else:
            root.after(0, lambda: status_var.set("Trạng thái: Đã hủy (File đã tồn tại)."))
            
        root.after(0, lambda: download_btn.config(state=tk.NORMAL))
        if open_folder_btn:
            root.after(0, lambda: open_folder_btn.config(state=tk.NORMAL))
        if file_path_var:
            root.after(0, lambda: file_path_var.set(abs_path))
    except Exception as e:
        def handle_error(err_msg):
            if not force_reset:
                # Tự động Reset nếu gặp lỗi 416 do file tạm bị hỏng mà không cần hiện hộp thoại hỏi
                if "416" in err_msg or "Requested range not satisfiable" in err_msg:
                    status_var.set("Trạng thái: Lỗi file tạm, tự động tải lại...")
                    progress_var.set(0)
                    t = threading.Thread(target=download_thread, args=(url, format_type, quality, status_var, progress_var, root, download_btn, open_folder_btn, file_path_var, True))
                    t.daemon = True
                    t.start()
                else:
                    status_var.set("Trạng thái: Lỗi!")
                    ans = messagebox.askyesno("Lỗi tải xuống", 
                                              f"Quá trình tải gặp lỗi:\n{err_msg}\n\nBạn có muốn Reset (xóa file lỗi) và tải lại từ đầu không?")
                    if ans:
                        status_var.set("Trạng thái: Đang Reset và tải lại...")
                        progress_var.set(0)
                        t = threading.Thread(target=download_thread, args=(url, format_type, quality, status_var, progress_var, root, download_btn, open_folder_btn, file_path_var, True))
                        t.daemon = True
                        t.start()
                    else:
                        download_btn.config(state=tk.NORMAL)
            else:
                status_var.set("Trạng thái: Lỗi!")
                messagebox.showerror("Lỗi tải xuống", f"Vẫn gặp lỗi sau khi Reset:\n{err_msg}")
                download_btn.config(state=tk.NORMAL)
        root.after(0, lambda: handle_error(str(e)))


class YoutubeDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Fast Downloader")
        self.root.geometry("550x330")
        self.root.resizable(False, False)
        
        self.req_id = 0 # Biến đếm để quản lý các luồng (thread) lấy thông tin

        # Giao diện Nhập Link
        tk.Label(root, text="Nhập link YouTube:", font=("Arial", 10, "bold")).pack(pady=(15, 5))
        self.url_var = tk.StringVar()
        self.url_var.trace_add("write", self.on_url_change)
        
        url_frame = tk.Frame(root)
        url_frame.pack(pady=5)
        self.url_entry = tk.Entry(url_frame, textvariable=self.url_var, width=42, font=("Arial", 10))
        self.url_entry.pack(side=tk.LEFT, padx=(0, 5))
        
        self.paste_btn = tk.Button(url_frame, text="Paste", command=self.paste_from_clipboard, width=5)
        self.paste_btn.pack(side=tk.LEFT, padx=2)
        self.clear_btn = tk.Button(url_frame, text="Clear", command=self.clear_url, width=5)
        self.clear_btn.pack(side=tk.LEFT, padx=2)

        # Nhãn hiển thị Tiêu đề Video
        self.title_var = tk.StringVar(value="")
        tk.Label(root, textvariable=self.title_var, fg="#008000", font=("Arial", 9, "bold"), wraplength=480).pack(pady=(0, 5))

        # Khung chứa các Tùy chọn (Format & Quality)
        frame_options = tk.Frame(root)
        frame_options.pack(pady=10)

        # 1. Chọn Định Dạng
        self.format_var = tk.StringVar(value="MP4")
        tk.Radiobutton(frame_options, text="MP4 (Video)", variable=self.format_var, value="MP4", command=self.toggle_quality).grid(row=0, column=0, padx=20, sticky='w')
        tk.Radiobutton(frame_options, text="MP3 (Âm thanh)", variable=self.format_var, value="MP3", command=self.toggle_quality).grid(row=0, column=1, padx=20, sticky='w')

        # 2. Chọn Chất Lượng Video
        self.quality_label = tk.Label(frame_options, text="Chất lượng Video:")
        self.quality_label.grid(row=1, column=0, pady=10, sticky='e', padx=(0, 5))

        self.quality_var = tk.StringVar(value="1080p")
        self.quality_cb = ttk.Combobox(frame_options, textvariable=self.quality_var, 
                                       values=["Best", "1080p", "720p", "480p", "360p"], 
                                       state="readonly", width=12)
        self.quality_cb.grid(row=1, column=1, pady=10, sticky='w')
        self.quality_cb.bind("<<ComboboxSelected>>", self.on_options_changed)

        # Nhãn hiển thị Dung Lượng
        self.size_var = tk.StringVar(value="Dung lượng dự kiến: -- MB")
        tk.Label(frame_options, textvariable=self.size_var, fg="#d2691e", font=("Arial", 9, "bold")).grid(row=2, column=0, columnspan=2, pady=(5, 0))

        # Cụm Nút Tải Xuống & Mở Thư Mục
        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=10)
        
        self.download_btn = tk.Button(btn_frame, text="Tải Xuống", command=self.start_download, 
                                      bg="#ff0000", fg="white", font=("Arial", 11, "bold"), width=14)
        self.download_btn.pack(side=tk.LEFT, padx=10)
        
        self.open_folder_btn = tk.Button(btn_frame, text="Mở Thư Mục", command=self.open_folder, 
                                         bg="#008000", fg="white", font=("Arial", 11, "bold"), width=14, state=tk.DISABLED)
        self.open_folder_btn.pack(side=tk.LEFT, padx=10)
        
        self.file_path_var = tk.StringVar(value="")

        # Nhãn Trạng Thái
        self.status_var = tk.StringVar(value="Trạng thái: Đang chờ...")
        tk.Label(root, textvariable=self.status_var, fg="#0000ff", font=("Arial", 9)).pack()

        # Thanh Tiến Trình (Progress Bar)
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(root, variable=self.progress_var, maximum=100, length=400)
        self.progress_bar.pack(pady=10)

    def on_url_change(self, *args):
        """Được gọi tự động mỗi khi nội dung ô nhập link thay đổi"""
        url = self.url_var.get().strip()
        self.req_id += 1
        current_id = self.req_id

        if url.startswith("http"):
            self.title_var.set("Đang lấy thông tin video...")
            self.size_var.set("Dung lượng dự kiến: Đang tính toán...")
            
            fmt = self.format_var.get()
            quality = self.quality_var.get()
            
            # Chạy ngầm để không đơ giao diện khi load thông tin
            t = threading.Thread(target=self.fetch_info_and_size, args=(url, fmt, quality, current_id))
            t.daemon = True
            t.start()
        else:
            self.title_var.set("")
            self.size_var.set("Dung lượng dự kiến: -- MB")
            
    def on_options_changed(self, *args):
        """Được gọi khi thay đổi MP3/MP4 hoặc chọn lại chất lượng Video"""
        url = self.url_var.get().strip()
        if url.startswith("http"):
            self.req_id += 1
            current_id = self.req_id
            self.size_var.set("Dung lượng dự kiến: Đang tính toán...")
            fmt = self.format_var.get()
            quality = self.quality_var.get()
            
            t = threading.Thread(target=self.fetch_info_and_size, args=(url, fmt, quality, current_id))
            t.daemon = True
            t.start()

    def fetch_info_and_size(self, url, format_type, quality, req_id):
        ydl_opts = {'quiet': True, 'noplaylist': True}
        
        if format_type == "MP3":
            ydl_opts['format'] = 'bestaudio/best'
        else:
            quality_map = {
                'Best': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '1080p': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '720p': 'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '480p': 'bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '360p': 'bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            }
            ydl_opts['format'] = quality_map.get(quality, quality_map['Best'])

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                if self.req_id != req_id:
                    return # Bỏ qua nếu người dùng đã chuyển sang thao tác khác
                
                title = info.get('title', 'Không thể lấy tiêu đề') if info else 'Không thể lấy tiêu đề'
                self.root.after(0, lambda: self.title_var.set(title))
                
                if info:
                    size = 0
                    if 'requested_formats' in info:
                        for f in info['requested_formats']:
                            size += f.get('filesize', 0) or f.get('filesize_approx', 0)
                    else:
                        size = info.get('filesize', 0) or info.get('filesize_approx', 0)
                    
                    if size > 0:
                        size_mb = size / (1024 * 1024)
                        self.root.after(0, lambda: self.size_var.set(f"Dung lượng dự kiến: ~{size_mb:.2f} MB"))
                    else:
                        self.root.after(0, lambda: self.size_var.set("Dung lượng dự kiến: Không xác định"))
                else:
                    self.root.after(0, lambda: self.size_var.set("Dung lượng dự kiến: Không xác định"))
        except Exception:
            if self.req_id == req_id:
                self.root.after(0, lambda: self.title_var.set("Link không hợp lệ hoặc lỗi mạng"))
                self.root.after(0, lambda: self.size_var.set("Dung lượng dự kiến: Lỗi khi lấy thông tin"))

    def toggle_quality(self):
        """Bật/tắt menu chọn chất lượng tùy thuộc vào định dạng đang được chọn"""
        if self.format_var.get() == "MP3":
            self.quality_cb.config(state=tk.DISABLED)
            self.quality_label.config(fg="gray")
        else:
            self.quality_cb.config(state="readonly")
            self.quality_label.config(fg="black")
        self.on_options_changed()

    def start_download(self):
        """Kiểm tra input và khởi tạo luồng (thread) tải file"""
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập đường link YouTube!")
            return
        
        self.download_btn.config(state=tk.DISABLED)
        self.open_folder_btn.config(state=tk.DISABLED)
        self.status_var.set("Trạng thái: Đang chuẩn bị...")
        self.progress_var.set(0)
        
        fmt = self.format_var.get()
        quality = self.quality_var.get()
        
        # Chạy logic tải xuống trên một luồng phụ để không gây đơ GUI
        t = threading.Thread(target=download_thread, args=(url, fmt, quality, self.status_var, self.progress_var, self.root, self.download_btn, self.open_folder_btn, self.file_path_var))
        t.daemon = True
        t.start()

    def open_folder(self):
        """Mở thư mục và bôi đen file vừa tải"""
        path = self.file_path_var.get()
        if path and os.path.exists(path):
            subprocess.Popen(f'explorer /select,"{path}"')
        else:
            os.startfile(os.getcwd())

    def paste_from_clipboard(self):
        """Dán link từ clipboard vào ô nhập"""
        try:
            text = self.root.clipboard_get()
            self.url_var.set(text.strip())
        except tk.TclError:
            pass # Bỏ qua nếu clipboard trống hoặc chứa dữ liệu không phải văn bản
            
    def clear_url(self):
        """Xóa nội dung ô nhập link"""
        self.url_var.set("")

if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = YoutubeDownloaderApp(root)
        root.mainloop()
    except KeyboardInterrupt:
        print("\nỨng dụng đã được đóng an toàn (Ctrl+C).")
