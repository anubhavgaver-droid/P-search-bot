"""Choosing the cover picture of a story.

Pocket FM pages contain the same cover several times: a tiny blurred placeholder (?w=32), a small 480 px AVIF copy and
the original, full size file. The old code could take the tiny blur or a site icon. Here we always return the original
(the address without any size / format / quality options) and never a site icon or logo."""
import asyncio
import html
import io
import logging
import re

import aiohttp
from PIL import Image

log = logging.getLogger("cover")
MAX_BYTES = 20 * 1024 * 1024

CDN_IMG = re.compile(r"https?://[^\s\"'<>)\\]+/images/media_[A-Za-z0-9]+\.(?:webp|jpe?g|png|avif)", re.I)
NOT_A_COVER = re.compile(r"logo|icon|sprite|placeholder|default|favicon|avatar|\.svg|glow|badge", re.I)
MD_IMAGE = re.compile(r'!\[([^\]]*)\]\((https?://[^)\s]+)(?:\s+"[^"]*")?\)')


def strip_options(url: str) -> str:
    """.../media_x.webp?w=480&fmt=avif&q=60  ->  .../media_x.webp   (the original, biggest version)"""
    return html.unescape(url or "").strip().split("?")[0].split("#")[0]


def clean(url: str | None) -> str | None:
    if not url:
        return None
    base = strip_options(url)
    return base if base.startswith("http") and not NOT_A_COVER.search(base) else None


def is_cover_url(url: str | None) -> bool:
    return bool(url and CDN_IMG.fullmatch(strip_options(url)))


def is_poor(url: str | None) -> bool:
    """A stored cover that should be replaced: missing, still carrying size options (thumbnail), or not a real cover file."""
    return (not url) or ("?" in url) or (not is_cover_url(url))


def pick(og_image: str | None, body: str = "", title: str = "") -> str | None:
    """og:image if it is a real cover; otherwise the first real cover picture found in the page text."""
    og = clean(og_image)
    if og and is_cover_url(og):
        return og
    m = CDN_IMG.search(body or "")
    if m:
        return strip_options(m.group(0))
    return og


def from_markdown(md: str, title: str = "") -> str | None:
    """Cover of a story from a markdown dump of its page: the picture named like the story, else the first real cover."""
    images = MD_IMAGE.findall(md or "")
    wanted = (title or "").strip().lower()
    for alt, url in images:
        if wanted and alt.strip().lower() == wanted and is_cover_url(url):
            return strip_options(url)
    for _alt, url in images:
        if is_cover_url(url):
            return strip_options(url)
    return None


async def verify(session, url: str | None) -> str | None:
    """Make sure the cover address really delivers a picture. If the original does not, the same picture in a 1080 px
    version (the website's own size options) is tried. When the network is unsure the original is kept."""
    if not url:
        return None
    for cand in (url, f"{url}?w=1080&fmt=webp&q=90"):
        try:
            async with session.head(cand, allow_redirects=True, timeout=aiohttp.ClientTimeout(total=6)) as r:
                size = int(r.headers.get("Content-Length", "0") or 0)
                if r.status == 200 and r.headers.get("Content-Type", "").startswith("image") and (size == 0 or size >= 4000):
                    return cand
        except Exception:
            return url
    return url


async def download_original(session, url: str | None) -> tuple[bytes, int, int] | None:
    """Downloads the cover ourselves -> (bytes, width, height) of the biggest version that really opens."""
    if not url or not url.startswith("http"):
        return None
    base = strip_options(url)
    best = None
    for cand in dict.fromkeys((base, f"{base}?w=1080&fmt=webp&q=95", url)):
        try:
            async with session.get(cand, timeout=aiohttp.ClientTimeout(total=10)) as r:
                if r.status != 200 or int(r.headers.get("Content-Length") or 0) > MAX_BYTES:
                    continue
                data = await r.read()
            w, h = Image.open(io.BytesIO(data)).size
        except Exception as e:
            log.warning("cover download failed %s: %r", cand[:110], e)
            continue
        if not best or w * h > best[1] * best[2]:
            best = (data, w, h)
        if min(w, h) >= 720:
            break
    if best:
        log.info("cover %s -> %sx%s", base[:110], best[1], best[2])
    return best


def _to_jpeg(data: bytes) -> bytes:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((2560, 2560), Image.LANCZOS)      # only shrinks, never enlarges
    out = io.BytesIO()
    img.save(out, "JPEG", quality=95, subsampling=0)
    return out.getvalue()


async def hd_jpeg(session, url: str | None) -> bytes | None:
    """High quality JPEG bytes ready to upload to Telegram (which often cannot fetch webp links itself)."""
    got = await download_original(session, url)
    if not got:
        return None
    try:
        return await asyncio.to_thread(_to_jpeg, got[0])
    except Exception as e:
        log.warning("cover convert failed: %r", e)
        return None
