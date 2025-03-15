from __future__ import annotations

from typing import TYPE_CHECKING

from langflow.custom import Component
from langflow.io import DataFrameInput, HandleInput, MultilineInput, Output, StrInput
from langflow.schema import DataFrame

if TYPE_CHECKING:
    from langchain_core.runnables import Runnable


class BatchRunComponent(Component):
    display_name = "批量运行"
    description = (
        "对DataFrame的文本列的每一行运行语言模型，并返回一个新DataFrame，其中包含两个列："
        "'text_input'（原始文本）和'model_response'（包含模型响应）。"
    )
    icon = "List"
    beta = True

    inputs = [
        HandleInput(
            name="model",
            display_name="语言模型",
            info="在此处连接您的LLM组件的 '语言模型' 输出。",
            input_types=["LanguageModel"],
        ),
        MultilineInput(
            name="system_message",
            display_name="系统消息",
            info="DataFrame所有行的多行系统指令。",
            required=False,
        ),
        DataFrameInput(
            name="df",
            display_name="数据框",
            info="我们将把'DataFrame'中指定的'column_name'列视为文本消息。",
        ),
        StrInput(
            name="column_name",
            display_name="列名",
            info="要视为文本消息的DataFrame列的名称。默认='text'。",
            value="text",
        ),
    ]

    outputs = [
        Output(
            display_name="批量结果",
            name="batch_results",
            method="run_batch",
            info="一个包含 'text_input' 和 'model_response' 两个列的DataFrame。",
        ),
    ]

    async def run_batch(self) -> DataFrame:
        """For each row in df[column_name], combine that text with system_message, then invoke the model asynchronously.

        Returns a new DataFrame of the same length, with columns 'text_input' and 'model_response'.
        """
        model: Runnable = self.model
        system_msg = self.system_message or ""
        df: DataFrame = self.df
        col_name = self.column_name or "text"

        if col_name not in df.columns:
            msg = f"Column '{col_name}' not found in the DataFrame."
            raise ValueError(msg)

        # Convert the specified column to a list of strings
        user_texts = df[col_name].astype(str).tolist()

        # Prepare the batch of conversations
        conversations = [
            [{"role": "system", "content": system_msg}, {"role": "user", "content": text}]
            if system_msg
            else [{"role": "user", "content": text}]
            for text in user_texts
        ]
        model = model.with_config(
            {
                "run_name": self.display_name,
                "project_name": self.get_project_name(),
                "callbacks": self.get_langchain_callbacks(),
            }
        )

        responses = await model.abatch(conversations)

        # Build the final data, each row has 'text_input' + 'model_response'
        rows = []
        for original_text, response in zip(user_texts, responses, strict=False):
            resp_text = response.content if hasattr(response, "content") else str(response)

            row = {"text_input": original_text, "model_response": resp_text}
            rows.append(row)

        # Convert to a new DataFrame
        return DataFrame(rows)  # Langflow DataFrame from a list of dicts
