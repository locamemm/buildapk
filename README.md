# YouTube Fast Downloader (Kivy)

This project is a Kivy rework of `download.py` intended for packaging into an Android APK with Buildozer.

Notes and steps:

- The UI is implemented in `main.py` using Kivy. See [main.py](main.py) for code.
- `yt_dlp` is used for downloading. MP3 post-processing requires `ffmpeg` to be available on the device/build; include the `ffmpeg` recipe or build with ffmpeg if you need MP3 conversion.
- `buildozer.spec` is included as a starting template. See [buildozer.spec](buildozer.spec).

Quick build instructions (Linux/WSL recommended):

1. Install Buildozer and dependencies:

```bash
python3 -m pip install --user buildozer
sudo apt update
sudo apt install -y build-essential git python3-pip python3-setuptools python3-wheel
```

2. Initialize / review `buildozer.spec` (already included). Edit `requirements` if you add `ffmpeg`.

3. Build APK (run in project folder):

```bash
buildozer android debug
```

This requires Android SDK/NDK and other toolchains; Buildozer will attempt to install them. Building on Windows directly is not supported — use WSL, a Linux VM, or a cloud CI builder.

Limitations & recommendations:
- On-device MP3 conversion needs `ffmpeg`; include `ffmpeg` recipe or convert on another machine.
- External downloaders like `aria2c` are not used because they are not generally available on Android.
- Test on a real device and inspect logs with `adb logcat` if build fails.
