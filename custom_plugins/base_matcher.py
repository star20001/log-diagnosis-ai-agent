# base_matcher.py
from abc import ABC, abstractmethod
from typing import List, Dict
from log_loader import LogLoader

class BaseMatcher(ABC):
    """
    自定义匹配模块抽象基类(接口)
    所有自定义匹配模块需继承此类并实现match方法
    """
    def __init__(self, matcher_name: str):
        self.matcher_name = matcher_name  # 匹配模块名称(用于日志和结果标识)

    @abstractmethod
    def match(
        self,
        tsg_info: Dict,  # TSG结构化信息
        log_loader: LogLoader,  # 日志加载工具
        unit_tests: List[Dict]  # Unit Test结果列表
    ) -> List[str]:
        """
        匹配逻辑实现方法
        :return: 匹配到的下一步TSG文件名列表
        """
        pass