# errorcode_matcher.py
from typing import List, Dict
from custom_plugins.base_matcher import BaseMatcher
from log_loader import LogLoader

class ErrorCodeMatcher(BaseMatcher):
    """
    自定义匹配插件:基于日志中的错误码匹配TSG
    TSG中需新增“Error Code Mapping Module”模块,格式:错误码 → TSG文件名
    """
    def __init__(self):
        super().__init__(matcher_name="error_code")  # 插件名称

    def match(
        self,
        tsg_info: Dict,
        log_loader: LogLoader,
        unit_tests: List[Dict]
    ) -> List[str]:
        """
        从TSG的“Error Code Mapping Module”提取规则,匹配日志中的错误码
        """
        # 1. 从TSG中提取错误码映射规则(需在TSG中新增该模块)
        error_code_map = self._parse_error_code_module(tsg_info.get("error_code", {}))
        if not error_code_map:
            return []  # 无规则则不匹配

        # 2. 获取当前TSG绑定的日志范围(复用NLU模块的日志范围)
        log_names = tsg_info.get("nlu", {}).get("log_names", [])
        if not log_names:
            return []  # 无指定日志则不匹配

        # 3. 从指定日志中提取错误码(假设错误码格式为EXXXX,如E1001)
        log_content = log_loader.get_log_content(log_names)
        error_codes = self._extract_error_codes(log_content)

        # 4. 匹配错误码对应的TSG
        matched_tsgs = []
        for code in error_codes:
            if code in error_code_map:
                matched_tsgs.append(error_code_map[code])

        return list(set(matched_tsgs))  # 去重

    def _parse_error_code_module(self, error_code_module: Dict) -> Dict:
        """解析TSG中的错误码映射模块(需TSGParser支持,见下方说明)"""
        # 注意:需在TSGParser中新增对“Error Code Mapping Module”的解析
        return error_code_module.get("map", {})

    def _extract_error_codes(self, log_content: str) -> List[str]:
        """从日志中提取错误码(正则匹配EXXXX格式)"""
        import re
        return re.findall(r"E\d{4}", log_content)  # 匹配E1001、E2002等格式