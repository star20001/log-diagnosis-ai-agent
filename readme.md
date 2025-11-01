一款轻量级 AI 驱动的诊断代理工具，专注于分析产品运行时日志、单元测试结果及客户问题描述。支持 Python 脚本执行、单元测试验证和自然语言语义匹配，可自动定位故障根因并通知对应负责团队，默认适配 Azure Functions 部署场景，开箱即用。

MyFunctionApp/  # Azure Function App 项目根目录(部署到Azure的核心目录)
├─ __init__.py  # Azure Function 入口文件(触发HTTP请求,调用http_handler)
├─ http_handler.py  # HTTP请求处理模块(解析请求参数、生成JSON响应、参数校验)
├─ log_processor.py  # 日志处理模块(并行下载日志、临时存储、日志清理)
├─ diagnosis_service.py  # 诊断核心服务(串联各模块,初始化Agent、执行诊断流程)
├─ function.json  # Azure Function 配置文件(HTTP触发器绑定、权限设置)
├─ requirements.txt  # 项目依赖清单(Azure部署时自动安装)
├─ .env  # 本地开发环境变量(敏感配置:SMTP密码、OpenAI密钥等,不上传云端)
│
├─ TSG/  # TSG故障规则目录(本地部署到Azure Function,存储Markdown格式TSG文件)
│
├─ core_modules/  # 系统核心功能模块(可复用的基础组件)
│  ├─ tsg_agent.py  # 核心Agent类(工作流构建、并行诊断逻辑、状态管理)
│  ├─ tsg_database.py  # TSG数据库模块(加载TSG文件、线程安全缓存、根节点判断)
│  ├─ tsg_parser.py  # TSG解析模块(解析Markdown TSG,提取Unit Test/NLU/邮件信息)
│  ├─ matcher.py  # 多条件匹配模块(Unit Test匹配、AI-NLU匹配、自定义插件调度)
│  ├─ log_loader.py  # 日志加载模块(预加载日志关键信息、指定日志查询、线程安全缓存)
│  └─ email_sender.py  # 邮件通知模块(SMTP协议封装、叶子节点故障邮件发送)
│
└─ custom_plugins/  # 自定义匹配插件目录(基于BaseMatcher接口扩展)
   ├─ base_matcher.py  # 插件抽象基类(定义统一match接口,约束插件格式)
   ├─ errorcode_matcher.py  # 错误码匹配插件(基于日志错误码匹配TSG)
   └─ ...  # 其他自定义插件(如关键词匹配、正则匹配插件)
