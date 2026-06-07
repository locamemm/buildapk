[app]
title = YouTube Fast Downloader
package.name = youtube_downloader
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv
version = 0.1
requirements = python3,kivy,yt_dlp
orientation = portrait
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
# (Optional) include ffmpeg recipe if you need MP3 postprocessing
# requirements = python3,kivy,yt_dlp,ffmpeg

[buildozer]
log_level = 2
warn_on_root = 1
