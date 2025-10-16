import json

import httpx
from loguru import logger
from urllib.parse import urlparse, parse_qs

from langflow.custom import Component
from langflow.io import MultilineInput, IntInput, Output, DataInput
from langflow.schema import Data
from langflow.utils.feishu_access_token import get_user_access_token


class FeishuTableRecordUpdateAPIComponent(Component):
    """飞书多维表格记录更新组件"""

    display_name = "更新飞书多维表格记录"
    description = "使用飞书文档的 API 更新多维表格中的记录。该接口用于更新数据表中的一条记录。"
    icon = "Globe"
    name = "FeishuTableRecordUpdateAPI"

    inputs = [
        MultilineInput(
            name="url",
            display_name="多维表格URL",
            info='''飞书多维表格的URL，需包含table参数。
示例：https://xxx.feishu.cn/base/xxx?table=tblxxx&view=vewxxx
系统会自动从URL中提取app_token和table_id''',
        ),
        MultilineInput(
            name="record_id",
            display_name="记录ID",
            info='''一条记录的唯一标识 ID。
可通过【列出记录】或【新增记录】接口获取。
示例值："recqwIwhc6"''',
        ),
        DataInput(
            name="fields_data",
            display_name="记录字段数据",
            info='''记录的字段数据，使用Data对象传入。
Data对象中的数据将作为字段更新的内容。

字段值的格式需要与字段类型匹配：
- 文本字段: "字段名": "文本内容"
- 数字字段: "字段名": 123
- 单选字段: "字段名": "选项名"
- 多选字段: "字段名": ["选项1", "选项2"]
- 日期字段: "字段名": 1674206443000 (时间戳)
- 复选框: "字段名": true/false
- 人员字段: "字段名": [{"id": "ou_xxx"}]
- 超链接: "字段名": {"link": "https://example.com", "text": "链接文本"}

注意：
- 更新记录时只需要填写需要更新的字段
- 未填写的字段将保持原值不变
- 可以直接连接读取组件的输出''',
            is_list=False,
        ),
        IntInput(
            name="timeout",
            display_name="超时时间",
            value=5,
            advanced=True,
            info="请求的超时时间，单位为秒",
        ),
    ]

    outputs = [
        Output(display_name="Data", name="data", method="update_feishu_record"),
    ]

    async def _make_request(
            self,
            method: str,
            url: str,
            headers: dict | None = None,
            body: dict | None = None,
            timeout: int = 5,
    ) -> dict | str:
        """发送HTTP请求

        Args:
            method: HTTP方法
            url: 请求URL
            headers: 请求头
            body: 请求体
            timeout: 超时时间

        Returns:
            响应数据
        """
        result = ''
        async with httpx.AsyncClient() as client:
            method = method.upper()
            if method not in {"GET", "POST", "PATCH", "PUT", "DELETE"}:
                msg = f"不支持的HTTP方法: {method}"
                raise ValueError(msg)

            if isinstance(body, str) and body:
                try:
                    body = json.loads(body)
                except Exception as e:
                    msg = f"JSON数据解析错误: {e}"
                    logger.exception(msg)
                    body = None
                    raise ValueError(msg) from e

            data = body or None

            try:
                response = await client.request(method, url, headers=headers, json=data, timeout=timeout)
                try:
                    result = response.json()
                except Exception:  # noqa: BLE001
                    logger.opt(exception=True).debug("JSON响应解析错误")
                    result = response.text
            except httpx.TimeoutException:
                result = 'timeout'
            except Exception as exc:  # noqa: BLE001
                logger.opt(exception=True).debug(f"请求 {url} 时发生错误")
                result = str(exc)
        return result

    async def get_doc_token(self, token: str) -> str:
        """从wiki token获取doc token

        Args:
            token: wiki token

        Returns:
            doc token
        """
        headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}
        res = await self._make_request(
            'get',
            f'https://open.feishu.cn/open-apis/wiki/v2/spaces/get_node?token={token}&obj_type=wiki',
            headers=headers
        )
        try:
            return res['data']['node']['obj_token']
        except Exception as e:
            raise ValueError(f"获取doc token失败: {res}")

    def extract_table_id_from_url(self, url: str) -> str:
        """从URL中提取table_id

        Args:
            url: 飞书多维表格URL

        Returns:
            table_id
        """
        parsed_url = urlparse(url)
        query_params = parse_qs(parsed_url.query)

        # 从query参数中获取table参数
        table_id = query_params.get('table', [None])[0]

        if not table_id:
            raise ValueError(f"无法从URL中提取table_id，请确保URL包含table参数。URL: {url}")

        return table_id

    async def update_feishu_record(self) -> Data:
        """更新飞书多维表格记录

        Returns:
            包含更新结果的Data对象
        """
        # 解析URL获取app_token和table_id
        url_parts = list(urlparse(self.url))
        path = url_parts[2]
        is_wiki = path.split("/")[1] == 'wiki'
        _app_token = path.split("/")[-1].split("?")[0]  # 移除可能的query参数
        app_token = await self.get_doc_token(_app_token) if is_wiki else _app_token

        # 从URL中提取table_id
        table_id = self.extract_table_id_from_url(self.url)

        # 从Data对象中提取字段数据
        if isinstance(self.fields_data, Data):
            fields = self.fields_data.data
        else:
            raise ValueError("fields_data必须是Data类型")

        # 设置请求头
        headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}

        # 构建请求URL
        request_url = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/{self.record_id}'

        # 构建请求体
        body = {
            'fields': fields
        }

        # 发送PUT请求更新记录
        res = await self._make_request(
            'put',
            request_url,
            headers=headers,
            body=body,
            timeout=self.timeout
        )

        try:
            return Data(data=res)
        except Exception as e:
            raise ValueError(f"更新记录失败 - 错误信息: {str(e)}, 返回数据: {res}")