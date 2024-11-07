import BaseModal from "@/modals/baseModal";
import useFlowsManagerStore from "@/stores/flowsManagerStore";
import { CardData } from "@/types/templates/types";
import memoryChatbotSpiral from "../../../../assets/artwork-spiral-1-def.svg";
import vectorRagSpiral from "../../../../assets/artwork-spiral-2-def.svg";
import multiAgentSpiral from "../../../../assets/artwork-spiral-3-def.svg";
import memoryChatbotBg from "../../../../assets/memory-chatbot-bg.png";
import multiAgentBg from "../../../../assets/multi-agent-bg.png";
import vectorRagBg from "../../../../assets/vector-rag-bg.png";
import TemplateGetStartedCardComponent from "../TemplateGetStartedCardComponent";

export default function GetStartedComponent() {
  const examples = useFlowsManagerStore((state) => state.examples);

  // Define the card data
  const cardData: CardData[] = [
    {
      bgImage: memoryChatbotBg,
      spiralImage: memoryChatbotSpiral,
      icon: "MessagesSquare",
      category: "聊天机器人",
      title: "记忆聊天机器人",
      description:
        "构建一个使用记忆的简单聊天机器人。",
      flow: examples.find((example) => example.name === "多轮聊天机器人"),
    },
    {
      bgImage: vectorRagBg,
      spiralImage: vectorRagSpiral,
      icon: "MessagesSquare",
      category: "RAG",
      title: "向量 RAG",
      description:
        "将数据摄取到本地向量存储中，并高效地检索它。",
      flow: examples.find((example) => example.name === "RAG示例"),
    },
    {
      bgImage: multiAgentBg,
      spiralImage: multiAgentSpiral,
      icon: "MessagesSquare",
      category: "Agent",
      title: "智能体",
      flow: examples.find((example) => example.name === "Agent示例"),
      description:
        "部署一个智能体（Agent），以解决复杂任务。",
    },
  ];

  return (
    <div className="flex flex-1 flex-col gap-8">
      <BaseModal.Header description="开始构建展示在聊天机器人、RAG和Agent用例中功能的模板。">
        开始使用
      </BaseModal.Header>
      <div className="grid flex-1 grid-cols-3 gap-4">
        {cardData.map((card, index) => (
          <TemplateGetStartedCardComponent key={index} {...card} />
        ))}
      </div>
    </div>
  );
}
