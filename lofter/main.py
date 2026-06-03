import re

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star

from .lofter import Lofter


class LofterPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)

        self.lofter = None
        cookie = config.get("lofter_cookie", "")
        if cookie:
            self.lofter = Lofter(cookies=cookie)
        else:
            logger.warning("Lofter Cookie is not configured!")

    @filter.event_message_type(filter.EventMessageType.ALL)
    async def lofter_link(self, event: AstrMessageEvent):
        """监听 Lofter 链接，例如 https://xxx.lofter.com/post/xxxxxx"""
        if self.lofter is None:
            return

        match = re.search(self.lofter.LINK_PATTERN, event.message_str)
        if not match:
            return

        url = match[0]
        try:
            post = await self.lofter.fetch_post(url)
        except Exception:
            return

        is_qq = event.get_platform_name() == "qq_official"
        is_markdown = is_qq
        text = self.lofter.render_post(post, markdown=is_markdown)
        if not is_qq:
            text += "\n链接: " + url
        return event.plain_result(text)
