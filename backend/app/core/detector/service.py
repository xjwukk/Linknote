from urllib.parse import urlparse


def detect_source(url: str) -> tuple[str, str]:
    host = urlparse(url).netloc.lower()
    if "bilibili.com" in host or "b23.tv" in host:
        return "bilibili", "video"
    if "xiaohongshu.com" in host or "xhslink.com" in host:
        return "xhs", "post"
    if any(
        token in host
        for token in (
            "youtube.com",
            "youtu.be",
            "vimeo.com",
            "twitter.com",
            "x.com",
            "tiktok.com",
            "instagram.com",
            "douyin.com",
        )
    ):
        return "generic-video", "video"
    return "web", "article"
