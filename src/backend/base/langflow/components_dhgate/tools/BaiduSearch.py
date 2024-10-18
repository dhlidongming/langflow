import json
from typing import Union

import requests
from langchain_core.tools import Tool

from langflow.base.langchain_utilities.model import LCToolComponent
from langflow.inputs import SecretStrInput, MultilineInput, IntInput, StrInput, DropdownInput, BoolInput
from langflow.io import Output
from langflow.schema import Data
from pydantic import BaseModel, Field
import aiohttp


class BaiduSearchAPIComponent(LCToolComponent):
    display_name = "百度搜索工具"
    description = "百度搜索并获取Markdown结果。"
    name = "BaiduSearchAPI"

    inputs = [
        MultilineInput(
            name="input_value",
            display_name="搜索内容",
        ),
        IntInput(name="k", display_name="返回结果数", value=4, required=True),
        StrInput(
            name="scrape_api_base",
            display_name="服务URL",
            info="爬虫API基础服务URL",
            # advanced=True,
            value="http://dhgate-aiagent-tools-service.dhgate/api",
        ),
        DropdownInput(
            name="wait_until",
            display_name="网页等待策略",
            info="网页等待策略",
            options=["networkidle", "domcontentloaded", "load"],
            advanced=True,
            value="domcontentloaded",
        ),
        BoolInput(
            name="url_only",
            display_name="是否只返回搜索结果URL，默认为false",
            value=False,
        ),
    ]

    outputs = [
        Output(name="run_model", display_name="Data（调试）", method="run_model"),
        Output(name="build_tool", display_name="Tool（Agent）", method="build_tool"),
    ]

    class BaiduSearchAPIToolSchema(BaseModel):
        query: str = Field(..., description="The baidu search query.")

    def _baidu_search_api(self, query: str) -> list[str]:
        """Run query through BaiduSearch and parse result."""
        url = f"{self.scrape_api_base}/search_content" if not self.url_only else f"{self.scrape_api_base}/search"
        payload = json.dumps({"q": query, 'top_k': self.k, "search_engine": "baidu", 'wait_until': self.wait_until})
        headers = {
            "Content-Type": "application/json"
        }

        snippets = []
        response = requests.post(url, headers=headers, data=payload)
        # print(f'response:{response}')
        if response.status_code == 200:
            # print(response.text)
            snippets = response.json()[:self.k]
        return snippets

    async def _abaidu_search_api(self, query: str) -> list[str]:
        """Run query through BaiduSearch and parse result."""
        url = f"{self.scrape_api_base}/search_content" if not self.url_only else f"{self.scrape_api_base}/search"
        payload = json.dumps({"q": query, 'top_k': self.k, "search_engine": "baidu", 'wait_until': self.wait_until})
        headers = {
            "Content-Type": "application/json"
        }

        snippets = []
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=payload) as response:
                if response.status == 200:
                    snippets = (await response.json())[:self.k]
        return snippets

    async def run_model(self) -> Union[Data, list[Data]]:
        # TODO 组件作为工作流一部分，可以用异步方法；作为agent工具来调用存在问题。
        results = await self._abaidu_search_api(query=self.input_value)
        # print(f"results: {results}")
        data = [Data(text=res) for res in results if len(res) > 0]
        self.status = data
        return data

    def _run_tool(self, query: str) -> str:
        """Run the tool."""
        results = self._baidu_search_api(query=query)
        results = [res for res in results if len(res) > 0]
        if len(results) == 0:
            return "No good Baidu Search Result was found"
        return "\n\n".join(results)

    def build_tool(self) -> Tool:
        return Tool(
            name="baidu_search",
            description="Search Baidu for recent results.",
            func=self._run_tool,
            verbose=True,
            args_schema=self.BaiduSearchAPIToolSchema,
        )
