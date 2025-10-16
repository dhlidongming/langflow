from typing import Any, List

import httpx

from langflow.base.vectorstores.model import LCVectorStoreComponent
from langflow.helpers.data import docs_to_data
from langflow.io import (
    DataInput,
    DropdownInput,
    FloatInput,
    IntInput,
    MessageTextInput,
    MultilineInput,
    SecretStrInput,
    StrInput,
    BoolInput,
)
from langflow.io import Output
from langflow.schema import Data
from langflow.schema.message import Message
from langflow.schema.dotdict import dotdict
import requests
from langchain.schema import Document
from typing_extensions import override
from langflow.template.utils import update_template_values


class RAGFlowRetrieverComponent(LCVectorStoreComponent):
    """RAGFlow检索组件 - 通过HTTP API调用RAGFlow进行文档检索"""

    display_name = "RAGFlow检索器"
    description = "调用RAGFlow API进行文档检索，需要先在RAGFlow平台创建知识库"
    documentation = "https://ragflow.io/docs/dev/http_api_reference#retrieve-chunks"
    icon = "database"

    inputs = [
        StrInput(
            name="api_base_url",
            display_name="API Base URL",
            value="http://ragflow-qa.dhgateinternal.com",
            info="RAGFlow服务器地址",
        ),
        SecretStrInput(
            name="api_key",
            display_name="API Key",
            info="RAGFlow API密钥",
            required=True,
        ),
        MultilineInput(
            name="dataset_ids",
            display_name="选择知识库",
            info="从列表中选择知识库",
            refresh_button=True,
        ),
        MultilineInput(
            name="document_ids",
            display_name="文档ID列表",
            info="要搜索的文档ID列表，每行一个ID（可选）",
            required=False,
        ),
        MessageTextInput(
            name="search_query",
            display_name="检索查询",
            info="要搜索的问题或关键词",
        ),
        IntInput(
            name="page",
            display_name="页码",
            value=1,
            info="指定显示的页码",
            advanced=True,
        ),
        IntInput(
            name="page_size",
            display_name="每页结果数",
            value=30,
            info="每页返回的最大chunk数量",
            advanced=True,
        ),
        FloatInput(
            name="similarity_threshold",
            display_name="相似度阈值",
            value=0.1,
            info="最小相似度分数阈值",
        ),
        FloatInput(
            name="vector_similarity_weight",
            display_name="向量相似度权重",
            value=0.9,
            info="向量余弦相似度的权重",
            advanced=True,
        ),
        IntInput(
            name="top_k",
            display_name="Top K",
            value=1024,
            info="参与向量余弦计算的chunk数量",
            advanced=True,
        ),
        BoolInput(
            name="keyword",
            display_name="启用关键词匹配",
            value=True,
            info="是否启用基于关键词的匹配",
            advanced=True,
        ),
        BoolInput(
            name="highlight",
            display_name="启用高亮",
            value=False,
            info="是否高亮匹配的关键词",
            advanced=True,
        ),
    ]

    outputs = [
        Output(
            display_name="检索结果",
            name="search_results",
            method="search_documents",
        ),
        Output(
            display_name="检索结果字符串",
            name="search_results_message",
            method="search_documents_message",
        ),
    ]

    @override
    def update_build_config(self, build_config: dotdict, field_value: Any, field_name: str | None = None):
        """动态更新配置，将dataset_ids转换为下拉选择器，并保留当前选中的值"""
        if field_name == 'dataset_ids':
            # 保存当前选中的值
            current_value = build_config['dataset_ids'].get('value')

            # 获取最新的数据集列表
            datasets = self.get_all_datasets()

            # 更新为下拉选择器
            build_config['dataset_ids'] = DropdownInput(
                name="dataset_ids",
                display_name="选择数据集",
                info="从列表中选择一个或多个数据集",
                options=datasets,
                refresh_button=True,
            ).to_dict()

            # 如果当前有选中的值，确保保留它
            if current_value:
                build_config['dataset_ids']['value'] = current_value
                # 如果当前值不在新选项中，将其添加到选项列表中
                # 这样用户可以看到之前选中的值，即使数据集可能已被删除
                if current_value not in datasets:
                    build_config['dataset_ids']['options'] = [current_value] + datasets

        return build_config

    async def update_frontend_node(self, new_frontend_node: dict, current_frontend_node: dict):
        """保留动态字段的值和连接信息，确保更新后连线不会断开。

        This function is called after the code validation is done.
        It preserves the values and connections of dynamically generated fields.
        """
        frontend_node = await super().update_frontend_node(new_frontend_node, current_frontend_node)

        # 更新 dataset_ids 的 options 列表
        new_template = frontend_node.get("template", {})
        old_template = current_frontend_node.get("template", {})

        if "dataset_ids" in new_template:
            # 获取最新的数据集列表
            datasets = self.get_all_datasets()
            new_template["dataset_ids"]["options"] = datasets

            # 获取旧的选中值
            old_value = old_template.get("dataset_ids", {}).get("value")

            # 如果旧值存在但不在新的 options 中，将其添加到列表开头
            # 这样即使数据集被删除了，用户仍然可以看到之前的选择
            if old_value and old_value not in datasets:
                new_template["dataset_ids"]["options"] = [old_value] + datasets

        # 调用 update_template_values 保留旧字段的值和连接信息
        # 这确保了在组件更新后仍然保留其值和连线
        # 特别是保留 document_ids 和其他用户输入的值
        update_template_values(
            new_template=frontend_node["template"],
            previous_template=current_frontend_node["template"]
        )

        return frontend_node

    def get_all_datasets(self) -> List[str]:
        """
        获取所有可用的数据集列表

        Returns:
            List[str]: 数据集列表，格式为 "数据集名称 [ID]"
        """
        if not self.api_key or not self.api_base_url:
            return []

        api_url = f"{self.api_base_url.rstrip('/')}/api/v1/datasets"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }

        try:
            response = requests.get(
                api_url,
                headers=headers,
                params={"page": 1, "page_size": 1000},
                timeout=10,
            )
            response.raise_for_status()
            result = response.json()

            if result.get("code") == 0:
                datasets = result.get("data", [])
                # 返回格式: "数据集名称 [ID]"
                return [f"{ds.get('name', 'Unknown')} [{ds.get('id', '')}]"
                        for ds in datasets if ds.get('id')]
            else:
                return []

        except Exception:
            return []

    def _extract_dataset_id(self, dataset_str: str) -> str:
        """
        从 "数据集名称 [ID]" 格式中提取ID

        Args:
            dataset_str: 数据集字符串，格式为 "数据集名称 [ID]"

        Returns:
            str: 提取的数据集ID
        """
        if not dataset_str:
            return ""

        # 提取方括号中的ID
        if '[' in dataset_str and ']' in dataset_str:
            start = dataset_str.rfind('[')
            end = dataset_str.rfind(']')
            if start < end:
                return dataset_str[start + 1:end].strip()

        # 如果格式不对，返回原字符串（可能直接就是ID）
        return dataset_str.strip()

    def _parse_dataset_ids(self, datasets_input: str) -> List[str]:
        """
        解析数据集输入，提取所有ID

        Args:
            datasets_input: 数据集输入字符串

        Returns:
            List[str]: 数据集ID列表
        """
        if not datasets_input or not datasets_input.strip():
            return []

        # 支持逗号分隔和换行分隔
        dataset_strs = datasets_input.replace(',', '\n').strip().split('\n')
        dataset_ids = []

        for ds_str in dataset_strs:
            if ds_str.strip():
                dataset_id = self._extract_dataset_id(ds_str.strip())
                if dataset_id:
                    dataset_ids.append(dataset_id)

        return dataset_ids

    def _parse_ids(self, ids_text: str) -> List[str]:
        """解析多行ID文本为列表"""
        if not ids_text or not ids_text.strip():
            return []
        # 支持逗号分隔和换行分隔
        ids = ids_text.replace(',', '\n').strip().split('\n')
        return [id.strip() for id in ids if id.strip()]

    async def search_documents(self) -> List[Data]:
        """执行RAGFlow检索"""

        # 验证必需参数
        if not self.api_key:
            raise ValueError("API Key是必需的")

        if not self.search_query or not self.search_query.strip():
            return []

        # 解析数据集ID（从 "名称 [ID]" 格式中提取ID）
        dataset_ids = self._parse_dataset_ids(self.dataset_ids) if self.dataset_ids else []

        # 解析文档ID
        document_ids = self._parse_ids(self.document_ids) if self.document_ids else []

        if not dataset_ids and not document_ids:
            raise ValueError("必须至少选择一个数据集或提供文档ID")

        # 构建API URL
        api_url = f"{self.api_base_url.rstrip('/')}/api/v1/retrieval"

        # 构建请求体
        request_body = {
            "question": self.search_query.strip(),
            "page": self.page,
            "page_size": self.page_size,
            "similarity_threshold": self.similarity_threshold,
            "vector_similarity_weight": self.vector_similarity_weight,
            "top_k": self.top_k,
            "keyword": self.keyword,
            "highlight": self.highlight,
        }

        # 添加可选参数
        if dataset_ids:
            request_body["dataset_ids"] = dataset_ids
        if document_ids:
            request_body["document_ids"] = document_ids

        # 发送请求
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        try:
            async with httpx.AsyncClient(verify=False) as client:
                response = await client.post(
                    api_url,
                    headers=headers,
                    json=request_body,
                    timeout=30
                )
                response.raise_for_status()
                result = response.json()

                # 检查响应状态
                if result.get("code") != 0:
                    error_msg = result.get("message", "Unknown error")
                    raise ValueError(f"RAGFlow API错误: {error_msg}")

                # 解析结果
                chunks = result.get("data", {}).get("chunks", [])

                # 转换为Data对象
                data_list = []
                for chunk in chunks:
                    # 创建Document对象
                    doc = Document(
                        page_content=chunk.get("content", ""),
                        metadata={
                            "chunk_id": chunk.get("id", ""),
                            "document_id": chunk.get("document_id", ""),
                            "document_name": chunk.get("docnm_kwd", ""),
                            "dataset_id": chunk.get("kb_id", ""),
                            "similarity": chunk.get("similarity", 0.0),
                            "vector_similarity": chunk.get("vector_similarity", 0.0),
                            "term_similarity": chunk.get("term_similarity", 0.0),
                            "image_id": chunk.get("image_id", ""),
                            "important_keywords": chunk.get("important_keywords", ""),
                        }
                    )

                    # 如果启用了高亮，添加高亮内容
                    if self.highlight and "highlight" in chunk:
                        doc.metadata["highlight"] = chunk["highlight"]

                    data_list.append(Data.from_document(doc))

                # 设置状态消息
                self.status = data_list

                return data_list

        except requests.exceptions.RequestException as e:
            raise ValueError(f"HTTP请求失败: {str(e)}")
        except Exception as e:
            raise ValueError(f"检索过程中发生错误: {str(e)}")

    async def search_documents_message(self) -> Message:
        """执行RAGFlow检索"""

        # 验证必需参数
        data_list = await self.search_documents()
        total_message = Message(text='\n\n'.join([i.data['text'] for i in data_list]))

        # 设置状态消息
        self.status = total_message

        return total_message