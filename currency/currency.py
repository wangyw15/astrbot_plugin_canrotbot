from pathlib import Path
from typing import TypedDict

from httpx import AsyncClient
from jinja2 import Environment, FileSystemLoader


class CurrencyData(TypedDict):
    currencyType: str
    currencyCHName: str
    currencyENName: str
    reference: str
    foreignBuy: str
    foreignSell: str
    cashBuy: str
    cashSell: str
    publishDate: str
    publishTime: str


class CurrencyResponseSchema(TypedDict):
    code: int
    message: str
    data: list[CurrencyData]


class Currency:
    def __init__(self, proxy: str = "") -> None:
        self.client = AsyncClient(proxy=proxy or None)

        self.template_path = Path(__file__).parent / "templates"
        self.jinja_env = Environment(loader=FileSystemLoader([self.template_path]))

    def generate_info(self, currency_data: CurrencyData, markdown: bool = True) -> str:
        template = self.jinja_env.get_template(
            "markdown.jinja" if markdown else "plain.jinja"
        )
        return template.render(currency=currency_data)

    async def fetch(self) -> list[CurrencyData]:
        resp = await self.client.get("http://papi.icbc.com.cn/exchanges/ns/getLatest")
        resp.raise_for_status()

        data: CurrencyResponseSchema = resp.json()
        if data["message"] == "success" and data["code"] == 0:
            return data["data"]
        raise ValueError(
            f"Failed to fetch currency data: code {data['code']}, messsage: {data['message']}"
        )
