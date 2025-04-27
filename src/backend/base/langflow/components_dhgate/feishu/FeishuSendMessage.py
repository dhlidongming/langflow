import asyncio
import json
import re
import inspect

import httpx
from loguru import logger
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from langflow.custom import Component
from langflow.io import HandleInput, DropdownInput, IntInput, MultilineInput, Output, BoolInput
from langchain_core.documents import Document
from langflow.schema.message import Message
from langflow.schema import Data
from langflow.utils.feishu_access_token import get_tenant_access_token


class FeishuSendMessageAPIComponent(Component):
    display_name = "发送飞书消息"
    description = "使用飞书API发送消息"
    icon = "Globe"
    name = "FeishuSendMessageAPI"

    inputs = [
        MultilineInput(
            name="app_id",
            display_name="AppID",
            info="""应用唯一标识，创建应用后获得。
示例值： \"cli_slkdjalasdkjasd\"""",
        ),
        MultilineInput(
            name="app_secret",
            display_name="AppSecret",
            info="""应用秘钥，创建应用后获得。
示例值： \"dskLLdkasdjlasdKK\"""",
        ),
        DropdownInput(
            name="receive_id_type",
            display_name="用户 ID 类型",
            info="""用户 ID 类型

示例值："open_id"

可选值有：

open_id：标识一个用户在某个应用中的身份。同一个用户在不同应用中的 Open ID 不同。了解更多：如何获取 Open ID
union_id：标识一个用户在某个应用开发商下的身份。同一用户在同一开发商下的应用中的 Union ID 是相同的，在不同开发商下的应用中的 Union ID 是不同的。通过 Union ID，应用开发商可以把同个用户在多个应用中的身份关联起来。了解更多：如何获取 Union ID？
user_id：标识一个用户在某个租户内的身份。同一个用户在租户 A 和租户 B 内的 User ID 是不同的。在同一个租户内，一个用户的 User ID 在所有应用（包括商店应用）中都保持一致。User ID 主要用于在不同的应用间打通用户数据。了解更多：如何获取 User ID？
email：以用户的真实邮箱来标识用户。
chat_id：以群 ID 来标识群聊。""",
            options=["open_id", "union_id", "user_id", "email", "chat_id"],
            value="open_id",
        ),
        MultilineInput(
            name="receive_id",
            display_name="消息接收者ID",
            info="""消息接收者的 ID，ID 类型与查询参数 receive_id_type 的取值一致。

注意事项：

给用户发送消息时，用户需要在机器人的可用范围内。例如，你需要给企业全员发送消息，则需要将应用的可用范围设置为全体员工。
给群组发送消息时，机器人需要在该群组中，且在群组内拥有发言权限。
如果消息接收者为用户，推荐使用用户的 open_id。
示例值：\"ou_7d8a6e6df7621556ce0d21922b676706ccs\"""",
        ),
        DropdownInput(
            name="msg_type",
            display_name="消息类型",
            info=f"不同消息类型的详细介绍，参见发送消息内容: https://open.feishu.cn/document/server-docs/im-v1/message-content-description/create_json",
            options=["text", "post", "image", "file", "audio", "media", "sticker", "interactive" , "share_chat", "share_user", "system"],
            value="text",
        ),
        HandleInput(
            name="content",
            display_name="消息内容",
            info="""消息内容，JSON 结构序列化后的字符串。该参数的取值与 msg_type 对应，例如 msg_type 取值为 text，则该参数需要传入文本类型的内容。

注意：

JSON 字符串需进行转义。例如，换行符 \n 转义后为 \\n。
文本消息请求体最大不能超过 150 KB。
卡片消息、富文本消息请求体最大不能超过 30 KB。
如果使用卡片模板（template_id）发送消息，实际大小也包含模板对应的卡片数据大小。
如果消息中包含样式标签，会使实际消息体长度大于您输入的请求体长度。
图片需要先上传图片，然后使用图片的 Key 发消息。
音频、视频、文件需要先上传文件，然后使用文件的 Key 发消息。注意不能使用云文档上传素材接口返回的 file_token。
了解不同类型的消息内容格式、使用限制，可参见发送消息内容: https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/im-v1/message/create_json。

示例值：\"{"text":"test content"}\"""",
            input_types=["Message", "Data"],
        ),
        BoolInput(
            name="is_urgent_app",
            display_name="消息加急（应用内）",
            info="""把消息加急给目标用户，加急仅在飞书客户端内通知。""",
            value=False,
        ),
        BoolInput(
            name="is_urgent_sms",
            display_name="消息加急（短信）",
            info="""把消息加急给目标用户，加急将通过飞书客户端和短信进行通知。""",
            value=False,
        ),
        BoolInput(
            name="is_urgent_phone",
            display_name="消息加急（电话）",
            info="""把消息加急给目标用户，加急将通过飞书客户端和电话进行通知。""",
            value=False,
        ),
        MultilineInput(
            name="uuid",
            display_name="消息UUID",
            info="""自定义设置的唯一字符串序列，用于在发送消息时请求去重。持有相同 uuid 的请求，在 1 小时内至多成功发送一条消息。

注意：你可以参考示例值自定义参数值。当发送不同的消息内容时，如果传入了该参数，则需要在每次请求时都更换该参数的取值。

示例值："选填，每次调用前请更换，如a0d69e20-1dd1-458b-k525-dfeca4015204"

数据校验规则：
最大长度：50 字符""",
            advanced=True,
        ),
        IntInput(
            name="timeout",
            display_name="Timeout",
            value=20,
            advanced=True,
            info="The timeout to use for the request.",
        ),
    ]

    outputs = [
        Output(display_name="Data", name="Data", method="send_feishu_message"),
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
                    result['result'] = result.pop('data')
                except Exception:  # noqa: BLE001
                    logger.opt(exception=True).error("Error decoding JSON response")
                    result = response.text
            except httpx.TimeoutException:
                result = 'timeout'
            except Exception as exc:  # noqa: BLE001
                logger.opt(exception=True).debug(f"Error making request to {url}")
                result = str(exc)
        return result

    def serialize_feishu_content(self, content):
        if isinstance(content, Message):
            content = getattr(content, content.text_key)
        elif isinstance(content, Data):
            content = json.dumps(content.data)
        elif isinstance(content, list) and len(content) > 0 and isinstance(content[0], Data):
            content = json.dumps([d.data for d in content])
        elif isinstance(content, Document):
            if len(content.page_content) > 0:
                content = content.page_content
            else:
                content = content.metadata
        elif isinstance(content, list) and len(content) > 0 and isinstance(content[0], Document):
            content = [v.page_content if len(v.page_content) > 0 else v.metadata for v in content]
        elif isinstance(content, list) and len(content) > 0 and isinstance(content[0], dict) and 'role' in content[
            0] and 'content' in content[0]:
            content = content[0]['content']
        elif isinstance(content, dict) and 'role' in content and 'content' in content:
            content = content['content']
        elif isinstance(content, dict):
            content = json.dumps(content)
        elif isinstance(content, str):
            content = content
        return content

    async def get_user_open_id(self, email, headers):
        try:
            res = await self._make_request('POST',
                                           'https://open.feishu.cn/open-apis/contact/v3/users/batch_get_id?user_id_type=open_id',
                                           headers=headers,
                                           body={
                                               "emails": [email]
                                           },
                                           timeout=self.timeout)
            if res['code'] == 0:
                return res['result']['user_list'][0]['user_id']
            else:
                raise ValueError("获取用户open_id失败！")
        except Exception as e:
            raise ValueError(f"获取用户open_id失败, result: {res}, error: {str(e)}")

    async def message_urgent(self, message_id, headers):
        try:
            if self.is_urgent_phone or self.is_urgent_sms or self.is_urgent_app:
                if self.receive_id_type in ['open_id', 'union_id', 'user_id']:
                    user_id_type = self.receive_id_type
                    user_id_list = [self.receive_id]
                elif self.receive_id_type == 'chat_id':
                    raise ValueError("chat_id类型不支持加急！")
                else:
                    user_id_type = 'open_id'
                    user_id_list = [await self.get_user_open_id(self.receive_id, headers=headers)]

            if self.is_urgent_phone:
                res = await self._make_request('PATCH',
                                               f'https://open.feishu.cn/open-apis/im/v1/messages/{message_id}/urgent_phone?user_id_type={user_id_type}',
                                               headers=headers,
                                               body={
                                                   'user_id_list': user_id_list
                                               })
            elif self.is_urgent_sms:
                res = await self._make_request('PATCH',
                                               f'https://open.feishu.cn/open-apis/im/v1/messages/{message_id}/urgent_sms?user_id_type={user_id_type}',
                                               headers=headers,
                                               body={
                                                   'user_id_list': user_id_list
                                               })
            elif self.is_urgent_app:
                res = await self._make_request('PATCH',
                                               f'https://open.feishu.cn/open-apis/im/v1/messages/{message_id}/urgent_app?user_id_type={user_id_type}',
                                               headers=headers,
                                               body={
                                                  'user_id_list': user_id_list
                                               })
            else:
                return
            if res['code'] != 0:
                raise ValueError(f"消息加急失败, code: {res['code']}, msg: {res['msg']}")
        except Exception as e:
            raise ValueError(f"消息加急失败, result: {res}, error: {str(e)}")


    async def send_feishu_message(self) -> Data:
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {await get_tenant_access_token(self.app_id, self.app_secret)}'
        }
        content = self.serialize_feishu_content(self.content)
        body = {
            "content": content,
            "msg_type": self.msg_type,
            "receive_id": self.receive_id,
        }
        if self.uuid:
            body['uuid'] = self.uuid

        request_url = f'https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type={self.receive_id_type}'

        timeout = self.timeout
        res = await self._make_request('post',
                                       request_url,
                                       headers=headers,
                                       body=body,
                                       timeout=timeout)
        try:
            message_id = res['result'].get('message_id', None)
            if message_id:
                await self.message_urgent(message_id, headers=headers)
            return Data(data=res)
        except Exception as e:
            raise ValueError(f"error_msg: {str(e)}, result_data: {res}")