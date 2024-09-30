import json
from typing import Union

import requests
from langchain_core.tools import Tool

from langflow.base.langchain_utilities.model import LCToolComponent
from langflow.inputs import SecretStrInput, MultilineInput, IntInput, BoolInput, StrInput
from langflow.io import Output
from langflow.schema.message import Message
from langflow.schema import Data
from pydantic import BaseModel, Field


class WebContentComponent(LCToolComponent):
    display_name = "网页内容获取工具"
    description = "获取网页的HTML或Markdown内容。"
    name = "WebContent"

    inputs = [
        MultilineInput(
            name="url",
            is_list=True,
            display_name="网页URL",
        ),
        BoolInput(
            name="is_markdown",
            display_name="是否返回markdown（默认为True）",
            value=True,
        ),
        StrInput(
            name="scrape_api_base",
            display_name="服务URL",
            info="爬虫API基础服务URL",
            # advanced=True,
            value="http://dhgate-aiagent-tools-service.dhgate/api",
        ),
    ]

    outputs = [
        Output(name="api_run_model", display_name="Data（调试）", method="run_model"),
        Output(name="api_build_tool", display_name="Tool（Agent）", method="build_tool"),
        Output(name="api_run_model_message", display_name="Message（调试）", method="run_model_message"),
    ]

    class WebContentToolSchema(BaseModel):
        url: str = Field(..., description="The URL to scrape.")

    def _url_parser(self, urls: str) -> list[str]:
        """Parse URL and return readable format."""
        result = []
        batch_size = 20
        for idx in range(0, len(urls), batch_size):
            url_batch = urls[idx:idx+batch_size]
            try:
                payload = json.dumps({"url": url_batch, "raw": not self.is_markdown})
                headers = {
                    "Content-Type": "application/json",
                }

                api_url = f"{self.scrape_api_base}/page_content"
                response = requests.post(api_url, headers=headers, data=payload)
                if response.status_code == 200:
                    result += response.json()
                else:
                    result += ["" for _ in range(len(url_batch))]
            except requests.RequestException as error:
                print(f"Error fetching or converting HTML from {url_batch}:", error)
                result += ["" for _ in range(len(url_batch))]
        return result

    def run_model_message(self) -> Union[Message, list[Message]]:
        results = self._url_parser(urls=self.url)
        data = [Message(text=res) for res in results]
        if len(data) == 1:
            data = data[0]
        self.status = data
        return data

    def run_model(self) -> Union[Data, list[Data]]:
        results = self._url_parser(urls=self.url)
        data = [Data(url=url, content=res) for res, url in zip(results, self.url)]
        if len(data) == 1:
            data = data[0]
        self.status = data
        return data

    def _run_tool(self, url: str) -> str:
        """Run the tool."""
        res = self._url_parser(urls=url)
        res = "\n\n".join(res)
        return res

    def build_tool(self) -> Tool:
        if self.is_markdown:
            description = "Get the markdown content of a webpage."
        else:
            description = "Get the html content of a webpage."
        return Tool(
            name="web_content",
            description=description,
            func=self._run_tool,
            verbose=True,
            args_schema=self.WebContentToolSchema,
        )
