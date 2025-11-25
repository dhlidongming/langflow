from langflow.base.agents.crewai.tasks import SequentialTask
from langflow.custom.custom_component.component import Component
from langflow.io import BoolInput, HandleInput, MultilineInput, Output


class SequentialTaskComponent(Component):
    display_name: str = "顺序任务"
    description: str = "每个任务都必须有描述、预期输出和负责执行的Agent。"
    icon = "CrewAI"
    legacy = True
    inputs = [
        MultilineInput(
            name="task_description",
            display_name="描述",
            info="详细说明任务目的和执行的描述性文本。",
        ),
        MultilineInput(
            name="expected_output",
            display_name="预期输出",
            info="明确定义预期任务结果。",
        ),
        HandleInput(
            name="tools",
            display_name="工具",
            input_types=["Tool"],
            is_list=True,
            info="任务执行所需的工具/资源列表。默认使用Agent工具。",
            required=False,
            advanced=True,
        ),
        HandleInput(
            name="agent",
            display_name="Agent",
            input_types=["Agent"],
            info="执行任务的CrewAI Agent",
            required=True,
        ),
        HandleInput(
            name="task",
            display_name="任务",
            input_types=["SequentialTask"],
            info="执行任务的CrewAI Task",
        ),
        BoolInput(
            name="async_execution",
            display_name="异步执行",
            value=True,
            advanced=True,
            info="指示异步任务执行的布尔标志。",
        ),
    ]

    outputs = [
        Output(display_name="任务", name="task_output", method="build_task"),
    ]

    def build_task(self) -> list[SequentialTask]:
        tasks: list[SequentialTask] = []
        task = SequentialTask(
            description=self.task_description,
            expected_output=self.expected_output,
            tools=self.agent.tools,
            async_execution=False,
            agent=self.agent,
        )
        tasks.append(task)
        self.status = task
        if self.task:
            if isinstance(self.task, list) and all(isinstance(task_item, SequentialTask) for task_item in self.task):
                tasks = self.task + tasks
            elif isinstance(self.task, SequentialTask):
                tasks = [self.task, *tasks]
        return tasks
