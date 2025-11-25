from langchain_community.tools import DuckDuckGoSearchRun

from langflow.custom.custom_component.component import Component
from langflow.inputs.inputs import IntInput, MessageTextInput
from langflow.schema.data import Data
from langflow.schema.dataframe import DataFrame
from langflow.template.field.base import Output


class DuckDuckGoSearchComponent(Component):
    """Component for performing web searches using DuckDuckGo."""

    display_name = "DuckDuckGo 搜索"
    description = "使用 DuckDuckGo 搜索网络，并可自定义结果限制"
    documentation = "https://python.langchain.com/docs/integrations/tools/ddg"
    icon = "DuckDuckGo"

    inputs = [
        MessageTextInput(
            name="input_value",
            display_name="搜索查询",
            required=True,
            info="要用 DuckDuckGo 执行的搜索查询",
            tool_mode=True,
        ),
        IntInput(
            name="max_results",
            display_name="最大结果数",
            value=5,
            required=False,
            advanced=True,
            info="返回的最大搜索结果数",
        ),
        IntInput(
            name="max_snippet_length",
            display_name="最大片段长度",
            value=100,
            required=False,
            advanced=True,
            info="每个结果片段的最大长度",
        ),
    ]

    outputs = [
        Output(display_name="数据框", name="dataframe", method="fetch_content_dataframe"),
    ]

    def _build_wrapper(self) -> DuckDuckGoSearchRun:
        """Build the DuckDuckGo search wrapper."""
        return DuckDuckGoSearchRun()

    def run_model(self) -> DataFrame:
        return self.fetch_content_dataframe()

    def fetch_content(self) -> list[Data]:
        """Execute the search and return results as Data objects."""
        try:
            wrapper = self._build_wrapper()

            full_results = wrapper.run(f"{self.input_value} (site:*)")

            result_list = full_results.split("\n")[: self.max_results]

            data_results = []
            for result in result_list:
                if result.strip():
                    snippet = result[: self.max_snippet_length]
                    data_results.append(
                        Data(
                            text=snippet,
                            data={
                                "content": result,
                                "snippet": snippet,
                            },
                        )
                    )
        except (ValueError, AttributeError) as e:
            error_data = [Data(text=str(e), data={"error": str(e)})]
            self.status = error_data
            return error_data
        else:
            self.status = data_results
            return data_results

    def fetch_content_dataframe(self) -> DataFrame:
        """Convert the search results to a DataFrame.

        Returns:
            DataFrame: A DataFrame containing the search results.
        """
        data = self.fetch_content()
        return DataFrame(data)
