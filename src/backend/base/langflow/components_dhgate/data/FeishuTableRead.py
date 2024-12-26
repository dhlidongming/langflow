import asyncio
import json

import httpx
from loguru import logger
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from langflow.custom import Component
from langflow.io import DataInput, DropdownInput, IntInput, MultilineInput, NestedDictInput, Output, DictInput, \
    BoolInput, MessageTextInput
from langflow.schema.message import Message
from langflow.schema import Data


class FeishuTableReadAPIComponent(Component):
    display_name = "读取飞书多维表格"
    description = "使用飞书文档的 API 读取多维表格内容。待读取文档，需要添加文档应用:AIAgent辅助机器人"
    icon = "Globe"
    name = "FeishuTableReadAPI"

    inputs = [
        MultilineInput(
            name="url",
            display_name="飞书文档URL",
            info="飞书文档URL",
        ),
        IntInput(
            name="timeout",
            display_name="Timeout",
            value=5,
            advanced=True,
            info="The timeout to use for the request.",
        ),
        MultilineInput(
            name="filter",
            display_name="筛选参数",
            advanced=True,
            info="""用于指定本次查询的筛选条件

注意：

1.不支持对“人员”以及“关联字段”的属性进行过滤筛选，如人员的 OpenID。

2.指定筛选条件时，参数长度不超过2000个字符。

详细请参考筛选条件支持的公式

示例值：\"AND(CurrentValue.[身高]>180, CurrentValue.[体重]>150)\"""",
        ),
        MultilineInput(
            name="sort",
            display_name="排序参数",
            advanced=True,
            info="""用于指定本次查询返回结果的顺序

注意：

1.不支持对带“公式”和“关联字段”的表的使用。

2.指定排序条件时，参数长度不超过1000字符。

3.当存在多个排序条件时，数据将根据条件顺序逐层排序

示例值：\"["字段1 DESC","字段2 ASC"]\"""",
        ),
        MessageTextInput(
            name="field_names",
            display_name="字段名称",
            advanced=True,
            info="""用于指定本次查询返回记录中包含的字段

示例值：\"["字段1","字段2"]\"""",
            is_list=True
        ),
        BoolInput(
            name="text_field_as_array",
            display_name="多行文本返回格式",
            advanced=True,
            info="""控制多行文本字段数据的返回格式，true 表示以数组形式返回。

注意：

1.多行文本中如果有超链接部分，则会返回链接的 URL。

2.目前可以返回多行文本中 URL 类型为多维表格链接、飞书 doc、飞书 sheet的URL类型以及@人员的数据结构。

示例值：true""",
            value=False,
        ),
        MultilineInput(
            name="user_id_type",
            display_name="用户 ID 类型",
            advanced=True,
            info="""示例值："open_id"

可选值有：

open_id：标识一个用户在某个应用中的身份。同一个用户在不同应用中的 Open ID 不同。了解更多：如何获取 Open ID
union_id：标识一个用户在某个应用开发商下的身份。同一用户在同一开发商下的应用中的 Union ID 是相同的，在不同开发商下的应用中的 Union ID 是不同的。通过 Union ID，应用开发商可以把同个用户在多个应用中的身份关联起来。了解更多：如何获取 Union ID？
user_id：标识一个用户在某个租户内的身份。同一个用户在租户 A 和租户 B 内的 User ID 是不同的。在同一个租户内，一个用户的 User ID 在所有应用（包括商店应用）中都保持一致。User ID 主要用于在不同的应用间打通用户数据。了解更多：如何获取 User ID？
默认值：open_id""",
        ),
        BoolInput(
            name="display_formula_ref",
            display_name="显示格式",
            advanced=True,
            info="""默认值为false，返回当前字段的默认类型和结果；当该参数的值为true时，公式 和 查找引用 类型的字段，将会以 被引用字段 的格式返回

示例值：true""",
            value=False,
        ),
        BoolInput(
            name="automatic_fields",
            display_name="是否自动计算",
            advanced=True,
            info="""控制是否返回自动计算的字段，例如 created_by/created_time/last_modified_by/last_modified_time，true 表示返回

示例值：true""",
            value=True,
        ),
        IntInput(
            name="page_size",
            display_name="分页大小",
            value=20,
            advanced=True,
            info="""示例值：10

默认值：20

数据校验规则：
最大值：500""",
        ),
        BoolInput(
            name="is_paginated",
            display_name="是否翻页",
            info="如果为True，则会自动处理分页结果并返回所有数据，否则会只返回第一页结果",
            value=False,
        ),
    ]

    outputs = [
        Output(display_name="Data", name="data", method="get_feishu_table_content"),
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
        res = await self._make_request('POST', 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',
                                       body=req_body)
        try:
            return res['tenant_access_token']
        except Exception as e:
            raise ValueError(res)

    async def get_doc_token(self, token) -> str:
        headers = {'Authorization': f'Bearer {await self.get_tenant_access_token()}'}
        res = await self._make_request('get',
                                       f'https://open.feishu.cn/open-apis/wiki/v2/spaces/get_node?token={token}&obj_type=wiki',
                                       headers=headers)
        try:
            return res['data']['node']['obj_token']
        except Exception as e:
            raise ValueError(res)

    def add_query_params(self, url: str, params: dict) -> str:
        url_parts = list(urlparse(url))
        query = dict(parse_qsl(url_parts[4]))
        query.update(params)
        url_parts[4] = urlencode(query)
        return urlunparse(url_parts)

    async def get_feishu_table_content(self) -> Data:
        url_parts = list(urlparse(self.url))
        path = url_parts[2]
        is_wiki = path.split("/")[1] == 'wiki'
        _app_token = path.split("/")[-1]
        query_dict = {k: v for k, v in parse_qsl(url_parts[4])}
        table_id = query_dict.get('table', '')
        view_id = query_dict.get('view', None)
        app_token = await self.get_doc_token(_app_token) if is_wiki else _app_token
        headers = {'Authorization': f'Bearer {await self.get_tenant_access_token()}'}
        timeout = self.timeout

        request_url = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records'
        if view_id is not None:
            request_url = self.add_query_params(request_url, {'view_id': view_id})

        params = {
            'text_field_as_array': self.text_field_as_array,
            'display_formula_ref': self.display_formula_ref,
            'automatic_fields': self.automatic_fields,
            "page_size": self.page_size,
        }
        if self.filter:
            params['filter'] = self.filter
        if self.sort:
            params['sort'] = self.sort
        if self.field_names:
            field_names = [i for i in self.field_names if i != '']
            if len(field_names) > 0:
                params['field_names'] = json.dumps(self.field_names)
        if self.user_id_type:
            params['user_id_type'] = self.user_id_type
        request_url = self.add_query_params(request_url, params)

        result_list = []

        page_token = None
        first = True
        while first or page_token is not None:
            first = False
            if page_token is not None:
                request_url = self.add_query_params(request_url, {'page_token': page_token})

            res = await self._make_request('get',
                                           request_url,
                                           headers=headers,
                                           timeout=timeout)
            try:
                content = res['data']['items']
                page_token = res['data'].get('page_token', None)
                result_list += [Data(data=line['fields']) for line in content]
            except Exception as e:
                raise ValueError(f"error_msg: {str(e)}, result_data: {res}")

            if not self.is_paginated:
                break
        return result_list
