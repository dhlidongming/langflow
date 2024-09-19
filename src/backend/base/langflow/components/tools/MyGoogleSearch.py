import json
from typing import Union

import requests
from langchain_core.tools import Tool

from langflow.base.langchain_utilities.model import LCToolComponent
from langflow.inputs import SecretStrInput, MultilineInput, IntInput
from langflow.schema import Data
from pydantic import BaseModel, Field


class MyGoogleSearchAPIComponent(LCToolComponent):
    display_name = "My Google Search API"
    description = "Google Search And Get Markdown Results."
    name = "MyGoogleSearchAPI"

    inputs = [
        MultilineInput(
            name="input_value",
            display_name="Input",
        ),
        IntInput(name="k", display_name="Number of results", value=4, required=True),
    ]

    class MyGoogleSearchAPIToolSchema(BaseModel):
        query: str = Field(..., description="The google search query.")

    def _google_search_api(self, query: str) -> list[str]:
        """Run query through GoogleSearch and parse result."""
        url = "http://127.0.0.1:8000/api/search"
        payload = json.dumps({"q": query})
        headers = {
            "Content-Type": "application/json"
        }

        snippets = []
        response = requests.post(url, headers=headers, data=payload)
        print(f'response:{response}')
        if response.status_code == 200:
            print(response.text)
            snippets = response.json()[:self.k]
        return snippets

    def _url_markdown_parser(self, url: str) -> str:
        """Parse URL and return markdown format."""
        try:
            payload = json.dumps({"url": url})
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

    def run_model(self) -> Union[Data, list[Data]]:
        top_urls = self._google_search_api(query=self.input_value)
        print(f"top_urls: {top_urls}")
        results = [self._url_markdown_parser(url) for url in top_urls]
        print(f"results: {results}")
        data = [Data(data={'snippet': res}, text=res) for res in results if len(res) > 0]
        self.status = data
        return data

    def _run_tool(self, query: str) -> str:
        """Run the tool."""
        top_urls = self._google_search_api(query=query)
        results = [self._url_markdown_parser(url) for url in top_urls]
        results = [res for res in results if len(res) > 0]
        if len(results) == 0:
            return "No good Google Search Result was found"
        return "\n\n".join(results)

    def build_tool(self) -> Tool:
        return Tool(
            name="google_search",
            description="Search Google for recent results.",
            func=self._run_tool,
            verbose=True,
            args_schema=self.MyGoogleSearchAPIToolSchema,
        )
