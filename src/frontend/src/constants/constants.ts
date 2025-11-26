// src/constants/constants.ts

import custom from "../customization/config-constants";
import { languageMap } from "../types/components";

/**
 * invalid characters for flow name
 * @constant
 */
export const INVALID_CHARACTERS = [
  " ",
  ",",
  ".",
  ":",
  ";",
  "!",
  "?",
  "/",
  "\\",
  "(",
  ")",
  "[",
  "]",
  "\n",
];

/**
 * regex to highlight the variables in the text
 * @constant regexHighlight
 * @type {RegExp}
 * @default
 * @example
 * {{variable}} or {variable}
 * @returns {RegExp}
 * @description
 * This regex is used to highlight the variables in the text.
 * It matches the variables in the text that are between {{}} or {}.
 */

/**
 *  p1 – fenced code block ```...```
 *  p2 – opening brace run (one or more)
 *  p3 – variable name  (no braces)
 *  p4 – closing brace run (one or more)
 */
export const regexHighlight = /(```[\s\S]*?```)|(\{+)([^{}]+)(\}+)/g;
export const specialCharsRegex = /[!@#$%^&*()\-_=+[\]{}|;:'",.<>/?\\`´]/;

export const programmingLanguages: languageMap = {
  javascript: ".js",
  python: ".py",
  java: ".java",
  c: ".c",
  cpp: ".cpp",
  "c++": ".cpp",
  "c#": ".cs",
  ruby: ".rb",
  php: ".php",
  swift: ".swift",
  "objective-c": ".m",
  kotlin: ".kt",
  typescript: ".ts",
  go: ".go",
  perl: ".pl",
  rust: ".rs",
  scala: ".scala",
  haskell: ".hs",
  lua: ".lua",
  shell: ".sh",
  sql: ".sql",
  html: ".html",
  css: ".css",
  // add more file extensions here, make sure the key is same as language prop in CodeBlock.tsx component
};
/**
 * Number maximum of components to scroll on tooltips
 * @constant
 */
export const MAX_LENGTH_TO_SCROLL_TOOLTIP = 200;

export const MESSAGES_TABLE_ORDER = [
  "timestamp",
  "message",
  "text",
  "sender",
  "sender_name",
  "session_id",
  "files",
];

/**
 * Number maximum of components to scroll on tooltips
 * @constant
 */
export const MAX_WORDS_HIGHLIGHT = 79;

/**
 * Limit of items before show scroll on fields modal
 * @constant
 */
export const limitScrollFieldsModal = 10;

/**
 * The base text for subtitle of Export Dialog (Toolbar)
 * @constant
 */
export const EXPORT_DIALOG_SUBTITLE = "将工作流导出为 JSON 文件。";
/**
 * The base text for subtitle of Flow Settings (Menubar)
 * @constant
 */
export const SETTINGS_DIALOG_SUBTITLE =
  "自定义工作区设置和偏好。";

/**
 * The base text for subtitle of Flow Logs (Menubar)
 * @constant
 */
export const LOGS_DIALOG_SUBTITLE =
  "浏览组件之间事件和事务的详细日志。";

/**
 * The base text for subtitle of Code Dialog (Toolbar)
 * @constant
 */
export const CODE_DIALOG_SUBTITLE =
  "导出你的工作流，以便通过此代码集成。";

/**
 * The base text for subtitle of Chat Form
 * @constant
 */
export const CHAT_FORM_DIALOG_SUBTITLE =
  "与您的人工智能互动。监控输入、输出和记忆。";

/**
 * The base text for subtitle of Edit Node Dialog
 * @constant
 */
export const EDIT_DIALOG_SUBTITLE =
  "调整组件的设置并定义参数的可见性。记得保存您的更改。";

/**
 * The base text for subtitle of Code Dialog
 * @constant
 */
export const CODE_PROMPT_DIALOG_SUBTITLE =
  "编辑您的 Python 代码片段。";

export const CODE_DICT_DIALOG_SUBTITLE =
  "自定义您的词典，根据需要添加或编辑键值对。支持添加新的对象 {} 或数组 []。";

/**
 * The base text for subtitle of Prompt Dialog
 * @constant
 */
export const PROMPT_DIALOG_SUBTITLE =
  "创建你的提示词。提示词可以帮助引导大语言模型的行为。使用花括号 {} 来引入变量。";

export const CHAT_CANNOT_OPEN_TITLE = "聊天无法打开";

export const CHAT_CANNOT_OPEN_DESCRIPTION = "这不是一个聊天工作流。";

export const FLOW_NOT_BUILT_TITLE = "工作流尚未构建";

export const FLOW_NOT_BUILT_DESCRIPTION =
  "请在聊天前构建工作流。";

/**
 * The base text for subtitle of Text Dialog
 * @constant
 */
export const TEXT_DIALOG_TITLE = "编辑文本内容";

/**
 * The base text for subtitle of Import Dialog
 * @constant
 */
export const IMPORT_DIALOG_SUBTITLE =
  "从 JSON 文件导入工作流或从现有示例中选择。";

/**
 * The text that shows when a tooltip is empty
 * @constant
 */
export const TOOLTIP_EMPTY = "未找到兼容的组件。";

export const CSVViewErrorTitle = "CSV 输出";

export const CSVNoDataError = "无可用数据";

export const PDFViewConstant = "展开输出以查看 PDF";

export const CSVError = "加载 CSV 时出错";

export const PDFLoadErrorTitle = "加载 PDF 出错";

export const PDFCheckFlow = "请检查您的工作流并重试";

export const PDFErrorTitle = "PDF 输出";

export const PDFLoadError = "运行工作流以查看 PDF";

export const IMGViewConstant = "展开视图以查看图像";

export const IMGViewErrorMSG =
  "运行工作流或提供一个有效的 URL 以查看您的图像";

export const IMGViewErrorTitle = "图像输出";

/**
 * The base text for subtitle of code dialog
 * @constant
 */
export const EXPORT_CODE_DIALOG =
  "生成代码以将您的工作流集成到外部应用程序中。";

/**
 * The base text for subtitle of code dialog
 * @constant
 */
export const COLUMN_DIV_STYLE =
  " w-full h-full flex overflow-auto flex-col bg-muted px-16 ";

export const NAV_DISPLAY_STYLE =
  " w-full flex justify-between py-12 pb-2 px-6 ";

/**
 * The base text for subtitle of code dialog
 * @constant
 */
export const DESCRIPTIONS: string[] = [
  "链接词汇，掌控语言！",
  "语言建筑师的工作！",
  "赋能语言工程。",
  "在此创建语言连接。",
  "创造，连接，交谈。",
  "智能链条，更智慧的对话。",
  "架桥为杰作。",
  "释放语言模型。",
  "您的文本生成中心。",
  "快速且富有创意！",
  "构建语言迷宫。",
  "连接点，制作语言。",
  "互动式语言编织。",
  "生成，创新，交流。",
  "对话催化引擎。",
  "语言链连接主。",
  "在此培育 NLP 节点。",
  "解锁对话制图。",
  "设计，开发，对话化。",
];
export const BUTTON_DIV_STYLE =
  " flex gap-2 focus:ring-1 focus:ring-offset-1 focus:ring-ring focus:outline-none ";

/**
 * The base text for subtitle of code dialog
 * @constant
 */
export const ADJECTIVES: string[] = [
  "崇拜的",
  "敬仰的",
  "激动的",
  "惊人的",
  "愤怒的",
  "了不起的",
  "背信弃义的",
  "狂暴的",
  "大",
  "无聊的",
  "聪明的",
  "自大的",
  "富有同情心的",
  "居高临下的",
  "暴躁的",
  "绝望的",
  "坚定的",
  "分心的",
  "梦幻的",
  "醉醺醺的",
  "狂喜的",
  "兴高采烈的",
  "优雅的",
  "邪恶的",
  "热烈的",
  "专注的",
  "愤怒的",
  "巨大的",
  "忧郁的",
  "愚蠢的",
  "严肃的",
  "快乐的",
  "高高的",
  "充满希望的",
  "饥饿的",
  "疯狂的",
  "快乐的",
  "快活的",
  "出色的",
  "孤独的",
  "有爱心的",
  "疯狂的",
  "谦虚的",
  "顽皮的",
  "恶心的",
  "怀旧的",
  "学究的",
  "沉思的",
  "多刺的",
  "虔敬的",
  "浪漫的",
  "悲伤的",
  "宁静的",
  "敏锐的",
  "生病的",
  "愚蠢的",
  "困倦的",
  "小的",
  "坚忍的",
  "傻愚笨的",
  "多疑的",
  "温柔的",
  "口渴的",
  "极小的",
  "信任的",
  "充满泡泡的",
  "迷人的",
  "高兴的",
  "滑稽的",
  "令人眼花缭乱的",
  "高兴的",
  "活力四射的",
  "充满泡沫的",
  "热情的",
  "精力充沛的",
  "蓬松的",
  "友好的",
  "时髦的",
  "疯狂的",
  "咯咯的",
  "高兴的",
  "愚蠢的",
  "优雅的",
  "笑嘻嘻的",
  "欢乐的",
  "好笑的",
  "好奇的",
  "愉快的",
  "欢欣鼓舞的",
  "活泼的",
  "愉快的",
  "恶作剧的",
  "乐观的",
  "活泼的",
  "活泼的",
  "顽皮的",
  "古怪的",
  "发光的",
  "无礼的",
  "愚蠢的",
  "活泼的",
  "活泼的",
  "闪闪发光的",
  "乐观的",
  "充满活力的",
  "机智的",
  "滑稽的",
  "热情的",
];
/**
 * Nouns for the name of the flow
 * @constant
 *
 */
export const NOUNS: string[] = [
  "阿尔巴塔尼",
  "艾伦",
  "阿尔梅达",
  "阿基米德",
  "阿尔丁盖利",
  "阿利亚巴塔",
  "奥斯汀",
  "巴贝奇",
  "巴拿赫",
  "巴丁",
  "巴尔蒂克",
  "巴西",
  "贝尔",
  "巴巴",
  "巴斯卡拉",
  "布莱克威尔",
  "玻尔",
  "布斯",
  "博格",
  "玻色",
  "博伊德",
  "婆罗摩笈多",
  "布拉顿",
  "布朗",
  "卡森",
  "钱德拉塞卡",
  "科尔登",
  "科里",
  "克雷",
  "居里",
  "达尔文",
  "达芬奇",
  "戴克斯特拉",
  "杜宾斯基",
  "埃斯利",
  "爱因斯坦",
  "埃利昂",
  "恩格尔巴特",
  "欧几里得",
  "欧拉",
  "费马",
  "费米",
  "费曼",
  "富兰克林",
  "伽利略",
  "盖茨",
  "戈德堡",
  "戈尔德斯坦",
  "戈尔德瓦瑟",
  "戈利克",
  "古德尔",
  "汉密尔顿",
  "霍金",
  "海森堡",
  "海洛夫斯基",
  "霍奇金",
  "胡佛",
  "霍珀",
  "休格尔",
  "希帕提亚",
  "章礼",
  "詹宁斯",
  "杰普森",
  "居里",
  "琼斯",
  "卡拉姆",
  "卡尔",
  "凯勒",
  "科拉纳",
  "基尔比",
  "柯鸿",
  "克努斯",
  "柯瓦列夫斯基",
  "拉朗德",
  "拉玛尔",
  "利基",
  "勒维特",
  "利希特曼",
  "利斯科夫",
  "洛夫莱斯",
  "卢米埃",
  "摩诃维",
  "梅耶",
  "麦卡锡",
  "麦克林托克",
  "麦克莱恩",
  "麦克纳尔蒂",
  "梅特纳",
  "梅宁斯基",
  "梅斯托夫",
  "明斯基",
  "米尔扎哈尼",
  "莫尔斯",
  "默多克",
  "牛顿",
  "诺贝尔",
  "诺特",
  "诺思卡特",
  "诺伊斯",
  "帕尼尼",
  "帕雷",
  "巴斯德",
  "佩恩",
  "珀尔曼",
  "派克",
  "庞加莱",
  "普伊特拉",
  "托勒密",
  "拉曼",
  "拉马努金",
  "莱德",
  "里奇",
  "伦琴",
  "罗莎琳",
  "萨哈",
  "萨姆",
  "肖",
  "雪莉",
  "肖克利",
  "西努西",
  "斯奈德",
  "斯彭斯",
  "斯托尔曼",
  "斯通布雷克",
  "斯旺森",
  "斯沃茨",
  "斯威尔斯",
  "特斯拉",
  "汤普森",
  "托瓦尔兹",
  "图灵",
  "婆罗讷密罗",
  "维维斯瓦尔亚",
  "沃尔哈德",
  "威斯科夫",
  "威廉斯",
  "威尔逊",
  "翼",
  "沃兹尼亚克",
  "赖特",
  "雅睿",
  "尤纳斯",
  "库伦",
  "德格拉斯",
  "杜威",
  "爱迪生",
  "埃拉托斯特尼",
  "法拉第",
  "高尔顿",
  "高斯",
  "赫歇尔",
  "哈勃",
  "焦耳",
  "加古",
  "开普勒",
  "哈亚姆",
  "拉瓦锡",
  "麦克斯韦",
  "孟德尔",
  "门捷列夫",
  "欧姆",
  "帕斯卡",
  "普朗克",
  "黎曼",
  "薛定谔",
  "萨根",
  "泰森",
  "伏打",
  "瓦特",
  "韦伯",
  "温",
  "佐贝尔",
  "祖斯",
];

/**
 * Header text for user projects
 * @constant
 *
 */
export const USER_PROJECTS_HEADER = "我的工作区";

export const DEFAULT_FOLDER = "我的文件夹";

export const MAX_MCP_SERVER_NAME_LENGTH = 30;

/**
 * Header text for admin page
 * @constant
 *
 */
export const ADMIN_HEADER_TITLE = "管理员页面";

/**
 * Header description for admin page
 * @constant
 *
 */
export const ADMIN_HEADER_DESCRIPTION =
  "浏览此部分，以便高效地监督所有应用程序用户。从这里，您可以无缝管理用户账户。";

export const BASE_URL_API = custom.BASE_URL_API || "/api/v1/";

export const BASE_URL_API_V2 = custom.BASE_URL_API_V2 || "/api/v2/";

/**
 * URLs excluded from error retries.
 * @constant
 *
 */
export const URL_EXCLUDED_FROM_ERROR_RETRIES = [
  `${BASE_URL_API}validate/code`,
  `${BASE_URL_API}custom_component`,
  `${BASE_URL_API}validate/prompt`,
  `${BASE_URL_API}/login`,
  `${BASE_URL_API}api_key/store`,
];

export const skipNodeUpdate = [
  "CustomComponent",
  "PromptTemplate",
  "ChatMessagePromptTemplate",
  "SystemMessagePromptTemplate",
  "HumanMessagePromptTemplate",
];

export const CONTROL_INPUT_STATE = {
  password: "",
  cnfPassword: "",
  username: "",
};

export const CONTROL_PATCH_USER_STATE = {
  password: "",
  cnfPassword: "",
  profilePicture: "",
  apikey: "",
};

export const CONTROL_LOGIN_STATE = {
  username: "",
  password: "",
};

export const CONTROL_NEW_USER = {
  username: "",
  password: "",
  is_active: false,
  is_superuser: false,
};

export const tabsCode = [];

export const FETCH_ERROR_MESSAGE = "无法建立连接。";
export const FETCH_ERROR_DESCRIPION =
  "检查是否一切正常，然后重试。";

export const TIMEOUT_ERROR_MESSAGE =
  "请稍等片刻，服务器正在处理您的请求。";
export const TIMEOUT_ERROR_DESCRIPION = "服务器繁忙。";

export const SIGN_UP_SUCCESS = "账户已创建！请等待管理员激活。";

export const API_PAGE_PARAGRAPH =
  "您的秘密 API 密钥列在下方。不要与他人分享您的 API 密钥，或将其暴露在浏览器或其他客户端代码中。";

export const API_PAGE_USER_KEYS =
  "此用户目前没有任何分配的密钥。";

export const LAST_USED_SPAN_1 = "该密钥的最后一次使用时间。";

export const LAST_USED_SPAN_2 =
  "从最近使用的时间内准确到1小时以内。";

export const LANGFLOW_SUPPORTED_TYPES = new Set([
  "str",
  "bool",
  "float",
  "code",
  "prompt",
  "file",
  "int",
  "dict",
  "NestedDict",
  "table",
  "link",
  "slider",
  "tab",
  "sortableList",
  "connect",
  "auth",
  "query",
  "mcp",
  "tools",
]);

export const FLEX_VIEW_TYPES = ["bool"];

export const priorityFields = new Set(["code", "template", "mode"]);

export const INPUT_TYPES = new Set([
  "ChatInput",
  // "TextInput",
  // "KeyPairInput",
  // "JsonInput",
  // "StringListInput",
]);
export const OUTPUT_TYPES = new Set([
  "ChatOutput",
  // "TextOutput",
  // "PDFOutput",
  // "ImageOutput",
  // "CSVOutput",
  // "JsonOutput",
  // "KeyPairOutput",
  // "StringListOutput",
  // "DataOutput",
  // "TableOutput",
]);

export const CHAT_FIRST_INITIAL_TEXT =
  "开始对话并点击查看智能体的记忆";

export const TOOLTIP_OUTDATED_NODE =
  "您的组件已过时。点击更新（数据可能会丢失）";

export const CHAT_SECOND_INITIAL_TEXT = "以查看先前的消息。";

export const TOOLTIP_OPEN_HIDDEN_OUTPUTS = "显示所有输出节点";
export const TOOLTIP_HIDDEN_OUTPUTS = "隐藏所有输出节点";

export const ZERO_NOTIFICATIONS = "没有新通知";

export const SUCCESS_BUILD = "构建成功 ✨";

export const ALERT_SAVE_WITH_API =
  "注意：取消选中此框仅会从专用于 API 密钥的字段中移除 API 密钥。";

export const SAVE_WITH_API_CHECKBOX = "保存我的 API 密钥";
export const EDIT_TEXT_MODAL_TITLE = "编辑文本";
export const EDIT_TEXT_PLACEHOLDER = "在此处输入消息。";
export const INPUT_HANDLER_HOVER = "可用的输入组件：";
export const OUTPUT_HANDLER_HOVER = "可用的输出组件：";
export const TEXT_INPUT_MODAL_TITLE = "输入";
export const OUTPUTS_MODAL_TITLE = "输出";
export const LANGFLOW_CHAT_TITLE = "Langflow 聊天";
export const CHAT_INPUT_PLACEHOLDER =
  "未找到聊天输入变量。点击运行您的工作流。";
export const CHAT_INPUT_PLACEHOLDER_SEND = "发送消息...";
export const EDIT_CODE_TITLE = "编辑代码";
export const MY_COLLECTION_DESC =
  "Manage your projects. Download and upload entire collections.";
export const STORE_DESC = "探索社区共享的工作流和组件。";
export const STORE_TITLE = "Langflow 商店";
export const NO_API_KEY = "您没有 API 密钥。";
export const INSERT_API_KEY = "插入您的 Langflow API 密钥。";
export const INVALID_API_KEY = "您的 API 密钥无效。";
export const CREATE_API_KEY = `没有 API 密钥？请在此注册`;
export const STATUS_BUILD = "构建以验证状态。";
export const STATUS_MISSING_FIELDS_ERROR =
  "请填写所有必填字段。 ";
export const STATUS_INACTIVE = "执行被阻止";
export const STATUS_BUILDING = "正在构建...";
export const SAVED_HOVER = "最后保存：";
export const RUN_TIMESTAMP_PREFIX = "最后运行：";
export const STARTER_FOLDER_NAME = "入门项目";
export const PRIORITY_SIDEBAR_ORDER = [
  "saved_components",
  "inputs",
  "outputs",
  "prompts",
  "data",
  "prompt",
  "models",
  "helpers",
  "vectorstores",
  "embeddings",
];

export const BUNDLES_SIDEBAR_FOLDER_NAMES = [
  "notion",
  "Notion",
  "AssemblyAI",
  "assemblyai",
  "LangWatch",
  "langwatch",
  "Youtube",
  "youtube",
];

export const AUTHORIZED_DUPLICATE_REQUESTS = [
  "/health",
  "/flows",
  "/logout",
  "/refresh",
  "/login",
  "/auto_login",
];

export const BROKEN_EDGES_WARNING =
  "一些连接已被移除，因为它们无效：";

export const SAVE_DEBOUNCE_TIME = 300;

export const IS_MAC =
  typeof navigator !== "undefined" &&
  navigator.userAgent.toUpperCase().includes("MAC");

export const defaultShortcuts = [
  {
    display_name: "高级设置",
    name: "Advanced Settings",
    shortcut: "mod+shift+a",
  },
  {
    display_name: "Search Components on Sidebar",
    name: "Search Components Sidebar",
    shortcut: "/",
  },
  {
    display_name: "最小化",
    name: "Minimize",
    shortcut: "mod+.",
  },
  {
    display_name: "代码",
    name: "Code",
    shortcut: "space",
  },
  {
    display_name: "复制",
    name: "Copy",
    shortcut: "mod+c",
  },
  {
    display_name: "复制副本",
    name: "Duplicate",
    shortcut: "mod+d",
  },
  {
    display_name: "共享组件",
    name: "Component Share",
    shortcut: "mod+shift+s",
  },
  {
    display_name: "文档",
    name: "Docs",
    shortcut: "mod+shift+d",
  },
  {
    display_name: "保存更改",
    name: "Changes Save",
    shortcut: "mod+s",
  },
  {
    display_name: "保存组件",
    name: "Save Component",
    shortcut: "mod+alt+s",
  },
  {
    display_name: "删除",
    name: "Delete",
    shortcut: "backspace",
  },
  {
    display_name: "打开沙盒",
    name: "Open playground",
    shortcut: "mod+k",
  },
  {
    display_name: "撤销",
    name: "Undo",
    shortcut: "mod+z",
  },
  {
    display_name: "重做",
    name: "Redo",
    shortcut: "mod+y",
  },
  {
    display_name: "重做",
    name: "Redo Alt",
    shortcut: "mod+shift+z",
  },
  {
    display_name: "组合",
    name: "Group",
    shortcut: "mod+g",
  },
  {
    display_name: "剪切",
    name: "Cut",
    shortcut: "mod+x",
  },
  {
    display_name: "粘贴",
    name: "Paste",
    shortcut: "mod+v",
  },
  {
    display_name: "API",
    name: "API",
    shortcut: "r",
  },
  {
    display_name: "下载",
    name: "Download",
    shortcut: "mod+j",
  },
  {
    display_name: "更新",
    name: "Update",
    shortcut: "mod+u",
  },
  {
    display_name: "冻结路径",
    name: "Freeze Path",
    shortcut: "mod+shift+f",
  },
  {
    display_name: "冻结",
    name: "Freeze",
    shortcut: "mod+shift+f",
  },
  {
    display_name: "共享工作流",
    name: "Flow Share",
    shortcut: "mod+shift+b",
  },
  {
    display_name: "执行",
    name: "Play",
    shortcut: "p",
  },
  {
    display_name: "输出检查",
    name: "Output Inspection",
    shortcut: "o",
  },
  {
    display_name: "工具模式",
    name: "Tool Mode",
    shortcut: "mod+shift+m",
  },
  {
    display_name: "切换侧边栏",
    name: "Toggle Sidebar",
    shortcut: "mod+b",
  },
];

export const DEFAULT_TABLE_ALERT_MSG = `糟糕！当前没有可显示的数据。请稍后再试。`;

export const DEFAULT_TABLE_ALERT_TITLE = "无可用数据";

export const NO_COLUMN_DEFINITION_ALERT_TITLE = "无列定义";

export const NO_COLUMN_DEFINITION_ALERT_DESCRIPTION =
  "此表格没有可用的列定义。";

export const LOCATIONS_TO_RETURN = ["/flow/", "/settings/"];

export const MAX_BATCH_SIZE = 50;

export const MODAL_CLASSES =
  "nopan nodelete nodrag  noflow fixed inset-0 bottom-0 left-0 right-0 top-0 z-50 overflow-auto bg-black/50 backdrop-blur-sm data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0";

export const ALLOWED_IMAGE_INPUT_EXTENSIONS = ["png", "jpg", "jpeg"];

export const componentsToIgnoreUpdate = ["CustomComponent"];

export const FS_ERROR_TEXT =
  "请确保您的文件具有以下扩展名之一：";
export const SN_ERROR_TEXT = ALLOWED_IMAGE_INPUT_EXTENSIONS.join(", ");

export const ERROR_UPDATING_COMPONENT =
  "更新组件时发生意外错误。请重试。";
export const TITLE_ERROR_UPDATING_COMPONENT =
  "更新组件时出错";

export const EMPTY_INPUT_SEND_MESSAGE = "未提供输入消息。";

export const EMPTY_OUTPUT_SEND_MESSAGE = "消息为空。";

export const TABS_ORDER = [
  "运行 curl",
  "Python API",
  "JS API",
  "Python 代码",
  "聊天小部件 HTML",
];

export const DHGATE_PORTAL_AUTH_TOKEN = "portal_auth_token"; // portal auth_token
export const LANGFLOW_ACCESS_TOKEN = "access_token_lf";
export const LANGFLOW_API_TOKEN = "apikey_tkn_lflw";
export const LANGFLOW_AUTO_LOGIN_OPTION = "auto_login_lf";
export const LANGFLOW_REFRESH_TOKEN = "refresh_token_lf";

export const LANGFLOW_ACCESS_TOKEN_EXPIRE_SECONDS = 24 * 60 * 60 - 24 * 60 * 60 * 0.1;
export const LANGFLOW_ACCESS_TOKEN_EXPIRE_SECONDS_ENV =
  Number(process.env?.ACCESS_TOKEN_EXPIRE_SECONDS ?? 60) -
  Number(process.env?.ACCESS_TOKEN_EXPIRE_SECONDS ?? 60) * 0.1;
export const TEXT_FIELD_TYPES: string[] = ["str", "SecretStr"];
export const NODE_WIDTH = 384;
export const NODE_HEIGHT = NODE_WIDTH * 3;

export const SHORTCUT_KEYS = ["cmd", "ctrl", "mod", "alt", "shift"];

export const SERVER_HEALTH_INTERVAL = 10000;
export const REFETCH_SERVER_HEALTH_INTERVAL = 20000;
export const DRAG_EVENTS_CUSTOM_TYPESS = {
  genericnode: "genericNode",
  notenode: "noteNode",
  "text/plain": "text/plain",
};

export const NOTE_NODE_MIN_WIDTH = 324;
export const NOTE_NODE_MIN_HEIGHT = 324;
export const NOTE_NODE_MAX_HEIGHT = 800;
export const NOTE_NODE_MAX_WIDTH = 1000;

export const COLOR_OPTIONS = {
  amber: "hsl(var(--note-amber))",
  neutral: "hsl(var(--note-neutral))",
  rose: "hsl(var(--note-rose))",
  blue: "hsl(var(--note-blue))",
  lime: "hsl(var(--note-lime))",
  transparent: null,
};

export const maxSizeFilesInBytes = 10 * 1024 * 1024; // 10MB in bytes
export const MAX_TEXT_LENGTH = 99999;

export const SEARCH_TABS = ["全部", "工作流", "组件"];
export const PAGINATION_SIZE = 12;
export const PAGINATION_PAGE = 1;

export const STORE_PAGINATION_SIZE = 12;
export const STORE_PAGINATION_PAGE = 1;

export const PAGINATION_ROWS_COUNT = [12, 24, 48, 96];
export const STORE_PAGINATION_ROWS_COUNT = [12, 24, 48, 96];

export const GRADIENT_CLASS =
  "linear-gradient(to right, hsl(var(--background) / 0.3), hsl(var(--background)))";

export const GRADIENT_CLASS_DISABLED =
  "linear-gradient(to right, hsl(var(--muted) / 0.3), hsl(var(--muted)))";

export const RECEIVING_INPUT_VALUE = "接收输入";
export const SELECT_AN_OPTION = "选择一个选项";

export const ICON_STROKE_WIDTH = 1.5;

export const DEFAULT_PLACEHOLDER = "请输入内容...";

export const DEFAULT_TOOLSET_PLACEHOLDER = "用作工具";

export const SAVE_API_KEY_ALERT = "API 密钥已保存";
export const PLAYGROUND_BUTTON_NAME = "测试区";
export const POLLING_MESSAGES = {
  ENDPOINT_NOT_AVAILABLE: "端点不可用",
  STREAMING_NOT_SUPPORTED: "流式传输不支持",
} as const;

export const BUILD_POLLING_INTERVAL = 25;

export const IS_AUTO_LOGIN =
  process?.env?.LANGFLOW_AUTO_LOGIN ||
  String(process?.env?.LANGFLOW_AUTO_LOGIN)?.toLowerCase() !== "false";

export const AUTO_LOGIN_RETRY_DELAY = 2000;
export const AUTO_LOGIN_MAX_RETRY_DELAY = 60000;

export const ALL_LANGUAGES = [
  { value: "en-US", name: "English (US)" },
  { value: "en-GB", name: "English (UK)" },
  { value: "it-IT", name: "Italian" },
  { value: "fr-FR", name: "French" },
  { value: "es-ES", name: "Spanish" },
  { value: "de-DE", name: "German" },
  { value: "ja-JP", name: "Japanese" },
  { value: "pt-BR", name: "Portuguese (Brazil)" },
  { value: "zh-CN", name: "Chinese (Simplified)" },
  { value: "ru-RU", name: "Russian" },
  { value: "ar-SA", name: "Arabic" },
  { value: "hi-IN", name: "Hindi" },
];

export const DEBOUNCE_FIELD_LIST = [
  "SecretStrInput",
  "MessageTextInput",
  "TextInput",
  "MultilineInput",
  "SecretStrInput",
  "IntInput",
  "FloatInput",
  "SliderInput",
];

export const OPENAI_VOICES = [
  { name: "alloy", value: "alloy" },
  { name: "ash", value: "ash" },
  { name: "ballad", value: "ballad" },
  { name: "coral", value: "coral" },
  { name: "echo", value: "echo" },
  { name: "sage", value: "sage" },
  { name: "shimmer", value: "shimmer" },
  { name: "verse", value: "verse" },
];

export const DEFAULT_POLLING_INTERVAL = 5000;
export const DEFAULT_TIMEOUT = 30000;
export const DEFAULT_FILE_PICKER_TIMEOUT = 60000;
export const DISCORD_URL = "https://discord.com/invite/EqksyE2EX9";
export const GITHUB_URL = "https://github.com/langflow-ai/langflow";
export const TWITTER_URL = "https://x.com/langflow_ai";
export const DOCS_URL = "https://docs.langflow.org";
export const DATASTAX_DOCS_URL =
  "https://docs.datastax.com/en/langflow/index.html";

export const UUID_PARSING_ERROR = "uuid_parsing";
