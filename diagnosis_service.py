import os
import tempfile
from dotenv import load_dotenv
from tsg_agent import TSGAgent
from email_sender import EmailSender
from custom_plugins.errorcode_matcher import ErrorCodeMatcher
from log_processor import download_logs_parallel, save_logs_to_temp, clean_temp_logs

# 全局Agent实例(复用避免重复初始化)
_global_agent = None
_global_email_sender = None

def init_agent(log_dir: str = None) -> TSGAgent:
    """初始化TSG Agent(单例模式)"""
    global _global_agent, _global_email_sender
    if _global_agent is None:
        # 加载环境变量(Azure配置)
        load_dotenv()
        # 初始化邮件发送器
        _global_email_sender = EmailSender(
            smtp_server=os.getenv("SMTP_SERVER", "smtp.qq.com"),
            smtp_port=int(os.getenv("SMTP_PORT", 465)),
            sender_email=os.getenv("SENDER_EMAIL"),
            sender_password=os.getenv("SENDER_PASSWORD")
        )
        # 初始化Agent
        _global_agent = TSGAgent(
            tsg_dir=os.getenv("TSG_DIR", "./TSG"),  # TSG本地路径
            log_dir=log_dir or tempfile.gettempdir(),  # 日志目录(默认临时目录)
            email_sender=_global_email_sender,
            max_workers=4  # 并行线程数
        )
        # 注册自定义插件
        _global_agent.matcher.register_plugin(ErrorCodeMatcher())
    return _global_agent

def run_diagnosis(log_urls: list, unit_tests: list) -> dict:
    """
    执行完整诊断流程:下载日志→保存→诊断→清理
    :return: 诊断结果字典
    """
    try:
        # 1. 并行下载日志
        success_logs, errors = download_logs_parallel(log_urls)
        if errors:
            return {"status": "error", "message": "部分日志下载失败", "details": errors}

        # 2. 保存日志到临时目录
        temp_dir = save_logs_to_temp(success_logs)

        # 3. 初始化Agent(指定临时日志目录)
        agent = init_agent(log_dir=temp_dir)
        # 刷新日志缓存(加载新下载的日志)
        agent.log_loader.preload_log_key_info()

        # 4. 执行诊断
        diagnosis_history = agent.run_diagnosis(unit_tests=unit_tests)

        # 5. 清理临时日志(可选,Azure会自动回收)
        clean_temp_logs(temp_dir)

        return {
            "status": "success",
            "history": diagnosis_history,
            "message": "诊断完成"
        }
    except Exception as e:
        return {"status": "error", "message": f"诊断失败:{str(e)}"}