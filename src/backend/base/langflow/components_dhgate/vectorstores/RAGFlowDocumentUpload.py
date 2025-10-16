from typing import Any, List
import httpx
import tempfile
import os
from pathlib import Path

from langflow.base.vectorstores.model import LCVectorStoreComponent
from langflow.io import (
    MessageTextInput,
    MultilineInput,
    SecretStrInput,
    StrInput,
    DropdownInput,
    Output,
)
from langflow.schema import Data
from langflow.schema.message import Message
from langflow.schema.dotdict import dotdict
from typing_extensions import override
from langflow.template.utils import update_template_values
import requests


class RAGFlowDocumentUploadComponent(LCVectorStoreComponent):
    """RAGFlow文档上传组件 - 通过HTTP API上传文档内容到RAGFlow知识库"""

    display_name = "RAGFlow文档上传器"
    description = "上传文档内容（字符串格式）到RAGFlow知识库"
    documentation = "https://ragflow.io/docs/dev/http_api_reference#upload-documents"
    icon = "upload"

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
            name="dataset_id",
            display_name="选择知识库",
            info="从列表中选择要上传到的知识库",
            refresh_button=True,
        ),
        MessageTextInput(
            name="file_name",
            display_name="文件名",
            info="上传的文件名（可选扩展名，默认添加.txt）",
            required=True,
        ),
        MessageTextInput(
            name="file_content",
            display_name="文件内容",
            info="要上传的文件内容（字符串格式）",
            required=True,
        ),
    ]

    outputs = [
        Output(
            display_name="上传结果",
            name="upload_result",
            method="upload_document",
        ),
    ]

    @override
    def update_build_config(self, build_config: dotdict, field_value: Any, field_name: str | None = None):
        """动态更新配置，将dataset_id转换为下拉选择器"""
        if field_name == 'dataset_id':
            # 保存当前选中的值
            current_value = build_config['dataset_id'].get('value')

            # 获取最新的数据集列表
            datasets = self.get_all_datasets()

            # 更新为下拉选择器
            build_config['dataset_id'] = DropdownInput(
                name="dataset_id",
                display_name="选择知识库",
                info="从列表中选择要上传到的知识库",
                options=datasets,
                refresh_button=True,
            ).to_dict()

            # 如果当前有选中的值，确保保留它
            if current_value:
                build_config['dataset_id']['value'] = current_value
                if current_value not in datasets:
                    build_config['dataset_id']['options'] = [current_value] + datasets

        return build_config

    async def update_frontend_node(self, new_frontend_node: dict, current_frontend_node: dict):
        """保留动态字段的值和连接信息"""
        frontend_node = await super().update_frontend_node(new_frontend_node, current_frontend_node)

        # 更新 dataset_id 的 options 列表
        new_template = frontend_node.get("template", {})
        old_template = current_frontend_node.get("template", {})

        if "dataset_id" in new_template:
            # 获取最新的数据集列表
            datasets = self.get_all_datasets()
            new_template["dataset_id"]["options"] = datasets

            # 获取旧的选中值
            old_value = old_template.get("dataset_id", {}).get("value")

            # 如果旧值存在但不在新的 options 中，将其添加到列表开头
            if old_value and old_value not in datasets:
                new_template["dataset_id"]["options"] = [old_value] + datasets

        # 保留旧字段的值和连接信息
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

    def _normalize_file_name(self, file_name: str) -> str:
        """
        规范化文件名，如果没有扩展名则自动添加.txt

        Args:
            file_name: 原始文件名

        Returns:
            str: 规范化后的文件名
        """
        if not file_name:
            return "document.txt"

        # 去除首尾空格
        file_name = file_name.strip()

        # 检查是否有扩展名
        path = Path(file_name)
        if not path.suffix:
            # 没有扩展名，添加.txt
            file_name = f"{file_name}.txt"

        return file_name

    async def upload_document(self) -> Message:
        """
        上传文档到RAGFlow知识库并自动触发解析

        Returns:
            Message: 上传和解析结果
        """
        # 验证必需参数
        if not self.api_key:
            raise ValueError("API Key是必需的")

        if not self.dataset_id or not self.dataset_id.strip():
            raise ValueError("必须选择一个知识库")

        if not self.file_name or not self.file_name.strip():
            raise ValueError("文件名不能为空")

        if not self.file_content or not self.file_content.strip():
            raise ValueError("文件内容不能为空")

        # 提取数据集ID
        dataset_id = self._extract_dataset_id(self.dataset_id)

        if not dataset_id:
            raise ValueError("无效的知识库ID")

        # 规范化文件名（自动添加.txt扩展名如果需要）
        normalized_file_name = self._normalize_file_name(self.file_name)

        # 构建API URL
        api_url = f"{self.api_base_url.rstrip('/')}/api/v1/datasets/{dataset_id}/documents"

        # 创建临时文件
        temp_file = None
        document_id = None

        try:
            # 创建临时文件并写入内容
            file_suffix = Path(normalized_file_name).suffix or '.txt'

            with tempfile.NamedTemporaryFile(
                    mode='w',
                    suffix=file_suffix,
                    delete=False,
                    encoding='utf-8'
            ) as tf:
                tf.write(self.file_content)
                temp_file = tf.name

            # 准备上传文件
            headers = {
                "Authorization": f"Bearer {self.api_key}",
            }

            # 步骤1: 上传文档
            async with httpx.AsyncClient(verify=False) as client:
                with open(temp_file, 'rb') as f:
                    files = {
                        'file': (normalized_file_name, f, 'application/octet-stream')
                    }

                    response = await client.post(
                        api_url,
                        headers=headers,
                        files=files,
                        timeout=60
                    )
                    response.raise_for_status()
                    result = response.json()

                    # 检查响应状态
                    if result.get("code") != 0:
                        error_msg = result.get("message", "Unknown error")
                        raise ValueError(f"RAGFlow API错误: {error_msg}")

                    # 解析结果，获取document_id
                    documents = result.get("data", [])

                    if not documents or len(documents) == 0:
                        raise ValueError("文档上传失败，未返回文档信息")

                    document_id = documents[0].get("id", "")

                    if not document_id:
                        raise ValueError("文档上传成功但未获取到文档ID")

                # 步骤2: 触发文档解析
                parse_url = f"{self.api_base_url.rstrip('/')}/api/v1/datasets/{dataset_id}/chunks"
                parse_payload = {
                    "document_ids": [document_id]
                }

                parse_response = await client.post(
                    parse_url,
                    headers=headers,
                    json=parse_payload,
                    timeout=60
                )
                parse_response.raise_for_status()
                parse_result = parse_response.json()

                # 检查解析请求状态
                if parse_result.get("code") != 0:
                    error_msg = parse_result.get("message", "Unknown error")
                    # 解析失败不抛出异常，只是记录警告
                    raise ValueError(f"文档 {document_id} 解析触发失败: {error_msg}")
                else:
                    # 上传和解析都成功
                    result_message = Message(
                        text=f"{document_id}"
                    )

                self.status = result_message
                return result_message

        except httpx.HTTPError as e:
            raise ValueError(f"HTTP请求失败: {str(e)}")
        except Exception as e:
            raise ValueError(f"上传过程中发生错误: {str(e)}")
        finally:
            # 清理临时文件
            if temp_file and os.path.exists(temp_file):
                try:
                    os.unlink(temp_file)
                except Exception:
                    pass
