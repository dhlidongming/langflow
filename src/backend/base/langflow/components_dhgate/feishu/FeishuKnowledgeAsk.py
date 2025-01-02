import asyncio
import json

import httpx
from loguru import logger
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from langflow.custom import Component
from langflow.io import DataInput, DropdownInput, IntInput, MultilineInput, NestedDictInput, Output, DictInput, BoolInput
from langflow.schema.message import Message
from langflow.schema import Data
from langflow.utils.feishu_access_token import get_user_access_token


class FeishuKnowledgeAskAPIComponent(Component):
    display_name = "飞书Aily知识问答"
    description = "使用飞书API调用Aily应用，执行数据知识问答"
    icon = "Globe"
    name = "FeishuKnowledgeAskAPI"

    inputs = [
        MultilineInput(
            name="app_id",
            display_name="AppID",
            info="""飞书智能伙伴搭建平台的AppID
示例值：spring_5862e4fea8__c""",
        ),
        IntInput(
            name="timeout",
            display_name="Timeout",
            value=20,
            advanced=True,
            info="The timeout to use for the request.",
        ),
        MultilineInput(
            name="query",
            display_name="Query",
            info="""消息内容

示例值："推荐一部电影"

数据校验规则：
长度范围：1 字符 ～ 65535 字符""",
        ),
    ]

    outputs = [
        Output(display_name="Data", name="Data", method="knowledge_ask"),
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
                    result = [i for i in response.text.split('\n') if i != '']
                    result = result[-1][6:]  # startswith 'data: '
                    print(f"{result=}")
                    result = json.loads(result)
                except Exception:  # noqa: BLE001
                    logger.opt(exception=True).error("Error decoding JSON response")
                    result = response.text
            except httpx.TimeoutException:
                result = 'timeout'
            except Exception as exc:  # noqa: BLE001
                logger.opt(exception=True).debug(f"Error making request to {url}")
                result = str(exc)
        return result

    async def knowledge_ask(self) -> Data:
        app_id = self.app_id
        query = self.query

        headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}

        request_url = f'https://open.feishu.cn/open-apis/aily/v1/apps/{app_id}/knowledges/ask'

        body = {
            "message": {
                "content": query
            }
        }

        timeout = self.timeout
        res = await self._make_request('post',
                                       request_url,
                                       headers=headers,
                                       body=body,
                                       timeout=timeout)
        try:
            return Data(data=res)
        except Exception as e:
            raise ValueError(f"error_msg: {str(e)}, result_data: {res}")