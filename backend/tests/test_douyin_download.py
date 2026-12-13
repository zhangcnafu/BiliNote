from unittest.mock import MagicMock, Mock

import pytest

from app.downloaders import douyin_downloader as dy
from app.utils.url_parser import normalize_douyin_url

ID = "1234567890123456789"
LONG = f"https://www.douyin.com/video/{ID}"
SHORT = "https://v.douyin.com/abc-12_3/"


@pytest.mark.parametrize("text, expected", [
    ("复制链接 " + SHORT + "?foo=bar 打开抖音", SHORT),
    ("v.douyin.com/abc-12_3", SHORT),
    (LONG + "?source=share", LONG),
    (f"https://www.douyin.com/user/test?modal_id={ID}", LONG),
    (f"https://www.iesdouyin.com/share/video/{ID}/", LONG),
    (f"https://www.douyin.com/?aweme_id={ID}", LONG),
])
def test_share_text(text, expected):
    assert normalize_douyin_url(text) == expected


@pytest.mark.parametrize("text", [
    "https://douyin.com.example.org/video/1234567890",
    "https://example.org/?url=" + SHORT,
    "https://v.douyin.com/not/a/token",
    "https://www.douyin.com/video/1234567oops",
    "https://www.douyin.com/user/1234567",
])
def test_unrelated_url(text):
    with pytest.raises(ValueError):
        normalize_douyin_url(text)


def test_only_follow_known_video_redirect(monkeypatch):
    get = MagicMock()
    response = get.return_value.__enter__.return_value
    response.is_redirect = True
    response.headers = {"Location": f"https://www.iesdouyin.com/share/video/{ID}/"}
    monkeypatch.setattr(dy.requests, "get", get)
    assert dy.resolve_id(SHORT) == ID
    assert not get.call_args.kwargs["allow_redirects"]
    response.headers = {"Location": "https://example.org/video/" + ID}
    with pytest.raises(ValueError):
        dy.resolve_id(SHORT)


def test_ignore_html_and_other_videos():
    page = Mock()
    def emit(*args, **kwargs):
        callback = page.on.call_args.args[1]
        for value in [ValueError(), None, {"aweme_detail": {"aweme_id": "other"}},
                      {"aweme_detail": {"aweme_id": ID}}]:
            response = Mock(status=200, url=dy.HOME + "aweme/v1/web/aweme/detail/")
            response.json.side_effect = [value]
            callback(response)
    page.goto.side_effect = emit
    assert dy.read_detail(page, ID)["aweme_id"] == ID


def test_media_candidates():
    url = "https://v1.douyinvod.com/file"
    video = {"play_addr": {"url_list": ["https://example.org/video", url, url]},
             "download_addr": None}
    assert list(dy.media_urls(video)) == [url]


def test_video_and_audio_share_one_download(monkeypatch, tmp_path):
    video = {"duration": 3100, "cover": None}
    detail = Mock(return_value={"aweme_id": ID, "video": video,
                                "desc": "标题", "music": {"play_url": {"uri": "wrong"}}})
    monkeypatch.setattr(dy, "public_detail", detail)
    download = Mock(side_effect=lambda v, path: path.write_bytes(b"video"))
    monkeypatch.setattr(dy, "download_media", download)

    def extract(args, **kwargs):
        assert "0:a:0" in args
        dy.Path(args[-1]).write_bytes(b"voice")

    monkeypatch.setattr(dy.subprocess, "run", extract)
    downloader = dy.DouyinDownloader()
    assert not downloader.download(LONG, tmp_path, skip_download=True).file_path
    result = downloader.download(LONG, tmp_path, need_video=True)
    download.assert_called_once()
    assert download.call_args.args[0] == video
    assert result.duration == 3.1 and result.title == "标题"
    assert dy.Path(result.video_path).read_bytes() == b"video"
    assert dy.Path(result.file_path).read_bytes() == b"voice"
