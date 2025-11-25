from langflow.base.agents.crewai.tasks import HierarchicalTask
from langflow.custom.custom_component.component import Component
from langflow.io import HandleInput, MultilineInput, Output


class HierarchicalTaskComponent(Component):
    display_name: str = "分层任务"
    description: str = "每个任务必须有描述、预期输出和负责执行的Agent。"
    icon = "CrewAI"
    legacy = True
    inputs = [
        MultilineInput(
            name="task_description",
            display_name="描述",
            info="详细描述任务目的和执行的文本。",
        ),
        MultilineInput(
            name="expected_output",
            display_name="预期输出",
            info="清晰定义期望的任务结果。",
        ),
        HandleInput(
            name="tools",
            display_name="工具",
            input_types=["Tool"],
            is_list=True,
            info="限定用于任务执行的工具/资源列表。默认使用Agent的工具。",
            required=False,
            advanced=True,
        ),
    ]

    outputs = [
        Output(display_name="任务", name="task_output", method="build_task"),
    ]

    def build_task(self) -> HierarchicalTask:
        task = HierarchicalTask(
            description=self.task_description,
            expected_output=self.expected_output,
            tools=self.tools or [],
        )
        self.status = task
        return task
