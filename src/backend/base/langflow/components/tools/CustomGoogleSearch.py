from langflow.custom import CustomComponent
from langflow.inputs import SecretStrInput, MultilineInput, IntInput
from langchain_core.tools import Tool
from pydantic import BaseModel, Field
import json
import requests
from functools import partial


class CustomGoogleSearchAPIComponent(CustomComponent):
    display_name = "Google Search API With CustomComponent"
    description = "Google Search And Get Markdown Results."
    name = "CustomGoogleSearchAPI"

    def build_config(self):
        return {
            "k": {
                "display_name": "Number of results", "value": 4, "required": True,
            },
        }

    def build(
            self,
            k: int,
    ) -> Tool:
        return Tool(
            name="google_search",
            description="Search Google for recent results.",
            func=partial(self._run_tool, k),
            verbose=True,
            args_schema=self.MyGoogleSearchAPIToolSchema,
        )

    class MyGoogleSearchAPIToolSchema(BaseModel):
        query: str = Field(..., description="The google search query.")

    def _google_search_api(self, k: int, query: str) -> list[str]:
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
            snippets = response.json()[:k]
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

    def _run_tool(self, k: int, query: str) -> str:
        """Run the tool."""
        top_urls = self._google_search_api(k=k, query=query)
        results = [self._url_markdown_parser(url) for url in top_urls]
        results = [res for res in results if len(res) > 0]
        if len(results) == 0:
            return "No good Google Search Result was found"
        return "\n\n".join(results)
