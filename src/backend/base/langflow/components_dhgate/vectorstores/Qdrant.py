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
    description = "具有搜索功能的Qdrant向量存储。⚠️默认创建的Collection平台内部全员可见，如果希望做数据隔离，请申请独立的QDrant端口"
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
        StrInput(
            name="primary_key_field",
            display_name="主键字段",
            info="用于标识数据唯一性的字段名（在metadata中）",
            value="",
            advanced=False,
        ),
        StrInput(
            name="text_key_field",
            display_name="文本字段",
            info="用于标识要作为文本内容的字段的键。",
            value="",
            advanced=False,
        ),
        DropdownInput(
            name="upsert_mode",
            display_name="数据更新模式",
            info="导入数据时的处理方式",
            options=["覆盖主键已存在数据", "跳过主键重复数据", "全部导入", "先清空再导入"],
            value="全部导入",
            advanced=False,
        ),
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
            # 获取当前 collection_name 的值，以便在切换输入类型时保留
            current_value = build_config.get('collection_name', {}).get('value', '')
            
            if field_value:
                build_config['collection_name'] = MultilineInput(
                    name="collection_name",
                    display_name="新Collection名称",
                    value=current_value  # 保留原有值
                ).to_dict()
            else:
                build_config['collection_name'] = DropdownInput(
                    name="collection_name",
                    display_name="已有Collection列表",
                    refresh_button=True,
                    options=self.get_all_collections(),
                    value=current_value if current_value in self.get_all_collections() else None  # 保留原有值（如果存在）
                ).to_dict()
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
                if self.text_key_field and self.text_key_field in _input.data:
                    _input.text_key = self.text_key_field
                documents.append(_input.to_lc_document())
            else:
                documents.append(_input)

        if not isinstance(self.embedding, Embeddings):
            msg = "Invalid embedding object"
            raise TypeError(msg)

        # 处理"先清空再导入"模式
        if documents and self.upsert_mode == "先清空再导入":
            from qdrant_client import QdrantClient
            client = QdrantClient(**server_kwargs)
            collection_name = qdrant_kwargs["collection_name"]
            
            # 检查集合是否存在
            collections = [c.name for c in client.get_collections().collections]
            if collection_name in collections:
                # 删除整个集合
                client.delete_collection(collection_name=collection_name)
                print(f"已清空 Collection: {collection_name}")
            
            # 导入新数据
            qdrant = Qdrant.from_documents(documents, embedding=self.embedding, **qdrant_kwargs, **server_kwargs)
        elif documents:
            # 如果设置了主键字段和更新模式，需要处理已有数据
            if self.primary_key_field and self.upsert_mode != "全部导入":
                documents = self._process_documents_with_upsert_mode(documents, server_kwargs, qdrant_kwargs)
            
            if documents:  # 如果还有文档需要导入
                qdrant = Qdrant.from_documents(documents, embedding=self.embedding, **qdrant_kwargs, **server_kwargs)
            else:
                # 没有文档需要导入，返回现有的向量存储
                from qdrant_client import QdrantClient
                client = QdrantClient(**server_kwargs)
                qdrant = Qdrant(embeddings=self.embedding, client=client, **qdrant_kwargs)
        else:
            from qdrant_client import QdrantClient

            client = QdrantClient(**server_kwargs)
            qdrant = Qdrant(embeddings=self.embedding, client=client, **qdrant_kwargs)

        return qdrant
    
    def _process_documents_with_upsert_mode(self, documents, server_kwargs, qdrant_kwargs):
        """根据更新模式处理文档"""
        from qdrant_client import QdrantClient
        from qdrant_client.models import Filter, FieldCondition, MatchValue
        
        client = QdrantClient(**server_kwargs)
        collection_name = qdrant_kwargs["collection_name"]
        metadata_key = qdrant_kwargs["metadata_payload_key"]
        
        # 检查集合是否存在
        collections = [c.name for c in client.get_collections().collections]
        if collection_name not in collections:
            # 集合不存在，直接返回所有文档
            return documents
        
        # 获取所有文档的主键值
        primary_key_values = []
        for doc in documents:
            if hasattr(doc, 'metadata') and self.primary_key_field in doc.metadata:
                primary_key_values.append(doc.metadata[self.primary_key_field])
        
        if not primary_key_values:
            # 没有主键值，直接返回所有文档
            return documents
        
        # 查询哪些主键已经存在
        existing_keys = set()
        for key_value in primary_key_values:
            try:
                # 使用过滤器查询是否存在该主键
                filter_condition = Filter(
                    must=[
                        FieldCondition(
                            key=f"{metadata_key}.{self.primary_key_field}",
                            match=MatchValue(value=key_value)
                        )
                    ]
                )
                results = client.scroll(
                    collection_name=collection_name,
                    scroll_filter=filter_condition,
                    limit=1
                )
                if results[0]:  # 如果找到结果
                    existing_keys.add(key_value)
                    
                    # 如果是覆盖模式，需要删除已有数据
                    if self.upsert_mode == "覆盖主键已存在数据":
                        # 删除旧数据
                        client.delete(
                            collection_name=collection_name,
                            points_selector=filter_condition
                        )
            except Exception as e:
                # 如果查询出错，记录但继续处理
                print(f"查询主键 {key_value} 时出错: {str(e)}")
                continue
        
        # 根据更新模式过滤文档
        if self.upsert_mode == "跳过主键重复数据":
            # 过滤掉已存在的文档
            filtered_docs = []
            skipped_count = 0
            for doc in documents:
                if hasattr(doc, 'metadata') and self.primary_key_field in doc.metadata:
                    if doc.metadata[self.primary_key_field] not in existing_keys:
                        filtered_docs.append(doc)
                    else:
                        skipped_count += 1
                else:
                    # 没有主键的文档始终导入
                    filtered_docs.append(doc)
            
            if skipped_count > 0:
                print(f"跳过了 {skipped_count} 条已存在的数据")
            return filtered_docs
        
        elif self.upsert_mode == "覆盖主键已存在数据":
            # 覆盖模式下，所有文档都导入（已有的已经被删除）
            return documents
        
        return documents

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
