from langflow.base.agents.crewai.tasks import SequentialTask
from langflow.custom.custom_component.component import Component
from langflow.io import BoolInput, DictInput, HandleInput, MultilineInput, Output


class SequentialTaskAgentComponent(Component):
    display_name = "顺序任务Agent"
    description = "创建一个CrewAI任务及其关联的Agent。"
    documentation = "https://docs.crewai.com/how-to/LLM-Connections/"
    icon = "CrewAI"
    legacy = True

    inputs = [
        # Agent inputs
        MultilineInput(name="role", display_name="角色", info="Agent的角色。"),
        MultilineInput(name="goal", display_name="目标", info="Agent的目标。"),
        MultilineInput(
            name="backstory",
            display_name="背景故事",
            info="Agent的背景故事。",
        ),
        HandleInput(
            name="tools",
            display_name="工具",
            input_types=["Tool"],
            is_list=True,
            info="Agent可以使用的工具",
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
            info="Agent是否应该有记忆",
            advanced=True,
            value=True,
        ),
        BoolInput(
            name="verbose",
            display_name="详细",
            advanced=True,
            value=True,
        ),
        BoolInput(
            name="allow_delegation",
            display_name="允许委托",
            info="Agent是否允许将任务委托给其他Agent。",
            value=False,
            advanced=True,
        ),
        BoolInput(
            name="allow_code_execution",
            display_name="允许代码执行",
            info="Agent是否允许执行代码。",
            value=False,
            advanced=True,
        ),
        DictInput(
            name="agent_kwargs",
            display_name="Agent的附加参数",
            info="Agent的附加参数。",
            is_list=True,
            advanced=True,
        ),
        # Task inputs
        MultilineInput(
            name="task_description",
            display_name="任务描述",
            info="详细描述任务目的和执行。",
        ),
        MultilineInput(
            name="expected_output",
            display_name="期望的任务输出",
            info="明确定义期望的任务结果。",
        ),
        BoolInput(
            name="async_execution",
            display_name="异步执行",
            value=False,
            advanced=True,
            info="指示异步任务执行的布尔标志。",
        ),
        # Chaining input
        HandleInput(
            name="previous_task",
            display_name="上一个任务",
            input_types=["SequentialTask"],
            info="任务序列中的上一个任务（用于链式）。",
            required=False,
        ),
    ]

    outputs = [
        Output(
            display_name="顺序任务",
            name="task_output",
            method="build_agent_and_task",
        ),
    ]

    def build_agent_and_task(self) -> list[SequentialTask]:
        try:
            from crewai import Agent, Task
        except ImportError as e:
            msg = "CrewAI is not installed. Please install it with `uv pip install crewai`."
            raise ImportError(msg) from e

        # Build the agent
        agent_kwargs = self.agent_kwargs or {}
        agent = Agent(
            role=self.role,
            goal=self.goal,
            backstory=self.backstory,
            llm=self.llm,
            verbose=self.verbose,
            memory=self.memory,
            tools=self.tools or [],
            allow_delegation=self.allow_delegation,
            allow_code_execution=self.allow_code_execution,
            **agent_kwargs,
        )

        # Build the task
        task = Task(
            description=self.task_description,
            expected_output=self.expected_output,
            agent=agent,
            async_execution=self.async_execution,
        )

        # If there's a previous task, create a list of tasks
        if self.previous_task:
            tasks = [*self.previous_task, task] if isinstance(self.previous_task, list) else [self.previous_task, task]
        else:
            tasks = [task]

        self.status = f"Agent: {agent!r}\nTask: {task!r}"
        return tasks
