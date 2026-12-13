import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import requests
from PySide6.QtCore import QThreadPool
from PySide6.QtWidgets import QApplication

import youtube
from file import open_output_folder
from pages import Window
from thread_async import Worker

ID = "a_B-1234567"
LINK = "https://youtu.be/" + ID
AUDIO = dict(vcodec="none", acodec="aac", ext="m4a")
VIDEO = dict(vcodec="avc", acodec="none", height=720, width=1280, ext="mp4", format_id="22-dash")
MUXED = dict(VIDEO, acodec="aac", format_id="18")
OPTIONS = youtube.choices([AUDIO, VIDEO])


class Backend(unittest.TestCase):
    def test_supported_links(self):
        for prefix in ("https://youtu.be/", "youtube.com/watch?v=", "https://m.youtube.com/shorts/",
                       "https://www.youtube.com/embed/", "https://youtube.com/live/"):
            with self.subTest(prefix=prefix):
                self.assertEqual(youtube.video_id(" " + prefix + ID + " "), ID)

    def test_malformed_links(self):
        for text in ("", "youtube.com/watch", "youtu.be/abc", "ftp://youtu.be/" + ID,
                     "youtube.com.evil/watch?v=" + ID, LINK + "/more", "youtube.com/playlist?list=" + ID):
            with self.subTest(text=text), self.assertRaises(ValueError):
                youtube.video_id(text)

    def test_playlist_context_removed(self):
        self.assertEqual(youtube.video_id(LINK + "?list=abc&t=30"), ID)

    def test_preferred_duplicate_and_audio(self):
        choices = youtube.choices([MUXED, AUDIO, VIDEO])
        self.assertEqual(len(choices), 2)
        self.assertTrue(choices[0].selector.startswith("22-dash+bestaudio"))
        self.assertTrue(choices[1].audio_only)

    def test_muxed_does_not_add_audio(self):
        self.assertEqual(youtube.choices([MUXED])[0].selector, "18")

    def test_audio_only(self):
        self.assertEqual(youtube.choices([AUDIO]), OPTIONS[-1:])

    def test_no_silent_or_empty_options(self):
        for streams in ([], [{}], [VIDEO]):
            with self.assertRaises(ValueError):
                youtube.choices(streams)

    def test_quality_order(self):
        self.assertIn("1080", youtube.choices([MUXED, dict(MUXED, height=1080)])[0].label)

    @patch("youtube.requests.get", side_effect=requests.Timeout)
    @patch("youtube.yt_dlp.YoutubeDL")
    def test_thumbnail_timeout(self, client, get):
        client.return_value.__enter__.return_value.extract_info.return_value = dict(
            formats=[AUDIO, VIDEO], id=ID, title="Test")
        self.assertEqual(youtube.lookup(LINK), ("Test", b"", OPTIONS))

    @patch("youtube.yt_dlp.YoutubeDL")
    @patch("youtube.shutil.which", return_value="/tools with spaces/ffmpeg")
    def test_client_failure(self, which, client):
        client.return_value.__enter__.return_value.download.return_value = 1
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(RuntimeError):
            youtube.download(LINK, OPTIONS[-1], Path(tmp), print)
        opts = client.call_args.args[0]
        self.assertEqual(opts["ffmpeg_location"], str(Path(which.return_value).absolute()))
        self.assertFalse(opts["overwrites"])
        self.assertEqual(opts["postprocessors"][0]["preferredcodec"], "mp3")

    @patch("file.QDesktopServices.openUrl", return_value=False)
    def test_folder_creation_and_open_failure(self, opener):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "new"
            with self.assertRaises(OSError):
                open_output_folder(folder)
            self.assertTrue(folder.is_dir())

    def test_progress(self):
        worker = Worker(LINK)
        events = []
        worker.signals.progress.connect(lambda value, text: events.append(value))
        for size in (0, 20, 20, 110):
            worker.hook(dict(status="downloading", downloaded_bytes=size, total_bytes=100))
        worker.hook(dict(status="finished"))
        worker.hook(dict(status="downloading", info_dict=AUDIO))
        self.assertEqual(events, [0, 20, 99, -1, -1])


class Interface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = Window()
        self.window.show()
        self.window.url.setText(LINK)
        self.addCleanup(self.window.close)

    def drain(self):
        self.assertTrue(QThreadPool.globalInstance().waitForDone(3000))
        self.app.processEvents()
        self.assertIsNone(self.window.worker)

    def test_invalid_input(self):
        self.window.url.setText("oops")
        self.window.action.click()
        self.assertEqual(self.window.status.objectName(), "error")
        self.assertTrue(self.window.action.isEnabled())

    def test_edit_invalidates_choices(self):
        self.window.complete(("<b>Plain title</b>", b"bad", OPTIONS))
        self.assertTrue(self.window.image.isHidden())
        self.window.url.clear()
        self.assertEqual(self.window.formats.count(), 0)
        self.assertTrue(self.window.preview.isHidden())

    @patch("thread_async.lookup", side_effect=ValueError("Unavailable"))
    def test_lookup_failure_unlocks_controls(self, lookup):
        with self.assertLogs(level="ERROR"):
            self.window.submit()
            self.drain()
        self.assertEqual(self.window.status.text(), "Unavailable")
        self.assertTrue(self.window.url.isEnabled())

    @patch("thread_async.ensure_ffmpeg")
    @patch("thread_async.download", return_value=None)
    @patch("thread_async.lookup", return_value=("Test", b"", OPTIONS))
    def test_full_flow(self, lookup, download, ffmpeg):
        w = self.window
        w.action.click()
        self.assertFalse(w.close())
        self.drain()
        self.assertEqual(w.formats.count(), 2)
        w.formats.setCurrentIndex(1)
        w.action.click()
        w.submit()
        self.drain()
        download.assert_called_once()
        self.assertEqual(download.call_args.args[1], OPTIONS[1])
        self.assertEqual(w.progress.value(), 100)
        self.assertEqual(w.status.objectName(), "success")

    @patch("thread_async.ensure_ffmpeg", side_effect=OSError("Missing FFmpeg"))
    def test_download_failure_is_retryable(self, ensure):
        self.window.complete(("Test", b"", OPTIONS))
        with self.assertLogs(level="ERROR"):
            self.window.submit()
            self.drain()
        self.assertEqual(self.window.action.text(), "Download")
        self.assertTrue(self.window.action.isEnabled())
        self.assertEqual(self.window.status.text(), "Missing FFmpeg")
