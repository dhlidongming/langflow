import asyncio
import json

import httpx
from loguru import logger
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from langflow.custom import Component
from langflow.io import DataInput, DropdownInput, IntInput, MultilineInput, NestedDictInput, Output, DictInput, BoolInput
from langflow.schema.message import Message


class FeishuDocsReadAPIComponent(Component):
    display_name = "读取飞书文档"
    description = "使用飞书文档的 API 读取文档内容，待读取文档，需要添加文档应用:AIAgent辅助机器人"
    icon = "Globe"
    name = "FeishuDocsReadAPI"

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
    ]

    outputs = [
        Output(display_name="Message", name="message", method="get_feishu_doc_content"),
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

    async def get_feishu_doc_content(self) -> Message:
        url_parts = list(urlparse(self.url))
        path = url_parts[2]
        is_wiki = path.split("/")[1] == 'wiki'
        _doc_token = path.split("/")[-1]
        doc_token = await self.get_doc_token(_doc_token) if is_wiki else _doc_token
        headers = {'Authorization': f'Bearer {await self.get_tenant_access_token()}'}
        timeout = self.timeout
        res = await self._make_request('get',
                                       f'https://open.feishu.cn/open-apis/docs/v1/content?doc_token={doc_token}&doc_type=docx&content_type=markdown&lang=zh',
                                       headers=headers,
                                       timeout=timeout)
        try:
            content = res['data']['content']
            return Message(text=content)
        except Exception as e:
            raise ValueError(f"error_msg: {str(e)}, result_data: {res}")
