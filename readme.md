# log-diagnosis-ai-agent

一款轻量级 AI 驱动的日志诊断代理工具，专注于**产品故障自动定位与根因分析**。通过整合 Python 脚本执行、单元测试验证和自然语言语义匹配能力，实现 “客户问题描述 + 运行日志 + 单元测试” 到 “故障根因 + 负责人通知” 的全自动化闭环，默认适配 Azure Functions 无服务器部署，开箱即用。

## 一、项目核心价值

解决企业级产品故障排查的 3 大痛点：



1. **人工排查效率低**：无需运维 / 开发逐行分析日志，AI 自动提取关键信息并匹配故障规则；

2. **客户问题响应慢**：客户反馈问题后，工具分钟级输出诊断结果并通知对应负责人；

3. **规则复用性差**：通过 TSG（故障诊断规则）文件沉淀故障经验，新问题可快速转化为自动化规则。

## 二、技术栈



* **核心语言**：Python 3.9+

* **工作流框架**：LangGraph（状态机驱动诊断流程）

* **自然语言处理**：Scikit-learn（TF-IDF 语义匹配）、支持扩展 LLM（如 GPT-3.5/4）

* **部署环境**：Azure Functions（无服务器架构，低运维成本）

* **依赖管理**：`requirements.txt` 统一管理第三方库

## 三、整体代码框架

项目采用模块化设计，目录结构清晰，各模块职责单一，便于扩展和维护。



```
log-diagnosis-ai-agent/

├─ # 1. Azure Functions 部署根目录（核心入口）

├─ \_\_init\_\_.py               # Azure Function 入口文件，绑定HTTP触发器

├─ http\_handler.py           # HTTP请求处理：参数校验、响应生成、异常捕获

├─ diagnosis\_service.py      # 诊断流程调度：串联日志下载、Agent初始化、结果返回

├─ log\_processor.py          # 日志处理：并行下载日志、临时存储、清理

│

├─ # 2. 配置与依赖文件

├─ function.json             # Azure Function 配置：HTTP触发器规则、权限等级

├─ requirements.txt          # 项目依赖清单：LangGraph、Azure SDK、Scikit-learn等

├─ .env                      # 本地开发环境变量：SMTP密码、OpenAI密钥（不上传GitHub）

├─ .gitignore                # Git忽略文件：虚拟环境、.env、日志文件等

│

├─ # 3. 核心功能模块（诊断逻辑核心）

├─ core\_modules/

│  ├─ tsg\_agent.py           # 诊断代理：LangGraph工作流构建、节点流转控制

│  ├─ tsg\_database.py        # TSG规则管理：加载TSG文件、按ID/症状搜索规则

│  ├─ tsg\_matcher.py         # 匹配核心：Python脚本执行、Unit Test验证、NLP语义匹配

│  ├─ log\_loader.py          # 日志加载：预提取日志关键信息（ERROR/WARN）、缓存管理

│  ├─ email\_sender.py        # 邮件通知：SMTP协议封装、故障结果自动发送

│  └─ script\_executor.py     # 脚本执行器：安全执行TSG中的Python脚本、结果解析

│

├─ # 4. TSG故障规则目录（可自定义扩展）

├─ TSG/ (示例)

│  ├─ rootTSG.md             # 根节点TSG：诊断流程入口，匹配全局故障场景

│  ├─ branchTSG-service.md   # 分支TSG：服务启动类故障规则

│  ├─ branchTSG-db.md        # 分支TSG：数据库连接类故障规则

│  ├─ seedTSG-memory.md      # 叶子TSG：内存溢出故障（含负责人邮箱）

│  └─ seedTSG-timeout.md     # 叶子TSG：网络超时故障（含负责人邮箱）

│

└─ # 5. 文档

└─ README.md                 # 项目说明文档（当前文件）
```

> （注：文档部分内容可能由 AI 生成）