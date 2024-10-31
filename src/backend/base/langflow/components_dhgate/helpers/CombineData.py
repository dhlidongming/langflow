# from langflow.field_typing import Data
from langflow.custom import Component
from langflow.io import MessageTextInput, Output, DataInput, StrInput
from langflow.schema.message import Message
from langflow.schema import Data
import json


class CombineDataComponent(Component):
    display_name = "合并（merge）Data"
    description = "根据传入的主键，将多个Data object合并为一个Data object。"
    name = "CombineDataComponent"

    inputs = [
        DataInput(name="data列表", info="输入Data列表，可以将多个Data连接到此节点", is_list=True, display_name="输入Data"),
        StrInput(name='key', display_name='主键')
    ]

    outputs = [
        Output(display_name="合并后Data", name="output", method="build_output"),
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
