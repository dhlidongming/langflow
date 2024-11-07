from langflow.base.io.chat import ChatComponent
from langflow.inputs import BoolInput
from langflow.io import DropdownInput, MessageTextInput, Output
from langflow.schema.message import Message
from langflow.utils.constants import MESSAGE_SENDER_AI, MESSAGE_SENDER_NAME_AI, MESSAGE_SENDER_USER


class ChatOutput(ChatComponent):
    display_name = "聊天输出"
    description = "在测试场中显示聊天消息。"
    icon = "ChatOutput"
    name = "ChatOutput"

    inputs = [
        MessageTextInput(
            name="input_value",
            display_name="文本",
            info="要作为输出传递的消息。",
        ),
        BoolInput(
            name="should_store_message",
            display_name="存储消息",
            info="在历史记录中存储消息。",
            value=True,
            advanced=True,
        ),
        DropdownInput(
            name="sender",
            display_name="发送者类型",
            options=[MESSAGE_SENDER_AI, MESSAGE_SENDER_USER],
            value=MESSAGE_SENDER_AI,
            advanced=True,
            info="发送者的类型。",
        ),
        MessageTextInput(
            name="sender_name",
            display_name="发送者姓名",
            info="发送者的姓名。",
            value=MESSAGE_SENDER_NAME_AI,
            advanced=True,
        ),
        MessageTextInput(
            name="session_id",
            display_name="会话ID",
            info="聊天的会话ID。如果为空，将使用当前会话ID参数。",
            advanced=True,
        ),
        MessageTextInput(
            name="data_template",
            display_name="数据模板",
            value="{text}",
            advanced=True,
            info="用于将Data数据转换为文本的模板。如果留空，将动态设置为Data数据的text键。",
        ),
    ]
    outputs = [
        Output(display_name="消息", name="message", method="message_response"),
    ]

    def message_response(self) -> Message:
        message = Message(
            text=self.input_value,
            sender=self.sender,
            sender_name=self.sender_name,
            session_id=self.session_id,
        )
        if self.session_id and isinstance(message, Message) and self.should_store_message:
            stored_message = self.store_message(
                message,
            )
            self.message.value = stored_message
            message = stored_message

        self.status = message
        return message
