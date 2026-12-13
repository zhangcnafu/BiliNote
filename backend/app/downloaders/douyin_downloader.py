"""Download the public video seen by an isolated Chromium session."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.parse import urljoin, urlsplit

import requests

from app.downloaders.base import Downloader
from app.enmus.note_enums import DownloadQuality
from app.models.audio_model import AudioDownloadResult
from app.utils.path_helper import get_data_dir
from app.utils.url_parser import extract_video_id, normalize_douyin_url

HOME = "https://www.douyin.com/"


def resolve_id(text: str) -> str:
    url = normalize_douyin_url(text)
    if urlsplit(url).hostname == "v.douyin.com":
        # Only read the redirect. Never browse an arbitrary redirect target.
        try:
            with requests.get(url, allow_redirects=False, stream=True, timeout=10) as r:
                if not r.is_redirect:
                    raise ValueError(f"抖音短链接未跳转（HTTP {r.status_code}），请粘贴视频长链接。")
                url = urljoin(url, r.headers["Location"])
        except requests.RequestException:
            raise ValueError("抖音短链接访问失败，请检查网络或改用视频长链接。") from None
    video_id = extract_video_id(url, "douyin")
    if not video_id:
        raise ValueError("无法识别抖音视频编号，请复制公开作品的分享链接。")
    return video_id


def read_detail(page, video_id: str) -> dict:
    from playwright.sync_api import Error

    responses = []

    def collect(response):
        url = urlsplit(response.url)
        if (url.hostname == "www.douyin.com"
                and url.path.rstrip("/") == "/aweme/v1/web/aweme/detail"
                and response.status == 200):
            responses.append(response)

    # The page can request neighbouring videos, or return HTML/empty responses.
    page.on("response", collect)
    page.goto(f"{HOME}video/{video_id}", wait_until="domcontentloaded", timeout=25000)
    deadline = monotonic() + 20
    while monotonic() < deadline:
        while responses:
            response = responses.pop(0)
            try:
                data = response.json()
            except (Error, ValueError):
                continue
            item = data.get("aweme_detail") if isinstance(data, dict) else None
            if isinstance(item, dict) and str(item.get("aweme_id")) == video_id:
                return item
        page.wait_for_timeout(200)
    raise ValueError("抖音未返回该作品信息，请确认链接可在未登录的浏览器中播放，或稍后重试。")


def public_detail(video_id: str) -> dict:
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        raise ValueError("抖音解析需要 Playwright，请安装后端依赖。") from None

    with sync_playwright() as pw:
        for channel in ("chrome", "msedge", None):
            try:
                browser = pw.chromium.launch(channel=channel, chromium_sandbox=True)
                break
            except Error:
                continue
        else:
            raise ValueError("无法启动浏览器，请安装 Chrome、Edge 或运行 playwright install chromium。")
        try:
            return read_detail(browser.new_page(), video_id)
        except Error:
            raise ValueError("抖音网页加载失败，请检查网络后重试。") from None
        finally:
            browser.close()


def media_urls(video: dict):
    seen = set()
    for key in ("play_addr", "play_addr_h264", "download_addr"):
        for link in (video.get(key) or {}).get("url_list") or []:
            if not isinstance(link, str) or link in seen:
                continue
            url = urlsplit(link)
            if (url.scheme == "https" and not url.username and
                    (url.hostname or "").endswith((".douyinvod.com", ".douyin.com", ".bytecdn.cn"))):
                seen.add(link)
                yield link


def download_media(video: dict, path: Path):
    # Always use the video's own audio stream. music.play_url may only be the BGM.
    for link in media_urls(video):
        try:
            with requests.get(link, headers={"Referer": HOME}, timeout=(8, 30),
                              allow_redirects=False, stream=True) as response:
                if response.status_code != 200:
                    continue
                if not response.headers.get("Content-Type", "").startswith(("video/", "application/octet-stream")):
                    continue
                with path.open("wb") as output:
                    for chunk in response.iter_content(256 * 1024):
                        output.write(chunk)
            with path.open("rb") as f:
                if f.read(12)[4:8] == b"ftyp":
                    return
        except requests.RequestException:
            continue
    raise ValueError("抖音没有返回可下载的视频，请检查作品是否公开、是否为图文或链接已失效。")


class DouyinDownloader(Downloader):
    def download(self, video_url: str, output_dir: str = None,
                 quality: DownloadQuality = "fast", need_video: bool = False,
                 skip_download: bool = False) -> AudioDownloadResult:
        video_id = resolve_id(video_url)
        item = public_detail(video_id)
        video = item.get("video") or {}
        cover = (video.get("cover") or {}).get("url_list") or []
        title = item.get("item_title") or item.get("desc") or f"抖音视频 {video_id}"
        result = AudioDownloadResult(
            file_path="", title=title, platform="douyin", video_id=video_id,
            duration=(video.get("duration") or item.get("duration") or 0) / 1000,
            cover_url=cover[0] if cover else None,
            raw_info={"tags": item.get("desc") or "", "webpage_url": f"{HOME}video/{video_id}"},
        )
        if skip_download:
            return result

        dest = Path(output_dir or get_data_dir())
        dest.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=dest) as tmp:
            src = Path(tmp) / "video.mp4"
            audio = Path(tmp) / "audio.mp3"
            download_media(video, src)
            try:
                subprocess.run(
                    ["ffmpeg", "-nostdin", "-v", "error", "-i", str(src), "-map", "0:a:0",
                     "-vn", "-ac", "1", "-ar", "16000", "-b:a", "64k", str(audio)],
                    check=True, capture_output=True, timeout=600,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            except FileNotFoundError:
                raise ValueError("找不到 FFmpeg，请检查安装和 PATH。") from None
            except subprocess.SubprocessError:
                raise ValueError("抖音视频音轨提取失败，请确认视频包含声音并检查 FFmpeg。") from None
            result.file_path = str(audio.replace(dest / f"{video_id}.mp3"))
            if need_video:
                video_dir = Path(output_dir or get_data_dir("videos"))
                result.video_path = str(src.replace(video_dir / f"{video_id}.mp4"))
        return result

    def download_video(self, video_url: str, output_dir: str = None) -> str:
        return self.download(video_url, output_dir, need_video=True).video_path
