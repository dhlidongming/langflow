# from langflow.field_typing import Data
from langflow.custom import Component
from langflow.io import DropdownInput, Output, DataInput, StrInput
from langflow.schema.message import Message
from langflow.schema import Data
import json


class JoinDataComponent(Component):
    display_name = "合并（Join）Data"
    description = "根据传入的主键，将多个Data object合并为一个Data object。"
    name = "JoinDataComponent"

    inputs = [
        DataInput(name="data1", display_name="输入Data1", is_list=True),
        DataInput(name="data2", display_name="输入Data2", is_list=True),
        StrInput(name='key1', display_name='输入1的主键'),
        StrInput(name='key2', display_name='输入2的主键'),
        DropdownInput(name='join_type', display_name='join方法', options=['inner', 'left', 'right', 'full']),
    ]

    outputs = [
        Output(display_name="Join后Data", name="output", method="build_output"),
    ]

    def build_output(self) -> list[Data]:
        result = []
        join_type = self.join_type
        list1 = [i.data for i in self.data1]
        list2 = [i.data for i in self.data2]
        key1 = self.key1
        key2 = self.key2

        if join_type == 'inner':
            # Inner Join
            for item1 in list1:
                for item2 in list2:
                    if item1[key1] == item2[key2]:
                        combined = {**item1, **item2}
                        result.append(combined)

        elif join_type == 'left':
            # Left Join
            for item1 in list1:
                matched = False
                for item2 in list2:
                    if item1[key1] == item2[key2]:
                        combined = {**item1, **item2}
                        result.append(combined)
                        matched = True
                if not matched:
                    result.append(item1)

        elif join_type == 'right':
            # Right Join
            for item2 in list2:
                matched = False
                for item1 in list1:
                    if item1[key1] == item2[key2]:
                        combined = {**item1, **item2}
                        result.append(combined)
                        matched = True
                if not matched:
                    result.append(item2)

        elif join_type == 'full':
            # Full Join
            list1_keys = {item[key1] for item in list1}
            list2_keys = {item[key2] for item in list2}

            # Inner join part
            for item1 in list1:
                for item2 in list2:
                    if item1[key1] == item2[key2]:
                        combined = {**item1, **item2}
                        result.append(combined)

            # Left join part (not matched)
            unmatched_left = list1_keys - list2_keys
            for item1 in list1:
                if item1[key1] in unmatched_left:
                    result.append(item1)

            # Right join part (not matched)
            unmatched_right = list2_keys - list1_keys
            for item2 in list2:
                if item2[key2] in unmatched_right:
                    result.append(item2)

        else:
            raise ValueError(f"Unsupported join type: {join_type}")

        result = [Data(data=i) for i in result]
        self.status = result
        print(f'{result=}')
        return result
