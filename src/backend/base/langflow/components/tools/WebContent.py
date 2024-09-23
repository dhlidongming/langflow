import json
from typing import Union

import requests
from langchain_core.tools import Tool

from langflow.base.langchain_utilities.model import LCToolComponent
from langflow.inputs import SecretStrInput, MultilineInput, IntInput, BoolInput
from langflow.schema import Data
from pydantic import BaseModel, Field


class WebContentComponent(LCToolComponent):
    display_name = "Web Content"
    description = "Get the html or markdown content of a webpage."
    name = "WebContent"

    inputs = [
        MultilineInput(
            name="url",
            display_name="URL",
        ),
        BoolInput(
            name="is_markdown",
            display_name="Markdown",
        )
    ]

    class MyGoogleSearchAPIToolSchema(BaseModel):
        url: str = Field(..., description="The URL to scrape.")

    def _url_parser(self, url: str) -> str:
        """Parse URL and return readable format."""
        try:
            payload = json.dumps({"url": url, "raw": not self.is_markdown})
            headers = {
                "Content-Type": "application/json",
            }

            api_url = "http://127.0.0.1:8000/api/page_content"
            response = requests.post(api_url, headers=headers, data=payload)
            if response.status_code == 200:
                markdown = response.text
                return markdown
            return ""
        except requests.RequestException as error:
            print(f"Error fetching or converting HTML from {url}:", error)
            return ""

    def run_model(self) -> Data:
        res = self._url_parser(url=self.url)
        data = Data(data={'snippet': res}, text=res)
        self.status = data
        return data

    def _run_tool(self, url: str) -> str:
        """Run the tool."""
        res = self._url_parser(url=url)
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
            args_schema=self.MyGoogleSearchAPIToolSchema,
        )
