from langflow.custom import Component
from langflow.inputs import StrInput
from langflow.schema import Data
from langflow.schema.dataframe import DataFrame
from langflow.template import Output


class CreateListComponent(Component):
    display_name = "创建列表"
    description = "创建文本列表。"
    icon = "list"
    name = "CreateList"
    legacy = True

    inputs = [
        StrInput(
            name="texts",
            display_name="文本",
            info="输入一个或多个文本。",
            is_list=True,
        ),
    ]

    outputs = [
        Output(display_name="Data List", name="list", method="create_list"),
        Output(display_name="DataFrame", name="dataframe", method="as_dataframe"),
    ]

    def create_list(self) -> list[Data]:
        data = [Data(text=text) for text in self.texts]
        self.status = data
        return data

    def as_dataframe(self) -> DataFrame:
        """Convert the list of Data objects into a DataFrame.

        Returns:
            DataFrame: A DataFrame containing the list data.
        """
        return DataFrame(self.create_list())
