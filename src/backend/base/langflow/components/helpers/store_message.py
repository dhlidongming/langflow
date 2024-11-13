from langflow.custom import Component
from langflow.inputs import HandleInput, MessageInput
from langflow.inputs.inputs import MessageTextInput
from langflow.memory import get_messages, store_message
from langflow.schema.message import Message
from langflow.template import Output
from langflow.utils.constants import MESSAGE_SENDER_AI, MESSAGE_SENDER_NAME_AI


class StoreMessageComponent(Component):
    display_name = "存储消息"
    description = "将聊天消息或文本存储到表或外部内存中。"
    icon = "save"
    name = "StoreMessage"

    inputs = [
        MessageInput(name="message", display_name="消息", info="要存储的聊天消息。", required=True),
        HandleInput(
            name="memory",
            display_name="外部内存",
            input_types=["BaseChatMessageHistory"],
            info="存储消息的外部内存。如果为空，将使用表。",
        ),
        MessageTextInput(
            name="sender",
            display_name="发送者",
            info="消息的发送者。可能是机器或用户。如果为空，将使用当前的发送者参数。",
            advanced=True,
        ),
        MessageTextInput(
            name="sender_name",
            display_name="发送者名称",
            info="发送者的名称。可能是AI或用户。如果为空，将使用当前的发送者参数。",
            advanced=True,
        ),
        MessageTextInput(
            name="session_id",
            display_name="会话ID",
            info="聊天的会话ID。如果为空，将使用当前的会话ID参数。",
            value="",
            advanced=True,
        ),
    ]

    outputs = [
        Output(display_name="存储的消息", name="stored_messages", method="store_message"),
    ]

    def store_message(self) -> Message:
        message = self.message

        message.session_id = self.session_id or message.session_id
        message.sender = self.sender or message.sender or MESSAGE_SENDER_AI
        message.sender_name = self.sender_name or message.sender_name or MESSAGE_SENDER_NAME_AI

        if self.memory:
            # override session_id
            self.memory.session_id = message.session_id
            lc_message = message.to_lc_message()
            self.memory.add_messages([lc_message])
            stored = self.memory.messages
            stored = [Message.from_lc_message(m) for m in stored]
            if message.sender:
                stored = [m for m in stored if m.sender == message.sender]
        else:
            store_message(message, flow_id=self.graph.flow_id)
            stored = get_messages(session_id=message.session_id, sender_name=message.sender_name, sender=message.sender)
        self.status = stored
        return stored
