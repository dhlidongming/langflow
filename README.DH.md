### dhgate新增功能
1. SSO登录，接入内部cas协议的单点登录
2. 筛选某些component不展示在UI中
3. 自定义Dockerfile和entrypoint
4. 增加fast_run接口，api调用或者某些组件调用时，基于此接口可以获得更高的效率（省略了中间结果的存储） 
5. 单点登录时自动获取大模型网关api key，存入变量中 
6. 增加SQL查询的limit环境变量
7. 自定义启动main脚本
8. 接入sentry
9. superuser可以通过pulic文件夹共享flow
10. 支持飞书SSO（OAuth2.0），支持使用飞书user_access_token执行飞书API
11. 启动定时任务，定时刷新飞书user_access_token
12. 管理员支持查看所有用户的flow
13. 添加问答助手
14. 工作流分享功能

### dhgate修改功能：
1. 更改logo
2. 界面和组件汉化
3. 数据库连接池参数优化
4. 修改示例flow
5. 去掉商店、Github等图标
6. Logs界面增加分页（同步到官方main分支）
7. messages界面支持分页（未同步到官方main分支）
8. trace优化：取消单例模式，将langchain的trace合并

### dhgate新增组件：
1. 大模型组件、embedding模型组件
2. 谷歌/百度搜索组件
3. 网页爬虫工具
4. 合并Data工具
5. 向量库检索工具
6. 条件和循环组件，等待组件
7. Github API组件
8. 时间工具
9. Faiss向量库组件
10. Qdrant向量库组件
11. Python脚本组件
12. 飞书文档、Aily应用相关组件

### dhgate修改组件：
1. TextInput组件的requird设置为True
2. 优化API组件
3. 修改SubFlow、RunFlow组件的bug
4. CreateData组件的bug
5. 优化聊天记忆组件的顺序
6. ToolCallingAgent支持required参数
7. TextEmbedder组件支持异步和batch
8. searxng组件使用私有部署url