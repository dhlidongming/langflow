import React, {useEffect, useRef, useState} from 'react';
import {useDarkStore} from "../../stores/darkStore";
import Draggable from 'react-draggable';

const ChatBotComponent = () => {
    const ref = useRef<HTMLDivElement>(null);

    useEffect(() => {
        const script = document.createElement('script');
        script.src = "https://cdn.jsdelivr.net/gh/logspace-ai/langflow-embedded-chat@v1.0.6/dist/build/static/js/bundle.min.js";
        script.async = true;
        ref.current?.appendChild(script);

        const handleKeydown = (event: KeyboardEvent) => {
            if (ref.current && ref.current.contains(event.target as Node)) {
                if (event.key != 'Enter') {
                    event.stopPropagation();
                }
            }
        };

        document.addEventListener('keydown', handleKeydown, {capture: true});

        return () => {
            document.removeEventListener('keydown', handleKeydown, {capture: true});
        };
    }, []);

    const dark = useDarkStore((state) => state.dark);
    const chat_trigger_style = {
        width: "30px",
        height: "30px",
        backgroundColor: dark ? "#27272A" : "#F4F4F5", // 深色时更改背景颜色
        color: dark ? "#A1A1AA" : "#71717A", // 深色时更改字体颜色
    };

    return (
        // <Draggable>
            <div ref={ref} style={{position: 'relative', zIndex: 1000}} title="TARS帮助文档-知识问答">
                <langflow-chat
                    // chat_trigger_style={JSON.stringify(chat_trigger_style)}
                    chat_trigger_style='{"width": "30px", "height": "30px"}'
                    window_title="TARS答疑助手"
                    flow_id="tars_rag_bot"
                    host_url="https://tars.dhgateinternal.com"
                    api_key="sk-ms6YCxXS0gseptpdxOi_5eeuH1MFcuS4xX5g7jtZxIk"
                    placeholder="发送消息"
                    placeholder_sending="思考中..."
                    chat_position="bottom-left"
                    online_message="你好，我是TARS平台的答疑助手 🎉。
                你在使用本平台的过程中，无论是功能概念的解释，还是开发应用方面的疑问，又或者是撰写一个提示词，都可以随时向我提问，我会全力为你解答。
                你可以这样问：1) 如何在TARS平台上创建一个新的应用？ 2) Agent组件如何使用？ 3) 如何连接两个组件？"
                >
                </langflow-chat>
            </div>
        // </Draggable>
    );
};

export default ChatBotComponent;
