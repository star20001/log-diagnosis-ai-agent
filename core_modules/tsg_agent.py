# tsg_agent.py
from typing import Dict, List, Any, Optional
import concurrent.futures
from langgraph.graph import Graph
from tsg_database import TSGDatabase
from matcher import MultiConditionMatcher
from email_sender import EmailSender
from log_loader import LogLoader

class TSGAgent:
    """支持多TSG并行分析 + 自定义匹配模块的诊断Agent"""
    def __init__(
        self,
        tsg_dir: str = "my/TSG/",
        log_dir: str = "my/logs/",
        email_sender: Optional[EmailSender] = None,
        max_workers: int = 4  # 并行线程数(建议设为CPU核心数,如4/8)
    ):
        self.tsg_db = TSGDatabase(tsg_dir)
        self.log_loader = LogLoader(log_dir)
        self.matcher = MultiConditionMatcher(self.log_loader)  # 支持自定义插件
        self.email_sender = email_sender
        self.graph = self._build_workflow()
        self.max_workers = max_workers  # 线程池最大线程数

        # 初始化:预加载日志关键信息
        self.log_loader.preload_log_key_info()

    def _build_workflow(self) -> Graph:
        """构建工作流:匹配节点 → 分析节点"""
        workflow = Graph()
        workflow.add_node("match_conditions", self._match_conditions_node)
        workflow.add_node("analyze_next", self._analyze_next_node)
        workflow.add_edge("match_conditions", "analyze_next")
        workflow.set_entry_point("match_conditions")
        return workflow.compile()

    def _match_conditions_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """匹配条件节点(逻辑不变,适配线程安全的TSG/日志工具)"""
        current_tsg_id = state["current_tsg_id"]
        unit_tests = state["unit_tests"]
        history = state["history"].copy()

        current_tsg = self.tsg_db.get_tsg(current_tsg_id)
        if not current_tsg:
            history.append(f"❌ Failed to load TSG: {current_tsg_id}")
            return self._update_state(state, history, [], None)

        history.append(f"🔍 Analyzing TSG: {current_tsg_id}")
        is_root = self.tsg_db.is_root_tsg(current_tsg_id)
        if is_root:
            history.append("   Root TSG: Only Unit Test matching is enabled")

        # 执行所有匹配(默认模块 + 自定义插件)
        match_results = self.matcher.match_all(
            tsg_info=current_tsg,
            unit_tests=unit_tests,
            is_root_tsg=is_root
        )

        # 收集下一步TSG(去重)
        next_tsg_ids = list(set(
            # 合并默认模块和自定义插件的结果
            sum(match_results.values(), [])  # 所有模块的TSG列表扁平化成一维列表
        ))

        # 记录匹配结果
        history.append(f"   Match results: {match_results}")
        return self._update_state(state, history, next_tsg_ids, current_tsg)

    def _analyze_next_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """分析下一步节点(多TSG并行分析)"""
        current_tsg = state["current_tsg"]
        next_tsg_ids = state["next_tsg_ids"]
        history = state["history"].copy()

        # 叶子节点处理:发送邮件
        if current_tsg and current_tsg.get("is_leaf", False):
            issue_desc = current_tsg["issue_description"]
            owner_email = current_tsg["owner_email"]
            history.append(f"✅ Root cause identified: {issue_desc}")

            if self.email_sender and owner_email:
                self.email_sender.send(
                    recipient=owner_email,
                    subject=issue_desc,
                    content="\n".join(history)
                )
            elif not owner_email:
                history.append("⚠️ No owner email for leaf node, skip notification")
            return self._update_state(state, history, [], None)

        # 无下一步TSG:终止流程
        if not next_tsg_ids:
            history.append("❌ No next TSGs found, diagnosis terminated")
            return self._update_state(state, history, [], None)

        # 多TSG并行分析:用线程池执行
        history.append(f"🚀 Starting parallel analysis for {len(next_tsg_ids)} TSGs")
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 为每个下一步TSG创建任务
            futures = []
            for tsg_id in next_tsg_ids:
                # 传递当前历史的副本,避免线程间历史记录混乱
                task_history = history.copy()
                task_history.append(f"\n📌 Analyzing TSG in parallel: {tsg_id}")
                # 提交任务到线程池
                future = executor.submit(
                    self._run_tsg_analysis,  # 子任务执行函数
                    tsg_id=tsg_id,
                    unit_tests=state["unit_tests"],
                    initial_history=task_history
                )
                futures.append(future)

            # 等待所有并行任务完成,合并结果(历史记录)
            for future in concurrent.futures.as_completed(futures):
                try:
                    sub_history = future.result()
                    history.extend(sub_history)  # 合并子任务的历史到主历史
                except Exception as e:
                    history.append(f"⚠️ Parallel task failed: {str(e)}")

        return self._update_state(state, history, next_tsg_ids, current_tsg)

    def _run_tsg_analysis(self, tsg_id: str, unit_tests: List[Dict], initial_history: List[str]) -> List[str]:
        """
        并行子任务:分析单个下一步TSG
        :return: 子任务的诊断历史
        """
        try:
            # 调用工作流分析当前TSG
            result = self.graph.invoke({
                "current_tsg_id": tsg_id,
                "unit_tests": unit_tests,
                "history": initial_history
            })
            return result["history"]
        except Exception as e:
            return [f"❌ Failed to analyze TSG {tsg_id} in parallel: {str(e)}"]

    def _update_state(self, state: Dict, history: List[str], next_tsg_ids: List[str], current_tsg: Optional[Dict]) -> Dict:
        """更新工作流状态"""
        return {
            "current_tsg_id": state["current_tsg_id"],
            "unit_tests": state["unit_tests"],
            "history": history,
            "next_tsg_ids": next_tsg_ids,
            "current_tsg": current_tsg
        }

    def run_diagnosis(self, unit_tests: List[Dict[str, str]]) -> List[str]:
        """启动诊断流程(从根节点开始)"""
        self.tsg_db.load_root_tsg()
        result = self.graph.invoke({
            "current_tsg_id": self.tsg_db.root_tsg_id,
            "unit_tests": unit_tests,
            "history": []
        })
        return result["history"]