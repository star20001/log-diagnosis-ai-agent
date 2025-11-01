import os
import tempfile
import concurrent.futures
import requests

def download_logs_parallel(log_urls: list) -> tuple:
    """
    并行下载多个日志文件
    :return: (成功的日志文件列表[(文件名, 内容)], 错误信息列表)
    """
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(log_urls)) as executor:
        # 提交所有下载任务
        futures = [executor.submit(_download_single_log, url) for url in log_urls]
        # 收集结果
        success_logs = []
        errors = []
        for future in concurrent.futures.as_completed(futures):
            log_name, content_or_error = future.result()
            if log_name:
                success_logs.append((log_name, content_or_error))
            else:
                errors.append(content_or_error)
    return success_logs, errors

def _download_single_log(log_url: str) -> tuple:
    """下载单个日志文件(私有工具函数)"""
    try:
        # 发送HTTPS请求下载日志(生产环境建议开启verify=True)
        response = requests.get(log_url, timeout=30, verify=False)
        response.raise_for_status()  # 抛出HTTP错误(4xx/5xx)
        # 提取日志文件名(从URL中解析)
        log_name = log_url.split("/")[-1].split("?")[0]  # 移除URL参数
        return (log_name, response.text)
    except Exception as e:
        return (None, f"日志下载失败({log_url}):{str(e)}")

def save_logs_to_temp(success_logs: list) -> str:
    """
    将下载的日志保存到临时目录
    :return: 临时目录路径
    """
    temp_dir = tempfile.mkdtemp()  # 创建独立临时目录(避免文件冲突)
    for log_name, content in success_logs:
        log_path = os.path.join(temp_dir, log_name)
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(content)
    return temp_dir

def clean_temp_logs(temp_dir: str) -> None:
    """清理临时日志目录(可选,Azure会自动回收)"""
    try:
        import shutil
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
    except Exception as e:
        print(f"清理临时日志失败:{str(e)}")