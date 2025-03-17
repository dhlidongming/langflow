from enum import Enum


class FlowSharePermission(str, Enum):
    """Flow share permission types."""
    READ = "read"
    EDIT = "edit"
