import asyncio
import inspect
import json
import re
import time
import uuid

import httpx
from loguru import logger
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from langflow.custom import Component
from langflow.io import DataInput, DropdownInput, IntInput, MultilineInput, NestedDictInput, Output, DictInput, \
    BoolInput
from langflow.schema.message import Message
from langflow.schema import Data
from langflow.utils.feishu_access_token import get_user_access_token


# 暂时不启用本组件（目前只对接知识问答，如果有更多和AIly交互的需求可以使用本组件）
# TODO 启用需要单点登录授权：aily:session:write%20aily:run:write%20aily:message:write%20aily:message:read%20aily:run:read
# class FeishuAilyChatAPIComponent(Component):
#     display_name = "飞书Aily应用调用"
#     description = "使用飞书API调用Aily应用，可以执行技能"
#     icon = "Globe"
#     name = "FeishuAilyChatAPI"
#
#     inputs = [
#         MultilineInput(
#             name="app_id",
#             display_name="AppID",
#             info="""飞书智能伙伴搭建平台的AppID
# 示例值：spring_5862e4fea8__c""",
#         ),
#         MultilineInput(
#             name="skill_id",
#             display_name="skill_id",
#             advanced=True,
#             info="""指定技能 ID（skill_xxx），可以在 Aily 技能配置页面的浏览器地址里获取
#
# 指定技能后、能够节省意图匹配的耗时
#
# 示例值："skill_6cc6166178ca"
#
# 数据校验规则：
# 长度范围：0 字符 ～ 32 字符""",
#         ),
#         MultilineInput(
#             name="skill_input",
#             display_name="skill_input",
#             advanced=True,
#             info="""指定技能 ID 时可以同时指定技能输入
#
# 备注：常用于工作流技能内指定自定义参数，skill_input 需要配合 skill_id 同时传递才能生效
#
# 示例值："{"key": "value"}"
#
# 数据校验规则：
# 长度范围：0 字符 ～ 255 字符""",
#         ),
#         IntInput(
#             name="timeout",
#             display_name="Timeout",
#             value=20,
#             advanced=True,
#             info="The timeout to use for the request.",
#         ),
#         MultilineInput(
#             name="query",
#             display_name="Query",
#             info="""消息内容
#
# 示例值："推荐一部电影"
#
# 数据校验规则：
# 长度范围：1 字符 ～ 65535 字符""",
#         ),
#     ]
#
#     outputs = [
#         Output(display_name="Data", name="Data", method="call_aily"),
#     ]
#
#     async def _make_request(
#             self,
#             method: str,
#             url: str,
#             headers: dict | None = None,
#             body: dict | None = None,
#             timeout: int = 5,
#     ):
#         result = ''
#         async with httpx.AsyncClient() as client:
#             method = method.upper()
#             if method not in {"GET", "POST", "PATCH", "PUT", "DELETE"}:
#                 msg = f"Unsupported method: {method}"
#                 raise ValueError(msg)
#
#             if isinstance(body, str) and body:
#                 try:
#                     body = json.loads(body)
#                 except Exception as e:
#                     msg = f"Error decoding JSON data: {e}"
#                     logger.exception(msg)
#                     body = None
#                     raise ValueError(msg) from e
#
#             data = body or None
#
#             try:
#                 response = await client.request(method, url, headers=headers, json=data, timeout=timeout)
#                 try:
#                     result = response.json()
#                 except Exception:  # noqa: BLE001
#                     logger.opt(exception=True).error("Error decoding JSON response")
#                     result = response.text
#             except httpx.TimeoutException:
#                 result = 'timeout'
#             except Exception as exc:  # noqa: BLE001
#                 logger.opt(exception=True).debug(f"Error making request to {url}")
#                 result = str(exc)
#         return result
#
#     async def get_file(self, file_id):
#         headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}
#         res = await self._make_request('GET', f'https://open.feishu.cn/open-apis/aily/v1/files/{file_id}',
#                                        headers=headers)
#         if isinstance(res, dict) and 'code' in res and res['code'] == 0:
#             return res['data']['file']['preview_url']['url']
#         raise ValueError(f'get file {file_id} error: {res}')
#
#     async def create_session(self):
#         headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}
#         res = await self._make_request('POST', 'https://open.feishu.cn/open-apis/aily/v1/sessions', headers=headers)
#         if isinstance(res, dict) and 'code' in res and res['code'] == 0:
#             return res['data']['session']['id']
#         raise ValueError(f'creating session failed: {res}')
#
#     async def delete_session(self, aily_session_id):
#         headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}
#         res = await self._make_request('DELETE', f'https://open.feishu.cn/open-apis/aily/v1/sessions/{aily_session_id}',
#                                        headers=headers)
#         if isinstance(res, dict) and 'code' in res and res['code'] == 0:
#             return
#         raise ValueError(f'deleting session {aily_session_id} failed: {res}')
#
#     async def send_message(self, aily_session_id, message):
#         headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}
#
#         # TODO，后续支持MDX富文本，支持传图、文件
#         body = {
#             'idempotent_id': str(uuid.uuid4()),
#             'content_type': 'TEXT',
#             'content': message
#         }
#
#         res = await self._make_request('POST',
#                                        f'https://open.feishu.cn/open-apis/aily/v1/sessions/{aily_session_id}/messages',
#                                        headers=headers, body=body)
#         if isinstance(res, dict) and 'code' in res and res['code'] == 0:
#             return res['data']['message']['id']
#         raise ValueError(f'sending message to session {aily_session_id} failed: {res}')
#
#     async def get_messages(self, aily_session_id):
#         headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}
#
#         res = await self._make_request('GET',
#                                        f'https://open.feishu.cn/open-apis/aily/v1/sessions/{aily_session_id}/messages',
#                                        headers=headers)
#         if isinstance(res, dict) and 'code' in res and res['code'] == 0:
#             return [i for i in res['data']['messages'] if i['sender']['sender_type'] != 'USER']
#         raise ValueError(f'getting messages from session {aily_session_id} failed: {res}')
#
#     async def create_run(self, aily_session_id):
#         headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}
#
#         body = {
#             'app_id': self.app_id,
#         }
#         if self.skill_id != '':
#             body['skill_id'] = self.skill_id
#         if self.skill_input != '':
#             body['skill_input'] = self.skill_input
#
#         res = await self._make_request('POST',
#                                        f'https://open.feishu.cn/open-apis/aily/v1/sessions/{aily_session_id}/runs',
#                                        headers=headers, body=body)
#         if isinstance(res, dict) and 'code' in res and res['code'] == 0:
#             return res['data']['run']['id']
#         raise ValueError(f'creating run for session {aily_session_id} failed: {res}')
#
#     async def get_run_status(self, aily_session_id, run_id):
#         headers = {'Authorization': f'Bearer {await get_user_access_token(self.user_id)}'}
#
#         res = await self._make_request('GET',
#                                        f'https://open.feishu.cn/open-apis/aily/v1/sessions/{aily_session_id}/runs/{run_id}',
#                                        headers=headers)
#         if isinstance(res, dict) and 'code' in res and res['code'] == 0:
#             return res['data']['run']['status']
#         raise ValueError(f'getting run status for session {aily_session_id} failed: {res}')
#
#     async def extract_and_replace_image_urls(self, markdown_text, process_function):
#         # 定义正则表达式匹配Markdown图像格式
#         image_pattern = r'(!\[.*?\]\()(.*?)(\))'
#         matches = list(re.finditer(image_pattern, markdown_text))
#         processed_urls = []
#         for match in matches:
#             original_url = match.group(2)
#             processed_url = process_function(original_url)
#             if inspect.iscoroutinefunction(process_function):
#                 processed_url = await processed_url
#             processed_urls.append(processed_url)
#
#         new_markdown_text = markdown_text
#         for match, processed_url in zip(matches, processed_urls):
#             original_url = match.group(2)
#             new_markdown_text = new_markdown_text.replace(original_url, processed_url)
#
#         return new_markdown_text
#
#     async def call_aily(self) -> Data:
#         query = self.query
#
#         session_id = await self.create_session()
#         try:
#             await self.send_message(session_id, query)
#             run_id = await self.create_run(session_id)
#             start_time = time.time()
#             while True:
#                 status = await self.get_run_status(session_id, run_id)
#                 if status == 'COMPLETED':
#                     break
#                 elif status == 'FAILED':
#                     raise ValueError(f'run {run_id} failed')
#                 # 等待1秒
#                 await asyncio.sleep(1)
#                 if time.time() - start_time > self.timeout:
#                     raise ValueError(f'run {run_id} timeout')
#             messages = await self.get_messages(session_id)
#             for msg in messages:
#                 msg['content'] = await self.extract_and_replace_image_urls(msg['content'], self.get_file)
#         finally:
#             await self.delete_session(session_id)
#
#         try:
#             return [Data(data=i) for i in messages]
#         except Exception as e:
#             raise ValueError(f"error_msg: {str(e)}")
