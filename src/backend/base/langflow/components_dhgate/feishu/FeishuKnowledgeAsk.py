import asyncio
import json
import re
import inspect

import httpx
from loguru import logger
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from langflow.custom import Component
from langflow.io import DataInput, DropdownInput, IntInput, MultilineInput, NestedDictInput, Output, DictInput, \
    BoolInput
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
        MultilineInput(
            name="skill_id",
            display_name="技能ID",
            info="""飞书智能伙伴搭建平台的技能ID
示例值：skill_d6f9c3d2670c""",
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
            is_SSE: bool = False,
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
                    if is_SSE:
                        result = [i for i in response.text.split('\n') if i != '']
                        result = result[-1][6:]  # startswith 'data: '
                        result = json.loads(result)
                    else:
                        result = response.json()
                except Exception:  # noqa: BLE001
                    logger.opt(exception=True).error("Error decoding JSON response")
                    result = response.text
            except httpx.TimeoutException:
                result = 'timeout'
            except Exception as exc:  # noqa: BLE001
                logger.opt(exception=True).debug(f"Error making request to {url}")
                result = str(exc)
        return result

    async def get_file(self, file_id):
        headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}
        res = await self._make_request('GET', f'https://open.feishu.cn/open-apis/aily/v1/files/{file_id}',
                                       headers=headers)
        if isinstance(res, dict) and 'code' in res and res['code'] == 0:
            return res['data']['file']['preview_url']['url']
        return file_id

    async def extract_and_replace_image_urls(self, markdown_text, process_function):
        # 定义正则表达式匹配Markdown图像格式
        image_pattern = r'(!\[.*?\]\()(.*?)(\))'
        matches = list(re.finditer(image_pattern, markdown_text))
        processed_urls = []
        for match in matches:
            original_url = match.group(2)
            processed_url = process_function(original_url)
            if inspect.iscoroutinefunction(process_function):
                processed_url = await processed_url
            processed_urls.append(processed_url)

        new_markdown_text = markdown_text
        for match, processed_url in zip(matches, processed_urls):
            original_url = match.group(2)
            new_markdown_text = new_markdown_text.replace(original_url, processed_url)

        return new_markdown_text

    async def knowledge_ask(self) -> Data:
        app_id = self.app_id
        query = self.query

        headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}

        if self.skill_id and self.skill_id != "":
            request_url = f'https://open.feishu.cn/open-apis/aily/v1/apps/{app_id}/skills/{self.skill_id}/start'

            body = {
                "global_variable": {
                    "query": query
                }
            }

            timeout = self.timeout
            res = await self._make_request('post',
                                           request_url,
                                           headers=headers,
                                           body=body,
                                           timeout=timeout,
                                           is_SSE=False)
            try:
                content = json.loads(res['data']['output']).get('content', "检索出错")
                res["message"] = {
                    "content": content
                }
                return Data(data=res)
            except Exception as e:
                raise ValueError(f"error_msg: {str(e)}, result_data: {res}")
        else:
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
                                           timeout=timeout,
                                           is_SSE=True)
            try:
                res['message']['content'] = await self.extract_and_replace_image_urls(res['message']['content'],
                                                                                      self.get_file)
                return Data(data=res)
            except Exception as e:
                raise ValueError(f"error_msg: {str(e)}, result_data: {res}")