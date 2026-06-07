from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.progressbar import ProgressBar
from kivy.clock import Clock
from kivy.uix.popup import Popup
import threading
import yt_dlp
import os
import re


class DownloaderLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation='vertical', padding=10, spacing=8, **kwargs)

        self.url_in = TextInput(hint_text='Nhập link YouTube', size_hint_y=None, height=40)
        self.add_widget(self.url_in)

        btn_row = BoxLayout(size_hint_y=None, height=40, spacing=8)
        self.paste_btn = Button(text='Paste', size_hint_x=None, width=80, on_release=self.paste_clip)
        self.clear_btn = Button(text='Clear', size_hint_x=None, width=80, on_release=self.clear_url)
        btn_row.add_widget(self.paste_btn)
        btn_row.add_widget(self.clear_btn)
        self.add_widget(btn_row)

        self.title_lbl = Label(text='', color=(0, 0.6, 0, 1), size_hint_y=None, height=30)
        self.add_widget(self.title_lbl)

        opts_row = BoxLayout(size_hint_y=None, height=40, spacing=8)
        self.format_spinner = Spinner(text='MP4', values=['MP4', 'MP3'], size_hint_x=None, width=120)
        self.quality_spinner = Spinner(text='1080p', values=['Best', '1080p', '720p', '480p', '360p'], size_hint_x=None, width=140)
        opts_row.add_widget(Label(text='Định dạng:', size_hint_x=None, width=90))
        opts_row.add_widget(self.format_spinner)
        opts_row.add_widget(Label(text='Chất lượng:', size_hint_x=None, width=90))
        opts_row.add_widget(self.quality_spinner)
        self.add_widget(opts_row)

        self.size_lbl = Label(text='Dung lượng dự kiến: -- MB', size_hint_y=None, height=30)
        self.add_widget(self.size_lbl)

        action_row = BoxLayout(size_hint_y=None, height=48, spacing=8)
        self.download_btn = Button(text='Tải Xuống', background_color=(1,0,0,1), on_release=self.start_download)
        self.open_btn = Button(text='Mở Thư Mục', background_color=(0,0.6,0,1), on_release=self.open_folder, disabled=True)
        action_row.add_widget(self.download_btn)
        action_row.add_widget(self.open_btn)
        self.add_widget(action_row)

        self.status_lbl = Label(text='Trạng thái: Đang chờ...', size_hint_y=None, height=30)
        self.add_widget(self.status_lbl)

        self.progress = ProgressBar(max=100, value=0, size_hint_y=None, height=20)
        self.add_widget(self.progress)

        self.file_path = ''

        # Bind events
        self.url_in.bind(text=self.on_url_change)
        self.format_spinner.bind(text=self.on_options_changed)
        self.quality_spinner.bind(text=self.on_options_changed)

        self.req_id = 0

    def paste_clip(self, *a):
        try:
            from kivy.core.clipboard import Clipboard
            self.url_in.text = Clipboard.paste().strip()
        except Exception:
            pass

    def clear_url(self, *a):
        self.url_in.text = ''

    def on_url_change(self, instance, value):
        url = value.strip()
        self.req_id += 1
        current = self.req_id
        if url.startswith('http'):
            self.title_lbl.text = 'Đang lấy thông tin video...'
            self.size_lbl.text = 'Dung lượng dự kiến: Đang tính toán...'
            threading.Thread(target=self.fetch_info_and_size, args=(url, self.format_spinner.text, self.quality_spinner.text, current), daemon=True).start()
        else:
            self.title_lbl.text = ''
            self.size_lbl.text = 'Dung lượng dự kiến: -- MB'

    def on_options_changed(self, *a):
        url = self.url_in.text.strip()
        if url.startswith('http'):
            self.req_id += 1
            current = self.req_id
            self.size_lbl.text = 'Dung lượng dự kiến: Đang tính toán...'
            threading.Thread(target=self.fetch_info_and_size, args=(url, self.format_spinner.text, self.quality_spinner.text, current), daemon=True).start()

    def fetch_info_and_size(self, url, fmt, quality, req_id):
        ydl_opts = {'quiet': True, 'noplaylist': True}
        if fmt == 'MP3':
            ydl_opts['format'] = 'bestaudio/best'
        else:
            qmap = {
                'Best': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '1080p': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '720p': 'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '480p': 'bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '360p': 'bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            }
            ydl_opts['format'] = qmap.get(quality, qmap['Best'])

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                if self.req_id != req_id:
                    return
                title = info.get('title', 'Không thể lấy tiêu đề') if info else 'Không thể lấy tiêu đề'
                Clock.schedule_once(lambda dt: setattr(self.title_lbl, 'text', title))
                if info:
                    size = 0
                    if 'requested_formats' in info:
                        for f in info['requested_formats']:
                            size += f.get('filesize', 0) or f.get('filesize_approx', 0)
                    else:
                        size = info.get('filesize', 0) or info.get('filesize_approx', 0)
                    if size > 0:
                        size_mb = size / (1024*1024)
                        Clock.schedule_once(lambda dt: setattr(self.size_lbl, 'text', f'Dung lượng dự kiến: ~{size_mb:.2f} MB'))
                    else:
                        Clock.schedule_once(lambda dt: setattr(self.size_lbl, 'text', 'Dung lượng dự kiến: Không xác định'))
                else:
                    Clock.schedule_once(lambda dt: setattr(self.size_lbl, 'text', 'Dung lượng dự kiến: Không xác định'))
        except Exception:
            if self.req_id == req_id:
                Clock.schedule_once(lambda dt: setattr(self.title_lbl, 'text', 'Link không hợp lệ hoặc lỗi mạng'))
                Clock.schedule_once(lambda dt: setattr(self.size_lbl, 'text', 'Dung lượng dự kiến: Lỗi khi lấy thông tin'))

    def start_download(self, *a):
        url = self.url_in.text.strip()
        if not url:
            self.show_popup('Cảnh báo', 'Vui lòng nhập đường link YouTube!')
            return
        self.download_btn.disabled = True
        self.open_btn.disabled = True
        self.status_lbl.text = 'Trạng thái: Đang chuẩn bị...'
        self.progress.value = 0
        fmt = self.format_spinner.text
        quality = self.quality_spinner.text
        threading.Thread(target=self.download_thread, args=(url, fmt, quality), daemon=True).start()

    def show_popup(self, title, message):
        p = Popup(title=title, content=Label(text=message), size_hint=(0.8, 0.4))
        p.open()

    def open_folder(self, *a):
        if self.file_path and os.path.exists(self.file_path):
            try:
                if os.name == 'nt':
                    os.startfile(os.path.dirname(self.file_path))
                else:
                    # On Android this will typically not work; user can browse files
                    os.system(f'xdg-open "{os.path.dirname(self.file_path)}"')
            except Exception:
                pass

    def download_thread(self, url, format_type, quality):
        def progress_hook(d):
            if d.get('status') == 'downloading':
                p_str = d.get('_percent_str', '0.0%')
                p_str = re.sub(r'\x1b\[[0-9;]*m', '', p_str).replace('%', '').strip()
                try:
                    percent = float(p_str)
                    Clock.schedule_once(lambda dt, p=percent: setattr(self.progress, 'value', p))
                    Clock.schedule_once(lambda dt, p=percent, s=d.get('_speed_str','---'), e=d.get('_eta_str','---'): setattr(self.status_lbl, 'text', f"Đang tải... {p:.1f}% | Tốc độ: {s} | Còn lại: {e}"))
                except Exception:
                    pass
            elif d.get('status') == 'finished':
                Clock.schedule_once(lambda dt: setattr(self.progress, 'value', 100))
                Clock.schedule_once(lambda dt: setattr(self.status_lbl, 'text', 'Trạng thái: Đang hoàn thiện/ghép file...'))

        ydl_opts = {'concurrent_fragment_downloads': 4, 'noplaylist': True, 'progress_hooks': [progress_hook]}

        if format_type == 'MP3':
            ydl_opts['outtmpl'] = '%(title)s.%(ext)s'
            ydl_opts['format'] = 'bestaudio/best'
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'
            }]
        else:
            ydl_opts['outtmpl'] = '%(title)s_%(ext)s'
            qmap = {
                'Best': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '1080p': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '720p': 'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '480p': 'bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                '360p': 'bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            }
            ydl_opts['format'] = qmap.get(quality, qmap['Best'])

        try:
            Clock.schedule_once(lambda dt: setattr(self.status_lbl, 'text', 'Trạng thái: Đang kiểm tra thông tin...'))
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                downloaded_file = ydl.prepare_filename(info)
                if format_type == 'MP3':
                    downloaded_file = os.path.splitext(downloaded_file)[0] + '.mp3'
                abs_path = os.path.abspath(downloaded_file)

            should_download = True
            if os.path.exists(abs_path):
                # ask user
                def ask(dt=None):
                    self.show_popup('File đã tồn tại', f"File '{os.path.basename(abs_path)}' đã tồn tại. Bỏ qua tải?")
                Clock.schedule_once(ask)
                should_download = False

            if should_download:
                Clock.schedule_once(lambda dt: setattr(self.status_lbl, 'text', 'Trạng thái: Bắt đầu tải...'))
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.extract_info(url, download=True)
                Clock.schedule_once(lambda dt: setattr(self.status_lbl, 'text', 'Trạng thái: Hoàn thành! Đã tải xong file.'))
                self.file_path = abs_path
                Clock.schedule_once(lambda dt: setattr(self.open_btn, 'disabled', False))
            else:
                Clock.schedule_once(lambda dt: setattr(self.status_lbl, 'text', 'Trạng thái: Đã bỏ qua (File đã tồn tại).'))
        except Exception as e:
            msg = str(e)
            Clock.schedule_once(lambda dt: setattr(self.status_lbl, 'text', 'Trạng thái: Lỗi!'))
            Clock.schedule_once(lambda dt: self.show_popup('Lỗi tải xuống', msg))
        finally:
            Clock.schedule_once(lambda dt: setattr(self.download_btn, 'disabled', False))


class YoutubeDownloaderApp(App):
    def build(self):
        return DownloaderLayout()


if __name__ == '__main__':
    YoutubeDownloaderApp().run()
