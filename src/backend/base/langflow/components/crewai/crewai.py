from langflow.base.agents.crewai.crew import convert_llm, convert_tools
from langflow.custom.custom_component.component import Component
from langflow.io import BoolInput, DictInput, HandleInput, MultilineInput, Output


class CrewAIAgentComponent(Component):
    """Component for creating a CrewAI agent.

    This component allows you to create a CrewAI agent with the specified role, goal, backstory, tools,
    and language model.

    Args:
        Component (Component): Base class for all components.

    Returns:
        Agent: CrewAI agent.
    """

    display_name = "CrewAI代理"
    description = "代表CrewAI的Agent。"
    documentation: str = "https://docs.crewai.com/how-to/LLM-Connections/"
    icon = "CrewAI"
    legacy = True

    inputs = [
        MultilineInput(name="role", display_name="角色", info="Agent的角色。"),
        MultilineInput(name="goal", display_name="目标", info="Agent的目标。"),
        MultilineInput(name="backstory", display_name="背景故事", info="Agent的背景故事。"),
        HandleInput(
            name="tools",
            display_name="工具",
            input_types=["Tool"],
            is_list=True,
            info="Agent可用的工具",
            value=[],
        ),
        HandleInput(
            name="llm",
            display_name="语言模型",
            info="将运行Agent的语言模型。",
            input_types=["LanguageModel"],
        ),
        BoolInput(
            name="memory",
            display_name="记忆",
            info="Agent是否应具备记忆能力",
            advanced=True,
            value=True,
        ),
        BoolInput(
            name="verbose",
            display_name="详细模式",
            advanced=True,
            value=False,
        ),
        BoolInput(
            name="allow_delegation",
            display_name="允许委派",
            info="Agent是否允许将任务委派给其他Agent。",
            value=True,
        ),
        BoolInput(
            name="allow_code_execution",
            display_name="允许代码执行",
            info="Agent是否允许执行代码。",
            value=False,
            advanced=True,
        ),
        DictInput(
            name="kwargs",
            display_name="关键参数",
            info="Agent的关键参数。",
            is_list=True,
            advanced=True,
        ),
    ]

    outputs = [
        Output(display_name="代理", name="output", method="build_output"),
    ]

    def build_output(self):
        try:
            from crewai import Agent
        except ImportError as e:
            msg = "CrewAI is not installed. Please install it with `uv pip install crewai`."
            raise ImportError(msg) from e

        kwargs = self.kwargs or {}

        # Define the Agent
        agent = Agent(
            role=self.role,
            goal=self.goal,
            backstory=self.backstory,
            llm=convert_llm(self.llm),
            verbose=self.verbose,
            memory=self.memory,
            tools=convert_tools(self.tools),
            allow_delegation=self.allow_delegation,
            allow_code_execution=self.allow_code_execution,
            **kwargs,
        )

        self.status = repr(agent)

        return agent
