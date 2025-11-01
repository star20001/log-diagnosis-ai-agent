# tsg_parser.py
import re
from typing import Dict, List
import markdown_it

class TSGParser:
    """
    TSG解析器:支持根节点仅Unit Test匹配,非根节点解析日志范围+自然语言匹配
    """
    def __init__(self):
        self.md_parser = markdown_it.MarkdownIt()
        self.root_tsg_flag = False  # 是否为根节点TSG(通过是否包含NLU/Python模块判断)

    def parse(self, md_content: str, tsg_filename: str) -> Dict:
        """
        解析TSG内容,区分根节点和非根节点
        :param md_content: TSG的Markdown内容
        :param tsg_filename: TSG文件名(用于判断是否为根节点:rootTSG.md为根节点)
        :return: 结构化TSG信息
        """
        # 1. 判断是否为根节点(文件名含rootTSG,且无NLU/Python模块)
        self.root_tsg_flag = "rootTSG" in tsg_filename.lower()
        if self.root_tsg_flag:
            # 根节点强制仅保留Unit Test模块
            unit_test_block = self._extract_block(md_content, "Unit Test Mapping Module")
            return {
                "python": {"script": "", "result_map": {}},
                "unit_test": self._parse_unit_test_module(unit_test_block),
                "nlu": {"log_names": [], "scenario_map": {}},  # 根节点NLU为空
                "is_leaf": False,
                "issue_description": "",
                "owner_email": ""
            }

        # 2. 非根节点解析(支持NLU+日志范围、Python、Unit Test)
        python_block = self._extract_block(md_content, "Python Script Module")
        unit_test_block = self._extract_block(md_content, "Unit Test Mapping Module")
        nlu_block = self._extract_block(md_content, "English NLU Mapping Module")

        # 判断是否为叶子节点(所有匹配模块均为空)
        is_leaf = not (python_block or unit_test_block or nlu_block)
        issue_desc = ""
        owner_email = ""
        if is_leaf:
            issue_desc = self._extract_block(md_content, "Issue Description") or "No issue description"
            owner_email = self._extract_block(md_content, "Owner Email") or ""

        return {
            "python": self._parse_python_module(python_block),
            "unit_test": self._parse_unit_test_module(unit_test_block),
            "nlu": self._parse_nlu_module(nlu_block),  # 含日志范围和场景映射
            "is_leaf": is_leaf,
            "issue_description": issue_desc,
            "owner_email": owner_email.strip()
        }

    def _extract_block(self, content: str, title: str) -> str:
        """提取Markdown中指定标题的内容"""
        pattern = rf"#{1,6}\s+{title}\s+(.*?)(?=#{1,6}\s+|$)"
        match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
        return match.group(1).strip() if match else ""

    def _parse_python_module(self, block: str) -> Dict:
        """解析Python脚本模块"""
        if not block:
            return {"script": "", "result_map": {}}
        if "Result Mapping:" in block:
            script_part, map_part = block.split("Result Mapping:", 1)
            result_map = {}
            for line in map_part.strip().split("\n"):
                if "→" in line:
                    res, tsg = line.split("→", 1)
                    result_map[res.strip()] = tsg.strip()
            return {"script": script_part.strip(), "result_map": result_map}
        return {"script": block.strip(), "result_map": {}}

    def _parse_unit_test_module(self, block: str) -> Dict:
        """解析Unit Test模块"""
        if not block:
            return {}
        unit_test_map = {}
        for line in block.strip().split("\n"):
            if "→" in line and not line.startswith("日志范围"):  # 排除日志范围行
                test_name, tsg = line.split("→", 1)
                unit_test_map[test_name.strip()] = tsg.strip()
        return unit_test_map

    def _parse_nlu_module(self, block: str) -> Dict:
        """
        解析非根节点的NLU模块:提取“日志范围”和“场景→TSG映射”
        格式要求:第一行为“日志范围:日志1,日志2”,后续为场景映射
        """
        if not block:
            return {"log_names": [], "scenario_map": {}}
        
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        log_names = []
        scenario_map = {}

        # 提取日志范围(第一行固定格式)
        if lines and lines[0].startswith("日志范围:"):
            log_names = [name.strip() for name in lines[0].replace("日志范围:", "").split(",")]
            # 提取场景映射(剩余行)
            for line in lines[1:]:
                if "→" in line:
                    scenario, tsg = line.split("→", 1)
                    scenario_map[scenario.strip()] = tsg.strip()

        return {
            "log_names": log_names,  # 待查询的日志名称列表
            "scenario_map": scenario_map  # 自然语言场景→TSG映射
        }