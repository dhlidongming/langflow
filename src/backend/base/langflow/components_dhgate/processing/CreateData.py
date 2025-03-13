from typing import Any

from langflow.custom import Component
from langflow.field_typing.range_spec import RangeSpec
from langflow.inputs.inputs import BoolInput, DictInput, IntInput, MessageTextInput
from langflow.io import Output
from langflow.schema import Data
from langflow.schema.dotdict import dotdict
from langflow.schema.message import Message
from langchain_core.documents import Document


class CreateDataComponent(Component):
    display_name: str = "创建Data"
    description_cn: str = "动态创建一个指定字段数量的Data。"
    name: str = "CreateData"
    MAX_NUMBER_OF_FIELDS = 15

    inputs = [
        IntInput(
            name="number_of_fields",
            display_name="字段数量",
            info="要添加到记录中的字段数量。",
            real_time_refresh=True,
            value=1,
            range_spec=RangeSpec(min=1, max=15, step=1, step_type="int"),
        ),
        MessageTextInput(
            name="text_key",
            display_name="文本键",
            info="用于标识要作为文本内容的字段的键。",
            advanced=True,
        ),
        BoolInput(
            name="text_key_validator",
            display_name="文本键验证器",
            advanced=True,
            info="如果启用，则检查给定的“文本键”是否存在于给定的“数据”中。",
        ),
    ]

    outputs = [
        Output(display_name="输出Data", name="data", method="build_data"),
    ]

    def update_build_config(self, build_config: dotdict, field_value: Any, field_name: str | None = None):
        if field_name == "number_of_fields":
            default_keys = ["code", "_type", "number_of_fields", "text_key", "text_key_validator"]
            try:
                field_value_int = int(field_value)
            except ValueError:
                return build_config
            existing_fields = {}
            if field_value_int > self.MAX_NUMBER_OF_FIELDS:
                build_config["number_of_fields"]["value"] = self.MAX_NUMBER_OF_FIELDS
                msg = (
                    f"Number of fields cannot exceed {self.MAX_NUMBER_OF_FIELDS}. Try using a Component to combine two Data."
                )
                raise ValueError(msg)
            if len(build_config) > len(default_keys):
                # back up the existing template fields
                for key in build_config.copy():
                    if key not in default_keys:
                        existing_fields[key] = build_config.pop(key)

            for i in range(1, field_value_int + 1):
                key = f"field_{i}_key"
                if key in existing_fields:
                    field = existing_fields[key]
                    build_config[key] = field
                else:
                    field = DictInput(
                        display_name=f"Field {i}",
                        name=key,
                        info=f"Key for field {i}.",
                        input_types=["Message", "Data"],
                    )
                    build_config[field.name] = field.to_dict()

            build_config["number_of_fields"]["value"] = field_value_int
        return build_config

    async def build_data(self) -> Data:
        data = self.get_data()
        return_data = Data(data=data, text_key=self.text_key)
        self.status = return_data
        if self.text_key_validator:
            self.validate_text_key()
        return return_data

    def get_dict_from_dictinput(self, dict_input):
        # TODO DictInput与不同类型输出连接，接收到数据可能有多种类型，分别进行处理。
        _value_dict = {}
        for _key, value in dict_input.items():
            if isinstance(value, Message):
                _value_dict[_key] = getattr(value, value.text_key)
            elif isinstance(value, Data):
                _value_dict[_key] = value.get_text()
            elif isinstance(value, list) and len(value) > 0 and isinstance(value[0], Data):
                _value_dict[_key] = [d.data for d in value]
            elif isinstance(value, Document):
                if len(value.page_content) > 0:
                    _value_dict[_key] = value.page_content
                else:
                    _value_dict[_key] = value.metadata
            elif isinstance(value, list) and len(value) > 0 and isinstance(value[0], Document):
                _value_dict[_key] = [v.page_content if len(v.page_content) > 0 else v.metadata for v in value]
            elif isinstance(value, list) and len(value) > 0 and isinstance(value[0], dict) and 'role' in value[0] and 'content' in value[0]:
                _value_dict[_key] = value[0]['content']
            elif isinstance(value, dict) and len(value) == 1:
                _value_dict[_key] = list(value.values())[0]
            elif isinstance(value, dict) and 'role' in value and 'content' in value:
                _value_dict[_key] = value['content']
            elif isinstance(value, str):
                _value_dict[_key] = value
        return _value_dict

    def get_data(self):
        """Function to get the Data from the attributes."""
        data = {}
        for value_dict in self._attributes.values():
            if isinstance(value_dict, dict):
                _value_dict = self.get_dict_from_dictinput(value_dict)
                data.update(_value_dict)
        return data

    def validate_text_key(self):
        """This function validates that the Text Key is one of the keys in the Data."""
        data_keys = self.get_data().keys()
        if self.text_key not in data_keys and self.text_key != "":
            formatted_data_keys = ", ".join(data_keys)
            msg = f"Text Key: '{self.text_key}' not found in the Data keys: '{formatted_data_keys}'"
            raise ValueError(msg)
