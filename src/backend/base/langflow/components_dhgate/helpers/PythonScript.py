import traceback
from typing import Any
import ast
import orjson
import json

from langflow.custom import Component
from langflow.io import MessageTextInput, Output, CodeInput, HandleInput, BoolInput, IntInput
from langflow.custom.utils import get_function
from loguru import logger
from langflow.schema import Data, dotdict
from langflow.schema.message import Message
from langflow.inputs import StrInput
from langchain_core.documents import Document
from langflow.template.utils import update_template_values


class PythonScriptComponent(Component):
    display_name = "Python"
    description = "执行Python代码"
    icon = "Python"
    name = "PythonScriptComponent"
    sample_code = """def main(arg1:str='{"key1":123}', arg2=0):
    return {**json.loads(arg1), 'arg3':arg2, "time": datetime.now()}"""

    inputs = [
        CodeInput(
            name="function_code",
            display_name="代码",
            info="The code for the function.",
            value=sample_code,
            real_time_refresh=True,
        ),
        BoolInput(
            name="return_message",
            display_name="返回数据为Message格式",
            value=True,
            real_time_refresh=True,
            advanced=True,
        ),
        BoolInput(
            name="error_handling",
            display_name="节点报错时是否终止工作流",
            value=True,
            real_time_refresh=True,
            advanced=True
        ),
        IntInput(
            name="retry_times",
            display_name="重试次数",
            value=0,
            advanced=True
        )
    ]

    outputs = [
        Output(
            name="function_output_data",
            display_name="Function Output (Data)",
            method="execute_function_data",
        ),
        Output(
            name="function_output_str",
            display_name="Function Output (Message)",
            method="execute_function_message",
        ),
    ]

    def get_function_args(self):
        module = ast.parse(self.function_code)
        main_func = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == 'main']
        if len(main_func) == 0:
            raise ValueError("没有找到名为 'main' 的函数!")
        elif len(main_func) > 1:
            raise ValueError("找到多个名为 'main' 的函数!")
        main_func = main_func[0]

        arg_sorted = [(arg, arg.lineno, arg.col_offset) for arg in main_func.args.args]
        arg_sorted = sorted(arg_sorted, key=lambda x: (x[1], x[2]))
        default_dict = {}
        for default in main_func.args.defaults:
            default_lineno = default.lineno
            default_col_offset = default.col_offset
            arg_idx = -1
            for i, arg in enumerate(arg_sorted):
                if default_lineno < arg[1] or (default_lineno == arg[1] and default_col_offset < arg[2]):
                    arg_idx = i - 1
                    break
            if arg_idx == -1:
                arg_idx = len(arg_sorted) - 1
            default_dict[arg_idx] = ast.literal_eval(default)

        args = []
        for i, (arg, _, _) in enumerate(arg_sorted):
            arg_dict = {'name': arg.arg, 'default': None}
            if arg.annotation:
                arg_dict['type'] = arg.annotation.id
            else:
                arg_dict['type'] = None
            if i in default_dict:
                arg_dict['default'] = default_dict[i]
            args.append(arg_dict)

        return args

    def get_function_output_num(self):
        # TODO 支持根据函数的输出，动态输出多个参数
        module = ast.parse(self.function_code)
        main_func = [node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == 'main']
        if len(main_func) == 0:
            raise ValueError("没有找到名为 'main' 的函数!")
        elif len(main_func) > 1:
            raise ValueError("找到多个名为 'main' 的函数!")
        main_func = main_func[0]
        return_nodes = [node for node in main_func.body if isinstance(node, ast.Return)]
        if len(return_nodes) == 0:
            return 0
        elif len(return_nodes) > 1:
            raise ValueError("'main' 函数中有多个返回语句!")
        return_node = return_nodes[0]
        return_value = return_node.value
        if isinstance(return_value, ast.Tuple):
            return len(return_value.dims)
        else:
            return 1

    def update_build_config(self, build_config: dotdict, field_value: Any, field_name: str | None = None):
        if field_name == 'function_code':
            if not self.function_code or len(self.function_code) == 0:
                self.function_code = self.sample_code
            args = self.get_function_args()
            args_name = [arg['name'] for arg in args]
            current_args = [field['name'] for field in build_config.values() if
                            isinstance(field, dict) and 'info' in field and field['info'].startswith(
                                'Python代码中的参数:')]
            for arg in current_args:
                if arg not in args_name:
                    build_config.pop(arg, None)
            for arg in args:
                arg_name = arg['name']
                if arg_name in current_args:
                    continue
                required = False if 'default' in arg and arg['default'] is not None else True
                field = HandleInput(
                    name=arg_name,
                    display_name=arg_name,
                    info=f"Python代码中的参数: {arg_name}",
                    required=required,
                    input_types=["Message", "Data"],
                )
                build_config[arg_name] = field.to_dict()
        elif field_name == 'error_handling':
            build_config['error_msg'] = MessageTextInput(
                name="error_msg",
                display_name="报错时返回的错误信息",
                value="",
                advanced=True,
            )
        return build_config

    def update_outputs(self, frontend_node: dict, field_name: str, field_value: Any):
        if field_name == "return_message":
            if field_value:
                frontend_node["outputs"] = [
                    Output(
                        name="function_output_str",
                        display_name="Function Output (Message)",
                        method="execute_function_message",
                    )
                ]
            else:
                frontend_node["outputs"] = [
                    Output(
                        name="function_output_data",
                        display_name="Function Output (Data)",
                        method="execute_function_data",
                    )]
        return frontend_node

    async def update_frontend_node(self, new_frontend_node: dict, current_frontend_node: dict):
        """保留动态字段的值和连接信息，确保更新后连线不会断开。
        
        This function is called after the code validation is done.
        It preserves the values and connections of dynamically generated function argument fields.
        """
        frontend_node = await super().update_frontend_node(new_frontend_node, current_frontend_node)
        
        # 重新生成基于 Python 函数参数的动态字段
        # 从新模板中获取函数代码
        new_template = frontend_node.get("template", {})
        function_code = new_template.get("function_code", {}).get("value", "")
        
        if function_code:
            try:
                # 使用组件自己的方法解析函数参数
                # 临时设置 function_code 属性以便调用 get_function_args
                original_code = getattr(self, 'function_code', None)
                self.function_code = function_code
                
                args = self.get_function_args()
                
                # 恢复原始代码
                if original_code is not None:
                    self.function_code = original_code
                
                # 重新生成参数字段
                for arg in args:
                    arg_name = arg['name']
                    # 只有当新模板中不存在此字段时才添加
                    if arg_name not in new_template:
                        required = False if 'default' in arg and arg['default'] is not None else True
                        field = HandleInput(
                            name=arg_name,
                            display_name=arg_name,
                            info=f"Python代码中的参数: {arg_name}",
                            required=required,
                            input_types=["Message", "Data"],
                        )
                        new_template[arg_name] = field.to_dict()
            except Exception as e:
                # 如果解析失败，记录日志但不中断流程
                logger.opt(exception=True).debug(f"Failed to parse function arguments during update: {e}")
        
        # 调用 update_template_values 保留旧字段的值和连接信息
        # 这确保了根据 Python 函数参数动态生成的输入字段
        # 在组件更新后仍然保留其值和连线
        update_template_values(
            new_template=frontend_node["template"], 
            previous_template=current_frontend_node["template"]
        )
        
        return frontend_node

    def convert_function_input(self, _input, arg_type=None):
        # TODO 测试发现，通过update_build_config增加的input节点，传入参数没有经过处理，直接传入了Message、Data等对象，能否和其他input节点处理一致？
        if isinstance(_input, Message):
            _value = getattr(_input, _input.text_key)
        elif isinstance(_input, Data):
            _value = json.dumps(_input.data)
        elif isinstance(_input, list) and len(_input) > 0:
            if isinstance(_input[0], Data):
                _value = json.dumps([data.data for data in _input])
            elif isinstance(_input[0], dict) and 'role' in _input[0] and 'content' in _input[0]:
                _value = _input[0]['content']
            else:
                _value = _input
        elif isinstance(_input, Document):
            _value = _input.page_content
        elif isinstance(_input, dict) and len(_input) == 1:
            _value = list(_input.values())[0]
        elif isinstance(_input, dict) and 'role' in _input and 'content' in _input:
            _value = _input['content']
        elif isinstance(_input, str):
            _value = _input
        else:
            _value = _input

        if arg_type == 'int':
            _value = int(_value)
        elif arg_type == 'float':
            _value = float(_value)
        elif arg_type == 'bool':
            _value = bool(_value)
        elif arg_type == 'list':
            if isinstance(_value, str):
                _value = json.loads(_value)
            if not isinstance(_value, list):
                _value = [_value]
        elif arg_type == 'dict':
            if isinstance(_value, str):
                _value = json.loads(_value)
            if not isinstance(_value, dict):
                _value = {'data': _value}

        return _value

    def execute_function(self) -> list[dotdict | str] | dotdict | str:
        function_code = self.function_code

        if not function_code:
            return "No function code provided."

        try:
            func = get_function(function_code)
            func_args = self.get_function_args()
            kwargs = {}
            for arg in func_args:
                arg_name = arg['name']
                arg_default = arg['default']
                if arg_default is not None and not hasattr(self, arg_name):
                    kwargs[arg_name] = arg_default
                else:
                    kwargs[arg_name] = self.convert_function_input(getattr(self, arg_name), arg['type'])
            retry_times = int(self.retry_times) if int(self.retry_times) >= 0 else 0
            for _ in range(retry_times):
                try:
                    result = func(**kwargs)
                    return result
                except Exception as e:
                    logger.opt(exception=True).debug("Python代码执行报错：")
            result = func(**kwargs)
            return result
        except Exception as e:  # noqa: BLE001
            logger.opt(exception=True).debug("Python代码执行报错：")
            _error_msg = f"Python代码 {self.name} 执行报错：{traceback.format_exc()}"
            if self.error_handling:
                self.status = _error_msg
                raise RuntimeError(_error_msg)
            else:
                if hasattr(self, 'error_msg') and self.error_msg:
                    error_msg = self.convert_function_input(self.error_msg)
                else:
                    error_msg = _error_msg
                return error_msg if len(error_msg) > 0 else _error_msg

    def execute_function_data(self) -> list[Data]:
        result = self.execute_function()
        if isinstance(result, list):
            result = [(Data(text=x) if isinstance(x, str) else Data(**x)) for x in result]
        elif isinstance(result, dict):
            result = Data(**result)
        else:
            result = Data(text=result)
        self.status = result
        return result

    def execute_function_message(self) -> Message:
        result = self.execute_function()
        if isinstance(result, list) or isinstance(result, dict):
            result = orjson.dumps(result).decode('utf-8')
        result = Message(text=result)
        self.status = result
        return result
