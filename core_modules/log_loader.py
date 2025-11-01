# log_loader.py
import os
import threading
from typing import Dict, List

class LogLoader:
    """线程安全的日志加载工具:预加载关键信息+缓存查询结果"""
    def __init__(self, log_dir: str = "my/logs/"):
        self.log_dir = log_dir
        self.log_cache: Dict[str, str] = {}  # {日志名称: 关键信息}
        self.query_cache: Dict[str, str] = {}  # {日志名称列表字符串: 合并结果}
        self.log_list: List[str] = self._get_all_log_names()
        # 线程锁:保证缓存操作(读/写)的原子性
        self.cache_lock = threading.Lock()

    def _get_all_log_names(self) -> List[str]:
        if not os.path.exists(self.log_dir):
            raise FileNotFoundError(f"Log directory not found: {self.log_dir}")
        return [f for f in os.listdir(self.log_dir) if f.endswith(".log")]

    def preload_log_key_info(self) -> None:
        """预加载所有日志的关键信息(线程安全)"""
        with self.cache_lock:  # 加锁避免多线程同时修改log_cache
            for log_name in self.log_list:
                log_path = os.path.join(self.log_dir, log_name)
                try:
                    with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
                        key_lines = [line for line in f if any(kw in line for kw in ["ERROR", "WARN", "FATAL"])]
                        self.log_cache[log_name] = "\n".join(key_lines)
                except Exception as e:
                    print(f"Failed to preload log {log_name}: {str(e)}")
                    self.log_cache[log_name] = f"⚠️ Log load failed: {str(e)}"
        print(f"Preloaded key info for {len(self.log_cache)} logs (thread-safe)")

    def get_log_content(self, log_names: List[str]) -> str:
        """
        获取指定日志的合并内容(线程安全,带查询缓存)
        :param log_names: 日志名称列表
        :return: 合并后的关键信息
        """
        # 生成查询缓存的key(列表转字符串,保证唯一性)
        query_key = ",".join(sorted(log_names))  # 排序避免["A","B"]和["B","A"]视为不同key

        # 1. 先查查询缓存,命中则直接返回
        with self.cache_lock:
            if query_key in self.query_cache:
                return self.query_cache[query_key]

        # 2. 缓存未命中,生成合并结果
        merged_content = []
        with self.cache_lock:  # 加锁读取log_cache
            for log_name in log_names:
                if log_name not in self.log_cache:
                    merged_content.append(f"⚠️ Log not found: {log_name}")
                    continue
                merged_content.append(f"=== Log: {log_name} ===\n{self.log_cache[log_name]}")
        merged_result = "\n\n".join(merged_content)

        # 3. 写入查询缓存(线程安全)
        with self.cache_lock:
            self.query_cache[query_key] = merged_result

        return merged_result