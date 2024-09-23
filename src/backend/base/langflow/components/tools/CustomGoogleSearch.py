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
        self.k = k
        return Tool(
            name="google_search",
            description="Search Google for recent results.",
            func=self._run_tool,
            verbose=True,
            args_schema=self.MyGoogleSearchAPIToolSchema,
        )

    class MyGoogleSearchAPIToolSchema(BaseModel):
        query: str = Field(..., description="The google search query.")

    def _google_search_api(self, query: str) -> list[str]:
        """Run query through GoogleSearch and parse result."""
        url = "http://127.0.0.1:8000/api/search_content"
        payload = json.dumps({"q": query, 'top_k': self.k})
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

    def _run_tool(self, query: str) -> str:
        """Run the tool."""
        results = self._google_search_api(query=query)
        results = [res for res in results if len(res) > 0]
        if len(results) == 0:
            return "No good Google Search Result was found"
        return "\n\n".join(results)
