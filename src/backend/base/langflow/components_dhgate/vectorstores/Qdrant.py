from langchain.embeddings.base import Embeddings
from langchain_community.vectorstores import Qdrant

from langflow.base.vectorstores.model import LCVectorStoreComponent, check_cached_vector_store
from langflow.helpers.data import docs_to_data
from langflow.io import (
    DataInput,
    DropdownInput,
    HandleInput,
    IntInput,
    MultilineInput,
    SecretStrInput,
    StrInput,
    BoolInput,
    SliderInput,
)
from langflow.io import Output
from langflow.schema import Data
from langflow.schema.message import Message
from typing import Any
from langflow.schema.dotdict import dotdict
from langflow.field_typing.range_spec import RangeSpec


class QdrantVectorStoreComponent(LCVectorStoreComponent):
    display_name = "Qdrant向量库"
    description = "具有搜索功能的Qdrant向量存储"
    documentation = "https://python.langchain.com/docs/modules/data_connection/vectorstores/integrations/qdrant"
    icon = "Qdrant"

    inputs = [
        BoolInput(name="is_new_collection", display_name="新建 Collection", refresh_button=True, value=True,
                  real_time_refresh=True),
        MultilineInput(name="collection_name", display_name="新Collection名称"),
        StrInput(name="host", display_name="Host", value="milvus.jxq.dhgateinternal.com", advanced=True),
        IntInput(name="port", display_name="Port", value=32760, advanced=True),
        IntInput(name="grpc_port", display_name="gRPC Port", value=32761, advanced=True),
        SecretStrInput(name="api_key", load_from_db=False, display_name="API Key", advanced=True),
        StrInput(name="prefix", display_name="Prefix", advanced=True),
        IntInput(name="timeout", display_name="Timeout", advanced=True),
        StrInput(name="path", display_name="Path", advanced=True),
        StrInput(name="url", display_name="URL", advanced=True),
        DropdownInput(
            name="distance_func",
            display_name="Distance Function",
            options=["Cosine", "Euclidean", "Dot Product"],
            value="Cosine",
            advanced=True,
        ),
        StrInput(name="content_payload_key", display_name="Content Payload Key", value="page_content", advanced=True),
        StrInput(name="metadata_payload_key", display_name="Metadata Payload Key", value="metadata", advanced=True),
        MultilineInput(name="search_query", display_name="Search Query"),
        DataInput(
            name="ingest_data",
            display_name="导入数据",
            is_list=True,
        ),
        HandleInput(name="embedding", display_name="嵌入模型", input_types=["Embeddings"]),
        IntInput(
            name="number_of_results",
            display_name="结果数量",
            info="要返回的结果数量。",
            value=4,
            advanced=True,
        ),
        SliderInput(
            name="score_threshold",
            display_name="相似度阈值",
            value=0.1,
            range_spec=RangeSpec(min=0, max=1, step=0.01),
            show=True,
        ),
    ]

    outputs = [
        *LCVectorStoreComponent.outputs,
        Output(
            display_name="检查是否存在",
            name="check_exists",
            method="check_vector_store_exists",
        ),
    ]

    def update_build_config(self, build_config: dotdict, field_value: Any, field_name: str | None = None):
        if field_name == 'is_new_collection':
            if field_value:
                build_config['collection_name'] = MultilineInput(name="collection_name",
                                                                 display_name="新Collection名称").to_dict()
            else:
                build_config['collection_name'] = DropdownInput(name="collection_name",
                                                                display_name="已有Collection列表",
                                                                refresh_button=True,
                                                                options=self.get_all_collections()).to_dict()
        return build_config

    def get_all_collections(self):
        server_kwargs = {
            "host": self.host or None,
            "port": int(self.port),  # Ensure port is an integer
            "grpc_port": int(self.grpc_port),  # Ensure grpc_port is an integer
            # if api key is not provided, it will be set to None.
            # otherwise it may cause error: "SSL: WRONG_VERSION_NUMBER".
            "api_key": self.api_key or None,
            "prefix": self.prefix,
            # Ensure timeout is an integer
            "timeout": int(self.timeout) if self.timeout else None,
            "path": self.path or None,
            "url": self.url or None,
        }

        from qdrant_client import QdrantClient
        client = QdrantClient(**server_kwargs)
        result = client.get_collections()
        return [i.name for i in result.collections]

    @check_cached_vector_store
    def build_vector_store(self) -> Qdrant:
        if self.collection_name is None or self.collection_name == "":
            raise ValueError("Colleciton不能为空")
        qdrant_kwargs = {
            "collection_name": self.collection_name,
            "content_payload_key": self.content_payload_key,
            "metadata_payload_key": self.metadata_payload_key,
        }

        server_kwargs = {
            "host": self.host or None,
            "port": int(self.port),  # Ensure port is an integer
            "grpc_port": int(self.grpc_port),  # Ensure grpc_port is an integer
            # if api key is not provided, it will be set to None.
            # otherwise it may cause error: "SSL: WRONG_VERSION_NUMBER".
            "api_key": self.api_key or None,
            "prefix": self.prefix,
            # Ensure timeout is an integer
            "timeout": int(self.timeout) if self.timeout else None,
            "path": self.path or None,
            "url": self.url or None,
        }

        server_kwargs = {k: v for k, v in server_kwargs.items() if v is not None}
        documents = []

        for _input in self.ingest_data or []:
            if isinstance(_input, Data):
                documents.append(_input.to_lc_document())
            else:
                documents.append(_input)

        if not isinstance(self.embedding, Embeddings):
            msg = "Invalid embedding object"
            raise TypeError(msg)

        if documents:
            qdrant = Qdrant.from_documents(documents, embedding=self.embedding, **qdrant_kwargs, **server_kwargs)
        else:
            from qdrant_client import QdrantClient

            client = QdrantClient(**server_kwargs)
            qdrant = Qdrant(embeddings=self.embedding, client=client, **qdrant_kwargs)

        return qdrant

    def search_documents(self) -> list[Data]:
        vector_store = self.build_vector_store()

        if self.search_query and isinstance(self.search_query, str) and self.search_query.strip():
            # docs = vector_store.similarity_search(
            #     query=self.search_query,
            #     k=self.number_of_results,
            #     score_threshold=self.score_threshold,
            # )
            results = vector_store.similarity_search_with_score(
                query=self.search_query,
                k=self.number_of_results,
                score_threshold=self.score_threshold,
            )
            docs = [i[0] for i in results]

            data = docs_to_data(docs)
            for i, (_, score) in enumerate(results):
                data[i].data['score'] = score

            self.status = data
            return data
        return []

    def check_vector_store_exists(self) -> Message:
        if not self.collection_name:
            raise ValueError("collection是必需的")
        exists_collections = self.get_all_collections()
        if self.collection_name in exists_collections:
            message = Message(
                text=self.collection_name,
            )
        else:
            message = Message(text="")
        self.status = message
        return message
