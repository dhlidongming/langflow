import json
from typing import Union

import requests
from langchain_core.tools import Tool

from langflow.base.langchain_utilities.model import LCToolComponent
from langflow.inputs import SecretStrInput, MultilineInput, IntInput, StrInput
from langflow.io import Output
from langflow.schema import Data
from pydantic import BaseModel, Field
from datetime import datetime


class UTCTimeConverterComponent(LCToolComponent):
    display_name = "时间工具"
    description = f"时间转换工具，传入字符串格式的时间，获取UTC时间戳。当前时间为{datetime.now()}"
    name = "UTCTimeConverter"

    inputs = [
        StrInput(
            name="time_str",
            display_name="Time Str",
        ),
    ]

    outputs = [
        Output(name="run_model", display_name="Data（调试）", method="run_model"),
        Output(name="build_tool", display_name="Tool（Agent）", method="build_tool"),
    ]

    class TimeToolSchema(BaseModel):
        query: str = Field(..., description=f"字符串格式的时间，格式为YYYY-MM-DD HH:MM:SS")

    def _convert_time(self, time_str: str) -> int:
        """Convert time to UTC timestamp."""
        try:
            dt = datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
            return int(dt.timestamp())
        except ValueError:
            raise ValueError("Invalid time format. Please use 'YYYY-MM-DD HH:MM:SS'.")

    def run_model(self) -> Data:
        results = self._convert_time(time_str=self.time_str)
        # print(f"results: {results}")
        data = Data(text=str(results))
        self.status = data
        return data

    def _run_tool(self, query: str) -> str:
        """Run the tool."""
        results = self._convert_time(time_str=query)
        return str(results)

    def build_tool(self) -> Tool:
        tool = Tool(
            name="time_converter",
            description=f"时间转换工具，传入字符串格式的时间，获取UTC时间戳。当前时间为{datetime.now()}",
            func=self._run_tool,
            verbose=True,
            args_schema=self.TimeToolSchema,
        )
        description_repr = repr(tool.description).strip("'")
        args_str = "\n".join([f"- {arg_name}: {arg_data['description']}" for arg_name, arg_data in tool.args.items()])
        self.status = f"{description_repr}\nArguments:\n{args_str}"
        return tool
