import asyncio
import json
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import httpx
from loguru import logger

from langflow.base.curl.parse import parse_context
from langflow.custom import Component
from langflow.field_typing.range_spec import RangeSpec
from langflow.io import DataInput, DropdownInput, IntInput, MultilineInput, NestedDictInput, Output, DictInput, BoolInput, TableInput
from langflow.schema import Data
from langflow.schema.message import Message
from langflow.schema.dotdict import dotdict
from langchain_core.documents import Document
from langflow.template.utils import update_template_values


class APIRequestComponent(Component):
    display_name = "API请求"
    description = (
        "此组件允许发送 HTTP 请求并返回响应。"
        "它支持 GET、POST、PATCH 和 PUT 方法，并且可以接受标头和正文数据作为输入。"
        "对输出的json对象，支持解析某几个key并返回"
    )
    icon = "Globe"
    name = "APIRequest"

    inputs = [
        MultilineInput(
            name="url",
            display_name="URL",
            info="输入要发送请求的 URL。",
        ),
        DropdownInput(
            name="method",
            display_name="Method",
            options=["GET", "POST", "PATCH", "PUT"],
            value="GET",
            info="选择 HTTP 方法 (GET, POST, PATCH, PUT)。",
        ),
        TableInput(
            name="headers",
            display_name="Headers",
            info="以字典形式发送的标头。",
            table_schema=[
                {
                    "name": "key",
                    "display_name": "Header",
                    "type": "str",
                    "description": "Header name",
                },
                {
                    "name": "value",
                    "display_name": "Value",
                    "type": "str",
                    "description": "Header value",
                },
            ],
            value=[],
            input_types=["Data"],
        ),
        TableInput(
            name="body",
            display_name="Body",
            info="请求正文数据。",
            table_schema=[
                {
                    "name": "key",
                    "display_name": "Key",
                    "type": "str",
                    "description": "Parameter name",
                },
                {
                    "name": "value",
                    "display_name": "Value",
                    "description": "Parameter value",
                },
            ],
            value=[],
            input_types=["Data"],
        ),
        DataInput(
            name="query_params",
            display_name="Query Parameters",
            info="要附加到 URL 的查询参数。",
        ),
        DictInput(
            name="output_filter",
            display_name="Output JSON Filter",
            info="选择要从输出json中提取的字段。如果留空，则返回整个响应。key为结果json的key, value为要返回的字段名称。",
            is_list=True,
        ),
        IntInput(
            name="number_of_header_fields",
            display_name="Number of header fields",
            info="Headers包含字段的数量",
            refresh_button=True,
            real_time_refresh=True,
            advanced=True,
            value=0,
            range_spec=RangeSpec(min=0, max=5, step=1, step_type="int"),
        ),
        IntInput(
            name="number_of_body_fields",
            display_name="Number of body fields",
            info="Body包含字段的数量",
            refresh_button=True,
            real_time_refresh=True,
            advanced=True,
            value=0,
            range_spec=RangeSpec(min=0, max=5, step=1, step_type="int"),
        ),
        IntInput(
            name="number_of_param_field",
            display_name="Number of param fields",
            info="Query Parameters包含字段的数量",
            refresh_button=True,
            real_time_refresh=True,
            advanced=True,
            value=0,
            range_spec=RangeSpec(min=0, max=5, step=1, step_type="int"),
        ),
        IntInput(
            name="timeout",
            display_name="Timeout",
            value=5,
            advanced=True,
            info="The timeout to use for the request.",
        ),
        BoolInput(
            name="is_paginated",
            display_name="是否翻页",
            info="如果为True，则会自动处理分页结果并返回所有数据。",
            value=False,
        ),
        BoolInput(
            name="is_body_list",
            display_name="body对象是否是数组格式",
            info="默认body对象为字典格式，如果需要外层嵌套数组，请打开此开关",
            advanced=True,
            value=False,
        ),
        BoolInput(
            name="is_verify",
            display_name="是否验证SSL",
            info="如果为False，则不会验证SSL证书。",
            value=True,
        ),
    ]

    outputs = [
        Output(display_name="Data", name="data", method="make_request"),
        Output(display_name="Message", name="message", method="make_requests_message"),
    ]

    def _parse_json_value(self, value: Any) -> Any:
        """Parse a value that might be a JSON string."""
        if not isinstance(value, str):
            return value

        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return value
        else:
            return parsed

    def _process_body(self, body: Any) -> dict:
        """Process the body input into a valid dictionary."""
        if body is None:
            return {}
        if hasattr(body, "data"):
            body = body.data
        if isinstance(body, dict):
            return self._process_dict_body(body)
        if isinstance(body, str):
            return self._process_string_body(body)
        if isinstance(body, list):
            return self._process_list_body(body)
        return {}

    def _process_dict_body(self, body: dict) -> dict:
        """Process dictionary body by parsing JSON values."""
        return {k: self._parse_json_value(v) for k, v in body.items()}

    def _process_string_body(self, body: str) -> dict:
        """Process string body by attempting JSON parse."""
        try:
            return self._process_body(json.loads(body))
        except json.JSONDecodeError:
            return {"data": body}

    def _process_list_body(self, body: list) -> dict:
        """Process list body by converting to key-value dictionary."""
        processed_dict = {}
        try:
            for item in body:
                # Unwrap Data objects
                current_item = item
                if hasattr(item, "data"):
                    unwrapped_data = item.data
                    # If the unwrapped data is a dict but not key-value format, use it directly
                    if isinstance(unwrapped_data, dict) and not self._is_valid_key_value_item(unwrapped_data):
                        return unwrapped_data
                    current_item = unwrapped_data
                if not self._is_valid_key_value_item(current_item):
                    continue
                key = current_item["key"]
                value = self._parse_json_value(current_item["value"])
                processed_dict[key] = value
        except (KeyError, TypeError, ValueError) as e:
            self.log(f"Failed to process body list: {e}")
            return {}
        return processed_dict

    def _is_valid_key_value_item(self, item: Any) -> bool:
        """Check if an item is a valid key-value dictionary."""
        return isinstance(item, dict) and "key" in item and "value" in item

    def _process_headers(self, headers: Any) -> dict:
        """Process the headers input into a valid dictionary.

        Args:
            headers: The headers to process, can be dict, str, or list
        Returns:
            Processed dictionary
        """
        if headers is None:
            return {}
        if isinstance(headers, dict):
            return headers
        if isinstance(headers, list):
            processed_headers = {}
            try:
                for item in headers:
                    if not self._is_valid_key_value_item(item):
                        continue
                    key = item["key"]
                    value = item["value"]
                    processed_headers[key] = value
            except (KeyError, TypeError, ValueError) as e:
                self.log(f"Failed to process headers list: {e}")
                return {}  # Return empty dictionary instead of None
            return processed_headers
        return {}

    def update_build_config(self, build_config: dotdict, field_value: Any, field_name: str | None = None):
        if field_name in ["number_of_header_fields", "number_of_body_fields", "number_of_param_field"]:
            autogen_key_name = field_name.split('_')[-2]
            try:
                field_value_int = int(field_value)
            except ValueError:
                return build_config
            existing_fields = {}
            for key in build_config.copy():
                if key.startswith(autogen_key_name) and key.endswith('_key'):
                    existing_fields[key] = build_config.pop(key)

            for i in range(0, field_value_int):
                key = f"{autogen_key_name}_{i}_key"
                if key in existing_fields:
                    field = existing_fields[key]
                    build_config[key] = field
                else:
                    field = DictInput(
                        display_name=f"{autogen_key_name} {i}",
                        name=key,
                        info=f"Key for {autogen_key_name} {i}.",
                        input_types=["Message"],
                    )
                    build_config[key] = field.to_dict()
        return build_config

    async def update_frontend_node(self, new_frontend_node: dict, current_frontend_node: dict):
        """保留动态字段的值和连接信息，确保更新后连线不会断开。
        
        This function is called after the code validation is done.
        It preserves the values and connections of dynamically generated fields.
        """
        frontend_node = await super().update_frontend_node(new_frontend_node, current_frontend_node)
        
        # 重新生成动态字段，基于当前保存的字段数量值
        # 从旧模板中读取字段数量配置
        old_template = current_frontend_node.get("template", {})
        new_template = frontend_node.get("template", {})
        
        # 处理三种类型的动态字段
        field_configs = [
            ("number_of_header_fields", "header"),
            ("number_of_body_fields", "body"),
            ("number_of_param_field", "param"),
        ]
        
        for count_field_name, field_prefix in field_configs:
            # 从旧模板中获取字段数量
            if count_field_name in old_template:
                field_count = old_template[count_field_name].get("value", 0)
                if field_count and isinstance(field_count, int) and field_count > 0:
                    # 重新生成动态字段
                    for i in range(field_count):
                        key = f"{field_prefix}_{i}_key"
                        # 只有当新模板中不存在此字段时才添加
                        if key not in new_template:
                            field = DictInput(
                                display_name=f"Param {i}",
                                name=key,
                                info=f"Key for {field_prefix} {i}.",
                                input_types=["Message"],
                            )
                            new_template[key] = field.to_dict()
        
        # 调用 update_template_values 保留旧字段的值和连接信息
        # 这确保了动态生成的输入字段（如 header_0_key, body_0_key, param_0_key）
        # 在组件更新后仍然保留其值和连线
        update_template_values(
            new_template=frontend_node["template"], 
            previous_template=current_frontend_node["template"]
        )
        
        return frontend_node

    def response_filter(self, response, select_fields):
        current_field, *other_fields = select_fields.split('.')
        if isinstance(response, list):
            response = [self.response_filter(r, select_fields) for r in response]
            response = [r for r in response if r != '']
            return response
        elif isinstance(response, dict):
            if current_field in response:
                response = response[current_field]
            else:
                return ''
            if len(other_fields) == 0:
                return response
            else:
                return self.response_filter(response, '.'.join(other_fields))
        else:
            raise TypeError(f"{response} type {type(response)} is not supported")

    def get_dict_from_dictinput(self, dict_input):
        # TODO DictInput与不同类型输出连接，接收到数据可能有多种类型，分别进行处理。
        _value_dict = {}
        for _key, value in dict_input.items():
            if isinstance(value, Message):
                _value_dict[_key] = getattr(value, value.text_key)
            elif isinstance(value, Document):
                _value_dict[_key] = value.page_content
            elif isinstance(value, list) and len(value) > 0 and isinstance(value[0], dict) and 'role' in value[0] and 'content' in value[0]:
                _value_dict[_key] = value[0]['content']
            elif isinstance(value, dict) and len(value) == 1:
                _value_dict[_key] = list(value.values())[0]
            elif isinstance(value, dict) and 'role' in value and 'content' in value:
                _value_dict[_key] = value['content']
            elif isinstance(value, str):
                _value_dict[_key] = value
        return _value_dict

    def add_query_params(self, url: str, params: dict) -> str:
        url_parts = list(urlparse(url))
        query = dict(parse_qsl(url_parts[4]))
        query.update(params)
        url_parts[4] = urlencode(query)
        return urlunparse(url_parts)

    async def _make_request(
            self,
            client: httpx.AsyncClient,
            method: str,
            url: str,
            headers: dict | None = None,
            body: dict | None = None,
            timeout: int = 5,
    ) -> dict:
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
            return {
                    "source": url,
                    "headers": headers,
                    "status_code": response.status_code,
                    "result": result,
                }
        except httpx.TimeoutException:
            return {
                    "source": url,
                    "headers": headers,
                    "status_code": 408,
                    "error": "Request timed out",
                }
        except Exception as exc:  # noqa: BLE001
            logger.opt(exception=True).debug(f"Error making request to {url}")
            return {
                    "source": url,
                    "headers": headers,
                    "status_code": 500,
                    "error": str(exc),
                }

    async def _make_request_paginated(self, client: httpx.AsyncClient, method: str, url: str,
                                      headers: dict | None = None, body: dict | None = None, timeout: int = 5) -> dict:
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

        results = []
        is_end = False
        base_url = '/'.join(url.split('/')[:3])
        while not is_end:
            try:
                response = await client.request(method, url, headers=headers, json=data, timeout=timeout)
                try:
                    result = response.json()
                    if isinstance(result, list):
                        if len(result) == 0:
                            # 翻页结束
                            break
                        results += result
                    else:
                        results.append(result)
                except Exception:  # noqa: BLE001
                    logger.opt(exception=True).debug("Error decoding JSON response")
                    results.append(response.text)

                try:
                    links = response.headers['link']
                    links = links.split(',')
                    next_url = None
                    for link in links:
                        ele = [l.strip(' <>') for l in link.split(';')]
                        rel = [l.split('=')[1].strip('"') for l in ele if len(l.split('=')) > 1 and l.split('=')[0] == 'rel']
                        if len(rel) == 0:
                            continue
                        real_link = [l for l in ele if l.startswith('http')]
                        if len(real_link) == 0:
                            continue
                        rel, real_link = rel[0], real_link[0]
                        if rel == 'next':
                            next_url = f'{base_url}/{"/".join(real_link.split("/")[3:])}'
                            break
                    if next_url is None:
                        break
                    url = f'{base_url}/{"/".join(next_url.split("/")[3:])}'
                except Exception:  # noqa: BLE001
                    is_end = True
                    logger.opt(exception=True).debug("Error decoding headers")
            except httpx.TimeoutException:
                return {
                        "source": url,
                        "headers": headers,
                        "status_code": 408,
                        "error": "Request timed out",
                    }
            except Exception as exc:  # noqa: BLE001
                logger.opt(exception=True).debug(f"Error making request to {url}")
                return {
                        "source": url,
                        "headers": headers,
                        "status_code": 500,
                        "error": str(exc),
                    }
        return {
                "source": url,
                "headers": headers,
                "status_code": 200,
                "result": results,
            }

    async def make_request(self) -> Data:
        method = self.method
        url = self.url.strip()
        headers = self.headers or {}
        body = self.body or {}
        timeout = self.timeout

        if isinstance(self.query_params, str):
            query_params = dict(parse_qsl(self.query_params))
        else:
            query_params = self.query_params.data if self.query_params else {}

        # Process headers here
        headers = self._process_headers(headers)

        # Process body
        body = self._process_body(body)

        if isinstance(headers, Data):
            headers = headers.data

        if isinstance(body, Data):
            body = body.data
        if self.is_body_list:
            body = [body]

        if isinstance(query_params, Data):
            query_params = query_params.data

        for key in self._attributes:
            if key.startswith('param_') and key.endswith('_key'):
                value_dict = getattr(self, key)
                if isinstance(value_dict, dict):
                    query_params.update(self.get_dict_from_dictinput(value_dict))
            elif key.startswith('body_') and key.endswith('_key'):
                value_dict = getattr(self, key)
                if isinstance(value_dict, dict):
                    body.update(self.get_dict_from_dictinput(value_dict))
            elif key.startswith('header_') and key.endswith('_key'):
                value_dict = getattr(self, key)
                if isinstance(value_dict, dict):
                    headers.update(self.get_dict_from_dictinput(value_dict))

        url = self.add_query_params(url, query_params)

        async with httpx.AsyncClient(verify=self.is_verify) as client:
            if self.is_paginated:
                result = await self._make_request_paginated(client, method, url, headers, body, timeout)
            else:
                result = await self._make_request(client, method, url, headers, body, timeout)

        if 'result' in result:
            # filter output
            output_filter = self.output_filter or {}
            output_filter = {k: v for k, v in output_filter.items() if k != '' and v != ''}
            if len(output_filter) > 0:
                result_dict = {}
                for filed, field_alias in output_filter.items():
                    result_dict[field_alias] = self.response_filter(result['result'], filed)
                result['result'] = result_dict

        result = Data(data=result)
        self.status = result
        return result

    async def make_requests_message(self) -> Message:
        result_data = await self.make_request()
        if 'result' in result_data.data:
            result = json.dumps(result_data.data['result'])
        else:
            result = json.dumps(result_data.data)
        self.status = result
        return Message(text=result)