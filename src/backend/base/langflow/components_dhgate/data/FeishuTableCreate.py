import asyncio
import json

import httpx
from loguru import logger
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from langflow.custom import Component
from langflow.io import DataInput, DropdownInput, IntInput, MultilineInput, NestedDictInput, Output, DictInput, BoolInput
from langflow.schema.message import Message
from langflow.schema import Data


class FeishuTableCreateAPIComponent(Component):
    display_name = "创建飞书多维表格数据表"
    description = "使用飞书文档的 API 在已有多维表格中创建数据表。所在的多维表格，需要添加文档应用:AIAgent辅助机器人"
    icon = "Globe"
    name = "FeishuDocsCreateAPI"

    inputs = [
        MultilineInput(
            name="url",
            display_name="多维表格URL",
            info="飞书文档URL",
        ),
        MultilineInput(
            name="table_name",
            display_name="数据表名称",
            info='''数据表名称。该字段必填。

注意：

名称中的首尾空格将会被默认去除。
数据表名称不可以包含 / \ ? * : [ ] 等特殊字符。
示例值："一个新的数据表"

数据校验规则：
长度范围：1 字符 ～ 100 字符''',
        ),
        DictInput(
            name="fields",
            display_name="数据表的初始字段。",
            info='''不填写本字段，将会创建一个仅包含索引字段的空数据表。
如果指定了本字段，将会创建一个包含初始字段的数据表、且默认第一个字段为索引字段。
索引字段仅支持以下类型：
1：多行文本
2：数字
5：日期
13：电话号码
15：超链接
20：公式
22：地理位置
数据校验规则：
长度范围：1 ～ 300

本字段key为字段名称，字符串格式。
本字段value为字段类型，int格式，可选值有：
1：文本
2：数字
3：单选
4：多选
5：日期
7：复选框
11：人员
13：电话号码
15：超链接
17：附件
18：单向关联
20：公式
21：双向关联
22：地理位置
23：群组
1001：创建时间
1002：最后更新时间
1003：创建人
1004：修改人
1005：自动编号''',
            is_list=True,
        ),
        IntInput(
            name="timeout",
            display_name="Timeout",
            value=5,
            advanced=True,
            info="The timeout to use for the request.",
        ),
    ]

    outputs = [
        Output(display_name="Data", name="Data", method="create_feishu_table"),
    ]

    async def _make_request(
            self,
            method: str,
            url: str,
            headers: dict | None = None,
            body: dict | None = None,
            timeout: int = 5,
    ):
        result = ''
        async with httpx.AsyncClient() as client:
            method = method.upper()
            if method not in {"GET", "POST", "PATCH", "PUT", "DELETE"}:
                msg = f"Unsupported method: {method}"
                raise ValueError(msg)

            if isinstance(body, str) and body:
                try:
                    body = json.loads(body)
                except Exception as e:
                    msg = f"Error decoding JSON data: {e}"
                    logger.exception(msg)
                    body = None
                    raise ValueError(msg) from e

            data = body or None

            try:
                response = await client.request(method, url, headers=headers, json=data, timeout=timeout)
                try:
                    result = response.json()
                except Exception:  # noqa: BLE001
                    logger.opt(exception=True).debug("Error decoding JSON response")
                    result = response.text
            except httpx.TimeoutException:
                result = 'timeout'
            except Exception as exc:  # noqa: BLE001
                logger.opt(exception=True).debug(f"Error making request to {url}")
                result = str(exc)
        return result

    async def get_tenant_access_token(self) -> str:
        app_id = 'cli_a792e295dec2d00e'
        app_secret = 'qUgHltCdiYvz5p6gjYoVgbmpI7WJ7d7m'
        req_body = {
            'app_id': app_id,
            'app_secret': app_secret,
        }
        res = await self._make_request('POST', 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal', body=req_body)
        try:
            return res['tenant_access_token']
        except Exception as e:
            raise ValueError(res)

    async def get_doc_token(self, token) -> str:
        headers = {'Authorization': f'Bearer {await self.get_tenant_access_token()}'}
        res = await self._make_request('get', f'https://open.feishu.cn/open-apis/wiki/v2/spaces/get_node?token={token}&obj_type=wiki', headers=headers)
        try:
            return res['data']['node']['obj_token']
        except Exception as e:
            raise ValueError(res)

    async def create_feishu_table(self) -> Data:
        url_parts = list(urlparse(self.url))
        path = url_parts[2]
        is_wiki = path.split("/")[1] == 'wiki'
        _app_token = path.split("/")[-1]
        app_token = await self.get_doc_token(_app_token) if is_wiki else _app_token
        headers = {'Authorization': f'Bearer {await self.get_tenant_access_token()}'}

        request_url = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables'

        body = {
            'table': {
                'name': self.table_name,
            }
        }
        if self.fields:
            body['table']['fields'] = [{'field_name': k, 'type': v} for k, v in self.fields.items()]

        timeout = self.timeout
        res = await self._make_request('post',
                                       request_url,
                                       headers=headers,
                                       body=body,
                                       timeout=timeout)
        try:
            if 'data' in res:
                res.pop('data')
            return Data(data=res)
        except Exception as e:
            raise ValueError(f"error_msg: {str(e)}, result_data: {res}")