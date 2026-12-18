# YouTube Ripper

[![Tests](https://github.com/liam-newberry/YouTube-File-Converter/actions/workflows/tests.yml/badge.svg)](https://github.com/liam-newberry/YouTube-File-Converter/actions/workflows/tests.yml) ![Status: Beta](https://img.shields.io/badge/status-beta-orange)

> **Beta.** It works when run from source and has automated tests, but it has only been tried on macOS, there is no packaged app or installer yet, and it can break when YouTube changes.

A Python desktop app for saving one recorded YouTube video at a time as an MP4 with audio or a 192 kbps MP3. This independent project is not affiliated with YouTube or Google.

[Download the source ZIP](https://github.com/liam-newberry/YouTube-File-Converter/archive/refs/heads/main.zip) · [Releases](https://github.com/liam-newberry/YouTube-File-Converter/releases) · [Report a bug](https://github.com/liam-newberry/YouTube-File-Converter/issues)

This is a **source release**. Extract the ZIP before following the setup steps below. No signed Mac app or Windows installer is included.

Only download material when the service permits it and you have the necessary rights. Review the [YouTube Terms of Service](https://www.youtube.com/static?template=terms) before use.

## Run from source

Install [Python 3.13](https://www.python.org/downloads/) and a current [Deno](https://deno.com/) or [Node.js](https://nodejs.org/) runtime. Make sure the runtime is on your PATH so yt-dlp can resolve YouTube formats. Open a terminal in the project directory.

**macOS or Linux**

```sh
bash do_venv.sh
.venv/bin/python main.py
```

**Windows PowerShell**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

PySide6 provides the interface. yt-dlp retrieves video information and media. If FFmpeg and ffprobe aren't on your PATH, static-ffmpeg fetches them on the first download. Allow extra time for this step.

## Save a file

1. Copy a YouTube link and click **Paste**, or type it into the field and press Enter. Watch, Shorts, embed and youtu.be links are supported. Playlist parameters are ignored.
2. Check the video title and choose an MP4 resolution or MP3 from the menu. Available formats vary by video.
3. Optionally select **Change folder**. Source runs default to `Outputs` beside the code. Packaged builds default to `Downloads/YouTube Ripper` in your home directory. The selection lasts for the session.
4. Click **Download**. Video and audio streams may download separately, each with its own percentage. Click **Cancel** at any time to stop; closing the window also cancels. While a file is downloading or being merged it lives in a temporary folder, so only the finished file appears in your save folder, and nothing is left behind if you cancel.
5. Click **Open folder** to find the result. File names include the video ID and height or an audio suffix. Existing files are protected from overwriting.

## Troubleshooting

- **Missing formats or unavailable video** — Check that the video plays without signing in, that it isn't live, and that `deno --version` or `node --version` works in the same terminal. Some videos require account access.
- **Processing failed** — Check available disk space and folder permissions. If the automatic FFmpeg setup fails, install [FFmpeg](https://ffmpeg.org/download.html) with ffprobe and restart the app.
- **Qt platform plugin missing on macOS** — Hidden plugin files can prevent Qt from starting. From the project directory, run `bash redo_venv.sh` to move the old environment into a local backup directory and install a fresh one.

## Development

From the repository root, activate the environment with `source .venv/bin/activate` on macOS or Linux, or `.\.venv\Scripts\Activate.ps1` in PowerShell. Then run the offline tests.

```sh
python -m unittest discover -s tests -v
python -m pip check
```

The tests use Qt's offscreen platform and mock network and conversion calls. To check a release manually, download a permitted short clip in both formats and verify that the MP4 has sound, the MP3 plays, and editing the link clears the previous format list.

## License

[MIT](LICENSE) · Liam Newberry
