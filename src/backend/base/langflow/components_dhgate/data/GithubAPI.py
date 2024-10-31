import asyncio
import json
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import httpx
from loguru import logger

from langflow.custom import Component
from langflow.io import DataInput, DropdownInput, IntInput, MessageTextInput, NestedDictInput, Output, BoolInput
from langflow.schema import Data
from langflow.schema.dotdict import dotdict


class GithubAPIComponent(Component):
    display_name = "Github API请求"
    description = (
        "允许您使用GitHub API执行各种操作。"
    )
    icon = "Globe"
    name = "GithubApi"

    inputs = [
        MessageTextInput(
            name="url",
            display_name="URL",
            info="The URL of the GitHub API endpoint you want to interact with.",
        ),
        DropdownInput(
            name="method",
            display_name="Method",
            options=["GET", "POST", "PATCH", "PUT"],
            value="GET",
            info="The HTTP method to use (GET, POST, PATCH, PUT).",
        ),
        NestedDictInput(
            name="headers",
            display_name="Headers",
            info="请求头，例如：{'Authorization': 'Bearer YOUR_TOKEN'}",
            input_types=["Data"],
        ),
        NestedDictInput(
            name="body",
            display_name="Body",
            info="请求体，例如：{'key1': 'value1', 'key2': 'value2'}",
            input_types=["Data"],
        ),
        DataInput(
            name="query_params",
            display_name="Query Parameters",
            info="要附加到URL的查询参数。例如：{'page': 1, 'per_page': 10}",
        ),
        IntInput(
            name="timeout",
            display_name="Timeout",
            value=5,
            info="请求超时时间（以秒为单位）。默认值为5。",
        ),
        BoolInput(
            name="is_paginated",
            display_name="是否翻页",
            info="如果为True，则会自动处理分页结果并返回所有数据。",
            value=True,
        ),
    ]

    outputs = [
        Output(display_name="Data", name="data", method="make_requests"),
    ]

    async def make_request(
        self,
        client: httpx.AsyncClient,
        method: str,
        url: str,
        headers: dict | None = None,
        body: dict | None = None,
        timeout: int = 5,
    ) -> Data:
        method = method.upper()
        if method not in ["GET", "POST", "PATCH", "PUT", "DELETE"]:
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
            return Data(
                data={
                    "source": url,
                    "headers": headers,
                    "status_code": response.status_code,
                    "result": result,
                },
            )
        except httpx.TimeoutException:
            return Data(
                data={
                    "source": url,
                    "headers": headers,
                    "status_code": 408,
                    "error": "Request timed out",
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.opt(exception=True).debug(f"Error making request to {url}")
            return Data(
                data={
                    "source": url,
                    "headers": headers,
                    "status_code": 500,
                    "error": str(exc),
                },
            )

    def add_query_params(self, url: str, params: dict) -> str:
        url_parts = list(urlparse(url))
        query = dict(parse_qsl(url_parts[4]))
        query.update(params)
        url_parts[4] = urlencode(query)
        return urlunparse(url_parts)

    async def make_request_paginated(self, client: httpx.AsyncClient, method: str, url: str, headers: dict | None = None,
                               body: dict | None = None, timeout: int = 5) -> Data:
        method = method.upper()
        if method not in ["GET", "POST", "PATCH", "PUT", "DELETE"]:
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
        while not is_end:
            try:
                response = await client.request(method, url, headers=headers, json=data, timeout=timeout)
                try:
                    results += response.json()
                except Exception:  # noqa: BLE001
                    logger.opt(exception=True).debug("Error decoding JSON response")
                    results.append(response.text)

                try:
                    links = response.headers['link']
                    links = links.split(',')
                    next_url = [l.split(';')[0].strip(' <>') for l in links if l.split(';')[-1].split('=')[-1] == '"next"']
                    if len(next_url) == 0:
                        break
                    url = next_url[0]
                except Exception:  # noqa: BLE001
                    is_end = True
                    logger.opt(exception=True).debug("Error decoding headers")
            except httpx.TimeoutException:
                return Data(
                    data={
                        "source": url,
                        "headers": headers,
                        "status_code": 408,
                        "error": "Request timed out",
                    },
                )
            except Exception as exc:  # noqa: BLE001
                logger.opt(exception=True).debug(f"Error making request to {url}")
                return Data(
                    data={
                        "source": url,
                        "headers": headers,
                        "status_code": 500,
                        "error": str(exc),
                    },
                )
        return Data(
            data={
                "source": url,
                "headers": headers,
                "status_code": 200,
                "result": results,
            },
        )

    async def make_requests(self) -> list[Data]:
        method = self.method
        url = self.url
        headers = self.headers or {}
        body = self.body or {}
        timeout = self.timeout
        query_params = self.query_params.data if self.query_params else {}

        if isinstance(headers, Data):
            headers = headers.data

        if isinstance(body, Data):
            body = body.data

        url = self.add_query_params(url, query_params)

        async with httpx.AsyncClient() as client:
            if self.is_paginated:
                result = await asyncio.gather(self.make_request_paginated(client, method, url, headers, body, timeout))
            else:
                result = await asyncio.gather(self.make_request(client, method, url, headers, body, timeout))
        self.status = result
        return result
