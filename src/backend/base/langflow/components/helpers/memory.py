from langflow.custom import Component
from langflow.helpers.data import data_to_text
from langflow.inputs import HandleInput
from langflow.io import DropdownInput, IntInput, MessageTextInput, MultilineInput, Output
from langflow.memory import aget_messages
from langflow.schema import Data
from langflow.schema.dataframe import DataFrame
from langflow.schema.message import Message
from langflow.utils.constants import MESSAGE_SENDER_AI, MESSAGE_SENDER_USER


class MemoryComponent(Component):
    display_name = "聊天记忆"
    description = "从平台数据库或外部存储中检索存储的聊天消息。"
    icon = "message-square-more"
    name = "Memory"

    inputs = [
        HandleInput(
            name="memory",
            display_name="外部记忆",
            input_types=["Memory"],
            info="从外部内存中检索消息。如果为空，它将使用平台数据库。",
        ),
        DropdownInput(
            name="sender",
            display_name="发送者类型",
            options=[MESSAGE_SENDER_AI, MESSAGE_SENDER_USER, "Machine and User"],
            value="Machine and User",
            info="按发送者类型过滤。",
            advanced=True,
        ),
        MessageTextInput(
            name="sender_name",
            display_name="发送者名称",
            info="按发送者名称过滤。",
            advanced=True,
        ),
        IntInput(
            name="n_messages",
            display_name="消息数量",
            value=100,
            info="要检索的消息数量。",
            advanced=True,
        ),
        MessageTextInput(
            name="session_id",
            display_name="会话ID",
            info="聊天的会话ID。如果为空，将使用当前会话ID参数。",
            advanced=True,
        ),
        DropdownInput(
            name="order",
            display_name="顺序",
            options=["Ascending", "Descending"],
            value="Ascending",
            info="消息的顺序。",
            advanced=True,
            tool_mode=True,
        ),
        MultilineInput(
            name="template",
            display_name="模板",
            info="用于格式化数据的模板。可以包含键 {text}, {sender} 或消息数据中的其他键。",
            value="{sender_name}: {text}",
            advanced=True,
        ),
    ]

    outputs = [
        Output(display_name="Data", name="messages", method="retrieve_messages"),
        Output(display_name="Message", name="messages_text", method="retrieve_messages_as_text"),
        Output(display_name="DataFrame", name="dataframe", method="as_dataframe"),
    ]

    async def retrieve_messages(self) -> Data:
        sender = self.sender
        sender_name = self.sender_name
        session_id = self.session_id
        n_messages = self.n_messages
        order = "DESC" if self.order == "Descending" else "ASC"

        if sender == "Machine and User":
            sender = None

        if self.memory and not hasattr(self.memory, "aget_messages"):
            memory_name = type(self.memory).__name__
            err_msg = f"External Memory object ({memory_name}) must have 'aget_messages' method."
            raise AttributeError(err_msg)

        if self.memory:
            # override session_id
            self.memory.session_id = session_id

            stored = await self.memory.aget_messages()
            # langchain memories are supposed to return messages in ascending order
            if order == "DESC":
                stored = stored[::-1]
            if n_messages:
                stored = stored[:n_messages]
            stored = [Message.from_lc_message(m) for m in stored]
            if sender:
                expected_type = MESSAGE_SENDER_AI if sender == MESSAGE_SENDER_AI else MESSAGE_SENDER_USER
                stored = [m for m in stored if m.type == expected_type]
        else:
            stored = await aget_messages(
                sender=sender,
                sender_name=sender_name,
                session_id=session_id,
                limit=n_messages + 1,  # Fetch one extra to exclude current round's duplicate
                order=order,
            )

            # Reverse the order for descending, as they are fetched in inversion
            if order == "DESC":
                stored = stored[::-1]

            # For the case where both "Machine and User" messages are considered, ensure
            # the conversation history maintains a Q-A format.
            # The last message should be an AI response (Machine), not a USER message.
            if sender is None:
                while len(stored) > 0 and stored[-1].sender == MESSAGE_SENDER_USER:
                    stored.pop(-1)

            # Adjust messages to meet the n_messages limit after initially fetching n_messages+1.
            if len(stored) > n_messages:
                stored = stored[-n_messages:] if order == "DESC" else stored[:n_messages]
        self.status = stored
        return stored

    async def retrieve_messages_as_text(self) -> Message:
        stored_text = data_to_text(self.template, await self.retrieve_messages())
        self.status = stored_text
        return Message(text=stored_text)

    async def as_dataframe(self) -> DataFrame:
        """Convert the retrieved messages into a DataFrame.

        Returns:
            DataFrame: A DataFrame containing the message data.
        """
        messages = await self.retrieve_messages()
        return DataFrame(messages)
