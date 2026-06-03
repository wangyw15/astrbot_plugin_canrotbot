import json
import re
from pathlib import Path
from typing import TypedDict, cast
from urllib.parse import urlparse, urlunparse

from bs4 import BeautifulSoup
from httpx import AsyncClient
from jinja2 import Environment, FileSystemLoader


class LofterPost(TypedDict):
    title: str
    creator: str
    images: list[str]
    text: str
    tags: list[str]
    comments: int
    popularity: int


class Lofter:
    LINK_PATTERN = re.compile(r"(?:https?:\/\/)?\S+\.lofter\.com\/post\/[a-zA-Z0-9_]+")

    # 初始化 Jinja2 环境
    TEMPLATE_DIR = Path(__file__).parent / "templates"
    JINJA_ENV = Environment(loader=FileSystemLoader(TEMPLATE_DIR))

    def __init__(self, proxy: str = "", cookies: str = "") -> None:
        self.client = AsyncClient(proxy=proxy or None)

        if cookies:
            self.set_cookies(cookies)

    def set_cookies(self, cookies: str = "") -> None:
        cookies_converted: dict[str, str] = {}
        cookies_data: list[dict[str, str]] | dict[str, str] = json.loads(cookies)
        if isinstance(cookies_data, list):
            cookies_converted = {i["name"]: i["value"] for i in cookies_data}
        else:
            cookies_converted = cookies_data
        self.client.cookies = cookies_converted

    async def fetch_post(self, url: str):
        resp = await self.client.get(url)
        if not resp.is_success:
            raise ValueError("Failed to fetch Lofter post: " + url)

        post: LofterPost = {
            "title": "",
            "creator": "",
            "images": [],
            "text": "",
            "tags": [],
            "comments": -1,
            "popularity": -1,
        }
        soup = BeautifulSoup(resp.text)

        # 标题
        if title := soup.select_one("title"):
            post["title"] = "-".join(title.get_text().split("-")[:-1])

        # 作者
        if creator := soup.select_one("div.selfinfo h1>a"):
            post["creator"] = creator.get_text()

        # 图片
        imgs = soup.select("div.content img")
        for img in imgs:
            if src := img.attrs.get("src", ""):
                parsed = urlparse(cast(str, src))
                post["images"].append(
                    urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", "", ""))
                )

        # 文字
        if text := soup.select_one("div.content div.text"):
            post["text"] = text.get_text()

        # 标签
        tags = soup.select("div.tag a")
        for tag in tags:
            post["tags"].append(tag.get_text().replace("●", "").strip())

        # 评论/热度
        links = soup.select("div.link a")
        for link in links:
            text = link.get_text()
            if count := re.search(r"\d+", text):
                count = int(count[0])
                if text.startswith("评论"):
                    post["comments"] = count
                elif text.startswith("热度"):
                    post["popularity"] = count

        return post

    @classmethod
    def render_post(cls, post: LofterPost, markdown: bool = False) -> str:
        """将 LofterPost 渲染为文本

        Args:
            post: Lofter 帖子数据
            markdown: 是否使用 Markdown 格式

        Returns:
            渲染后的文本
        """
        template_name = "lofter_post_md.jinja" if markdown else "lofter_post.jinja"
        template = cls.JINJA_ENV.get_template(template_name)
        return template.render(post=post)
