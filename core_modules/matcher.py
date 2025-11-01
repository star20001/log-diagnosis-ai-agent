# matcher.py
import sys
import io
from typing import List, Dict, Tuple, Optional
from langchain.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from log_loader import LogLoader
from custom_plugins.base_matcher import BaseMatcher  # 导入抽象基类

class MultiConditionMatcher:
    """
    多条件匹配器:支持默认匹配模块 + 自定义匹配插件
    默认模块:Python脚本、Unit Test、NLU；自定义模块通过插件注册
    """
    def __init__(self, log_loader: LogLoader):
        self.llm = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0)
        self.log_loader = log_loader
        self.plugins: List[BaseMatcher] = []  # 自定义匹配插件列表

    def register_plugin(self, plugin: BaseMatcher) -> None:
        """
        注册自定义匹配插件
        :param plugin: 实现BaseMatcher接口的自定义匹配模块实例
        """
        if isinstance(plugin, BaseMatcher):
            self.plugins.append(plugin)
            print(f"Registered custom matcher plugin: {plugin.matcher_name}")
        else:
            raise TypeError("Plugin must inherit from BaseMatcher")

    def match_all(
        self,
        tsg_info: Dict,
        unit_tests: List[Dict],
        is_root_tsg: bool
    ) -> Dict[str, List[str]]:
        """
        执行所有匹配(默认模块 + 自定义插件)
        :return: 所有模块的匹配结果(key:模块名,value:匹配到的TSG列表)
        """
        # 1. 执行默认匹配模块
        default_results = self._run_default_matchers(tsg_info, unit_tests, is_root_tsg)
        
        # 2. 执行自定义匹配插件
        plugin_results = self._run_custom_plugins(tsg_info, unit_tests)
        
        # 3. 合并默认结果和插件结果(避免key冲突,插件名前缀加"custom_")
        merged_results = default_results
        for plugin_name, tsg_list in plugin_results.items():
            merged_results[f"custom_{plugin_name}"] = tsg_list
        
        return merged_results

    def _run_default_matchers(
        self,
        tsg_info: Dict,
        unit_tests: List[Dict],
        is_root_tsg: bool
    ) -> Dict[str, List[str]]:
        """执行默认匹配模块:Python、Unit Test、NLU"""
        if is_root_tsg:
            return {
                "python": [],
                "unit_test": self._match_unit_test(tsg_info["unit_test"], unit_tests),
                "nlu": []
            }
        
        return {
            "python": self._match_python(tsg_info["python"], tsg_info["nlu"]["log_names"]),
            "unit_test": self._match_unit_test(tsg_info["unit_test"], unit_tests),
            "nlu": self._match_nlu(tsg_info["nlu"])
        }

    def _run_custom_plugins(
        self,
        tsg_info: Dict,
        unit_tests: List[Dict]
    ) -> Dict[str, List[str]]:
        """执行所有自定义匹配插件,返回插件名和匹配结果"""
        plugin_results = {}
        for plugin in self.plugins:
            try:
                tsg_list = plugin.match(tsg_info, self.log_loader, unit_tests)
                plugin_results[plugin.matcher_name] = tsg_list
                print(f"Custom matcher {plugin.matcher_name} result: {tsg_list}")
            except Exception as e:
                print(f"Custom matcher {plugin.matcher_name} failed: {str(e)}")
                plugin_results[plugin.matcher_name] = []
        return plugin_results

    # ---------------------- 以下为原有默认匹配方法 ----------------------
    def _match_python(self, python_module: Dict, log_names: List[str]) -> List[str]:
        if not python_module["script"] or not python_module["result_map"]:
            return []
        try:
            log_content = self.log_loader.get_log_content(log_names)
            old_stdout = sys.stdout
            sys.stdout = captured_output = io.StringIO()
            exec(python_module["script"], {"log_content": log_content})
            script_result = captured_output.getvalue().strip()
            sys.stdout = old_stdout
            return [python_module["result_map"][script_result]] if script_result in python_module["result_map"] else []
        except Exception as e:
            print(f"⚠️ Python script failed: {str(e)}")
            return []

    def _match_unit_test(self, unit_test_map: Dict, unit_tests: List[Dict]) -> List[str]:
        if not unit_test_map:
            return []
        matched_tsgs = []
        for test in unit_tests:
            if test["result"].lower() == "fail" and test["name"] in unit_test_map:
                matched_tsgs.append(unit_test_map[test["name"]])
        return list(set(matched_tsgs))

    def _match_nlu(self, nlu_info: Dict) -> List[str]:
        scenario_map = nlu_info["scenario_map"]
        log_names = nlu_info["log_names"]
        if not scenario_map or not log_names:
            return []
        log_content = self.log_loader.get_log_content(log_names)
        prompt = ChatPromptTemplate.from_template("""
        Task: Based on the CONTENT OF SPECIFIED LOGS, find the best-matching scenario and return the TSG filename.
        Rules:
        1. Only use information from the "Specified Logs" below.
        2. Only return the TSG filename (e.g., "seedTSG-xxx.md") or "None".
        3. Strictly follow the "Scenario Mapping".

        Scenario Mapping:
        {scenario_map}

        Specified Logs:
        {log_content}
        """)
        scenario_map_str = "\n".join([f"{k} → {v}" for k, v in scenario_map.items()])
        messages = prompt.format_messages(scenario_map=scenario_map_str, log_content=log_content[:2000])
        response = self.llm(messages).content.strip()
        return [response] if response and response != "None" and response in scenario_map.values() else []