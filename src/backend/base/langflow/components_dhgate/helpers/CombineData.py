# from langflow.field_typing import Data
from langflow.custom import Component
from langflow.io import MessageTextInput, Output, DataInput, StrInput
from langflow.schema.message import Message
from langflow.schema import Data
import json


class CombineDataComponent(Component):
    display_name = "Combine Data"
    description = "Combines multiple data sources into a single unified Data object."
    name = "CombineDataComponent"

    inputs = [
        DataInput(name="data", is_list=True, display_name="Data"),
        StrInput(name='key', display_name='Key')
    ]

    outputs = [
        Output(display_name="Output", name="output", method="build_output"),
    ]

    def build_output(self) -> list[Data]:
        merge_data = []
        idx_dict = {}
        for d in self.data:
            data = d.data
            if data[self.key] not in idx_dict:
                merge_data.append(data)
                idx_dict[data[self.key]] = len(merge_data) - 1
            else:
                idx = idx_dict[data[self.key]]
                for k, v in data.items():
                    if k != self.key:
                        merge_data[idx][k] = v
        return [Data(data=d) for d in merge_data]
