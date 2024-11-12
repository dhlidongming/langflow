import json
from typing import Union

import requests
from langchain_core.tools import Tool

from langflow.base.langchain_utilities.model import LCToolComponent
from langflow.inputs import SecretStrInput, MessageTextInput, IntInput, StrInput, BoolInput
from langflow.io import Output
from langflow.schema import Data
from pydantic import BaseModel, Field
from datetime import datetime


class UTCTimeConverterComponent(LCToolComponent):
    display_name = "时间工具"
    description = f"时间转换工具，完成字符串格式时间和UTC时间戳的相互转换。当前时间为{datetime.now()}"
    name = "UTCTimeConverter"

    inputs = [
        MessageTextInput(
            name="time",
            display_name="Time",
        ),
        BoolInput(
            name="str2utc",
            display_name="是否由字符串转换为UTC时间戳",
            value=True,
        ),
    ]

    outputs = [
        Output(name="run_model", display_name="Data（调试）", method="run_model"),
        Output(name="build_tool", display_name="Tool（Agent）", method="build_tool"),
    ]

    class Str2UTCSchema(BaseModel):
        query: str = Field(..., description=f"字符串格式的时间，格式为YYYY-MM-DD HH:MM:SS")

    class UTCToStrSchema(BaseModel):
        query: str = Field(..., description=f"UTC时间戳，单位为秒，如1693526400")

    def _convert_time(self, _time: str|int) -> int|str:
        """Convert time to UTC timestamp."""
        try:
            if self.str2utc:
                dt = datetime.strptime(_time, "%Y-%m-%d %H:%M:%S")
                return int(dt.timestamp())
            else:
                timestamp = int(_time)
                if timestamp > 1e10:  # Basic check to determine if milliseconds
                    timestamp = timestamp / 1000
                dt = datetime.fromtimestamp(timestamp)
                return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            if self.str2utc:
                raise ValueError("Invalid time format. Please use 'YYYY-MM-DD HH:MM:SS'.")
            else:
                raise ValueError("Invalid UTC timestamp. Plese use a valid integer.")

    def run_model(self) -> Data:
        results = self._convert_time(_time=self.time)
        # print(f"results: {results}")
        data = Data(text=str(results))
        self.status = data
        return data

    def _run_tool(self, query: str) -> str:
        """Run the tool."""
        results = self._convert_time(_time=query)
        return str(results)

    def build_tool(self) -> Tool:
        if self.str2utc:
            description = f"时间转换工具，传入字符串格式的时间，获取UTC时间戳。当前时间为{datetime.now()}"
            schema = self.Str2UTCSchema
        else:
            description = f"时间转换工具，传入UTC时间戳，获取字符串格式的时间。当前时间为{datetime.now()}"
            schema = self.UTCToStrSchema
        tool = Tool(
            name="time_converter",
            description=description,
            func=self._run_tool,
            verbose=True,
            args_schema=schema,
        )
        description_repr = repr(tool.description).strip("'")
        args_str = "\n".join([f"- {arg_name}: {arg_data['description']}" for arg_name, arg_data in tool.args.items()])
        self.status = f"{description_repr}\nArguments:\n{args_str}"
        return tool
