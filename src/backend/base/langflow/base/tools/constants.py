from langflow.schema.table import EditMode

TOOL_OUTPUT_NAME = "component_as_tool"
TOOL_OUTPUT_DISPLAY_NAME = "工具集"
TOOLS_METADATA_INPUT_NAME = "tools_metadata"
TOOL_TABLE_SCHEMA = [
    {
        "name": "name",
        "display_name": "工具名称",
        "type": "str",
        "description": "指定工具的名称。",
        "sortable": False,
        "filterable": False,
        "edit_mode": EditMode.INLINE,
    },
    {
        "name": "description",
        "display_name": "工具描述",
        "type": "str",
        "description": "描述工具的用途。",
        "sortable": False,
        "filterable": False,
        "edit_mode": EditMode.POPOVER,
    },
    {
        "name": "tags",
        "display_name": "工具标识符",
        "type": "str",
        "description": ("工具的默认标识符，不能修改。"),
        "disable_edit": True,
        "sortable": False,
        "filterable": False,
        "edit_mode": EditMode.INLINE,
    },
]

TOOLS_METADATA_INFO = "修改工具名称和描述以帮助智能体了解何时使用每个工具。"
