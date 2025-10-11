from typing import Any

from langflow.custom import Component
from langflow.field_typing.range_spec import RangeSpec
from langflow.inputs.inputs import BoolInput, DataInput, DictInput, IntInput, MessageTextInput
from langflow.io import Output
from langflow.schema import Data
from langflow.schema.dotdict import dotdict
from langflow.template.utils import update_template_values
from loguru import logger



class UpdateDataComponent(Component):
    display_name: str = "更新Data"
    description: str = "使用指定字段动态更新或追加数据。"
    name: str = "UpdateData"
    MAX_NUMBER_OF_FIELDS = 15

    inputs = [
        DataInput(
            name="old_data",
            display_name="输入Data",
            info="要更新的记录。",
            is_list=False,
        ),
        IntInput(
            name="number_of_fields",
            display_name="字段数量",
            info="要添加到数据的字段数量。",
            real_time_refresh=True,
            value=0,
            range_spec=RangeSpec(min=1, max=15, step=1, step_type="int"),
        ),
        MessageTextInput(
            name="text_key",
            display_name="文本键",
            info="标识要用作文本内容的字段的键。",
            advanced=True,
        ),
        BoolInput(
            name="text_key_validator",
            display_name="文本键验证器",
            advanced=True,
            info="如果启用，将检查所给的“文本键”是否存在于所给的“数据”中。",
        ),
    ]

    outputs = [
        Output(display_name="输出Data", name="data", method="build_data"),
    ]

    def update_build_config(self, build_config: dotdict, field_value: Any, field_name: str | None = None):
        if field_name == "number_of_fields":
            default_keys = ["code", "_type", "number_of_fields", "text_key", "old_data", "text_key_validator"]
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

    async def update_frontend_node(self, new_frontend_node: dict, current_frontend_node: dict):
        """保留动态字段的值和连接信息，确保更新后连线不会断开。
        
        This function is called after the code validation is done.
        It preserves the values and connections of dynamically generated field_{i}_key fields.
        """
        frontend_node = await super().update_frontend_node(new_frontend_node, current_frontend_node)
        
        # 重新生成基于 number_of_fields 的动态字段
        new_template = frontend_node.get("template", {})
        number_of_fields = new_template.get("number_of_fields", {}).get("value", 0)
        
        if number_of_fields:
            try:
                number_of_fields_int = int(number_of_fields)
                
                # 重新生成字段
                for i in range(1, number_of_fields_int + 1):
                    key = f"field_{i}_key"
                    # 只有当新模板中不存在此字段时才添加
                    if key not in new_template:
                        field = DictInput(
                            display_name=f"Field {i}",
                            name=key,
                            info=f"Key for field {i}.",
                            input_types=["Message", "Data"],
                        )
                        new_template[key] = field.to_dict()
            except Exception as e:
                # 如果解析失败，记录日志但不中断流程
                logger.opt(exception=True).debug(f"Failed to regenerate field_{i}_key fields during update: {e}")
        
        # 调用 update_template_values 保留旧字段的值和连接信息
        # 这确保了根据 number_of_fields 动态生成的输入字段
        # 在组件更新后仍然保留其值和连线
        update_template_values(
            new_template=frontend_node["template"], 
            previous_template=current_frontend_node["template"]
        )
        
        return frontend_node

    async def build_data(self) -> Data:
        new_data = self.get_data()
        self.old_data.data.update(new_data)
        if self.text_key:
            self.old_data.text_key = self.text_key
        self.status = self.old_data
        self.validate_text_key(self.old_data)
        return self.old_data

    def get_data(self):
        """Function to get the Data from the attributes."""
        data = {}
        for value_dict in self._attributes.values():
            if isinstance(value_dict, dict):
                # Check if the value of the value_dict is a Data
                _value_dict = {
                    key: value.get_text() if isinstance(value, Data) else value for key, value in value_dict.items()
                }
                data.update(_value_dict)
        return data

    def validate_text_key(self, data: Data):
        """This function validates that the Text Key is one of the keys in the Data."""
        data_keys = data.data.keys()
        if self.text_key not in data_keys and self.text_key != "":
            msg = f"Text Key: {self.text_key} not found in the Data keys: {','.join(data_keys)}"
            raise ValueError(msg)
