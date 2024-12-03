from langchain_mistralai.embeddings import MistralAIEmbeddings
from langflow.field_typing import Embeddings
from langflow.io import BoolInput, DictInput, DropdownInput, FloatInput, IntInput, Output, StrInput
from langflow.base.models.model import LCModelComponent



class DHGateEmbeddingsComponent(LCModelComponent):
    display_name = "DHGate嵌入模型"
    description = "使用大模型网关模型，生成嵌入向量。"
    name = "DHGateEmbeddings"

    SUPPORT_MODEL_NAMES = [
        "nomic-embed-text-v1.5"
    ]

    inputs = [
        DropdownInput(
            name="model",
            display_name="模型名称",
            advanced=False,
            options=SUPPORT_MODEL_NAMES,
            value=SUPPORT_MODEL_NAMES[0],
        ),
        IntInput(
            name="max_concurrent_requests",
            display_name="最大并发请求数",
            advanced=True,
            value=64,
        ),
        IntInput(name="max_retries", display_name="最大重试次数", advanced=True, value=5),
        IntInput(name="timeout", display_name="请求超时时间（秒）", advanced=True, value=120),
        StrInput(
            name="endpoint",
            display_name="大模型网关Base URL",
            advanced=True,
            value="https://llm.dhgateinternal.com"
        ),
    ]

    outputs = [
        Output(display_name="Embeddings", name="嵌入模型", method="build_embeddings"),
    ]

    def build_embeddings(self) -> Embeddings:
        api_key = self.variables('dhgate-llm-api-key', 'api_key')
        return MistralAIEmbeddings(
            api_key=api_key,
            model=self.model,
            endpoint=self.endpoint,
            max_concurrent_requests=self.max_concurrent_requests,
            max_retries=self.max_retries,
            timeout=self.timeout,
        )
