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


class FeishuTableWriteAPIComponent(Component):
    display_name = "写入飞书多维表格"
    description = "使用飞书文档的 API 写入多维表格内容。写入的文档，需要添加文档应用:AIAgent辅助机器人"
    icon = "Globe"
    name = "FeishuTableWriteAPI"

    inputs = [
        MultilineInput(
            name="url",
            display_name="飞书文档URL",
            info="飞书文档URL",
        ),
        DataInput(
            name="input_data",
            display_name="写入数据",
            info="需要写入飞书文档的数据。",
        ),
        IntInput(
            name="timeout",
            display_name="Timeout",
            value=5,
            advanced=True,
            info="The timeout to use for the request.",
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
        MultilineInput(
            name="client_token",
            display_name="写入客户端token",
            advanced=True,
            info="""格式为标准的 uuidv4，操作的唯一标识，用于幂等的进行更新操作。此值为空表示将发起一次新的请求，此值非空表示幂等的进行更新操作。

示例值：\"fe599b60-450f-46ff-b2ef-9f6675625b97\"""",
        ),
        BoolInput(
            name="ignore_consistency_check",
            display_name="忽略一致性检查",
            advanced=True,
            info="""是否忽略一致性读写检查，默认为 false，即在进行读写操作时，系统将确保读取到的数据和写入的数据是一致的。可选值：

true：忽略读写一致性检查，提高性能，但可能会导致某些节点的数据不同步，出现暂时不一致
false：开启读写一致性检查，确保数据在读写过程中一致
示例值：true""",
            value=False,
        ),

    ]

    outputs = [
        Output(display_name="Data", name="data", method="insert_feishu_table_records"),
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

    def process_input_data(self):
        _input_data = self.input_data
        if isinstance(_input_data, Data):
            return [{'fields': _input_data.data}]
        elif isinstance(_input_data, list):
            if len(_input_data) > 0 and isinstance(_input_data[0], Data):
                return [{'fields': item.data} for item in _input_data]
        raise ValueError(f'不支持的写入数据格式: {type(_input_data)}')

    async def insert_feishu_table_records(self) -> Data:
        url_parts = list(urlparse(self.url))
        path = url_parts[2]
        is_wiki = path.split("/")[1] == 'wiki'
        _app_token = path.split("/")[-1]
        query_dict = {k: v for k, v in parse_qsl(url_parts[4])}
        table_id = query_dict.get('table', '')
        app_token = await self.get_doc_token(_app_token) if is_wiki else _app_token
        headers = {'Authorization': f'Bearer {await self.get_tenant_access_token()}'}
        timeout = self.timeout

        request_url = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/batch_create'

        params = {
            'ignore_consistency_check': self.ignore_consistency_check,
        }
        if self.user_id_type:
            params['user_id_type'] = self.user_id_type
        if self.client_token:
            params['client_token'] = self.client_token
        request_url = self.add_query_params(request_url, params)

        body = {"records": self.process_input_data()}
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
