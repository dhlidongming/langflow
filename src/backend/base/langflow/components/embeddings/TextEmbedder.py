import json
import base64
from typing import TYPE_CHECKING

from langflow.custom import Component
from langflow.io import HandleInput, MessageInput, Output
from langflow.schema import Data

if TYPE_CHECKING:
    from langflow.field_typing import Embeddings
    from langflow.schema.message import Message


class TextEmbedderComponent(Component):
    display_name: str = "文本嵌入器"
    description: str = "使用指定的嵌入模型为给定消息生成嵌入。"
    icon = "binary"

    inputs = [
        HandleInput(
            name="embedding_model",
            display_name="嵌入模型",
            info="用于生成嵌入的嵌入模型。",
            input_types=["Embeddings"],
        ),
        MessageInput(
            name="message",
            display_name="消息",
            info="要生成嵌入的消息。",
        ),
        MessageInput(
            name="batch_message",
            display_name="批量数据",
            info='要批量嵌入的数据，格式为base64字符串。',
        ),
    ]

    outputs = [
        Output(display_name="嵌入数据", name="embeddings", method="generate_embeddings"),
    ]

    def base64_to_array(self, base64_str):
        # 使用 Base64 解码字符串得到字节数据
        byte_data = base64.b64decode(base64_str)

        # 将字节数据解码为字符串
        combined_string = byte_data.decode('utf-8')

        # 使用之前用来合并字符串的分隔符拆分字符串
        array = combined_string.split(',')

        return array

    async def generate_embeddings(self) -> Data:
        embedding_model: Embeddings = self.embedding_model
        message: Message = self.message

        # Extract the text content from the message
        text_content = message.text

        batch_message: Message = self.batch_message
        text_content_batch = batch_message.text

        if text_content != '' and text_content_batch != '':
            raise ValueError("不要同时传入单条文本和批量文本")

        if text_content:
            # Generate embeddings using the provided embedding model
            embeddings = await embedding_model.aembed_documents([text_content])

            # Assuming the embedding model returns a list of embeddings, we take the first one
            embedding_vector = embeddings[0] if embeddings else []

            # Create a Data object to encapsulate the results
            result_data = Data(data={"text": text_content, "embeddings": embedding_vector})

            self.status = {"text": text_content, "embeddings": embedding_vector}
        elif text_content_batch:
            text_content_batch = self.base64_to_array(text_content_batch)

            # Generate embeddings using the provided embedding model
            embeddings = await embedding_model.aembed_documents(text_content_batch)

            # Assuming the embedding model returns a list of embeddings, we take the first one
            embedding_vector = embeddings if embeddings else [[]]

            # Create a Data object to encapsulate the results
            result_data = [Data(data={"text": t, "embeddings": e}) for t, e in zip(text_content_batch, embedding_vector)]

            self.status = result_data
        else:
            raise ValueError("必须传入单条文本或批量文本")
        return result_data
