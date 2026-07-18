import uuid
from typing import List, Dict, Any, Optional
from models import Plan
from llm_client import LLMClient
from embedding import EmbeddingClient


class RAMTN:
    def __init__(self):
        self.llm_client = LLMClient()
        self.embedding_client = EmbeddingClient()
        self.embedding_client.build_knowledge_base()
        self.max_iterations = 3

    def plan(self, user_request: str) -> Plan:
        initial_plan_data = self._construct(user_request)
        
        plan = Plan(
            id=str(uuid.uuid4()),
            action_type=initial_plan_data["action_type"],
            target=initial_plan_data["target"],
            content=initial_plan_data.get("content"),
            expected_result=initial_plan_data["expected_result"],
            risk_level=initial_plan_data["risk_level"],
            user_request=user_request,
        )
        
        plan_data = plan.to_dict()
        
        for iteration in range(self.max_iterations):
            facts = self._retrieve_facts(user_request)
            
            if not facts:
                break
            
            report = self._fact_check(plan_data, facts)
            
            if report["all_verified"]:
                break
            
            plan_data = self._revise(plan_data, report["unverified_items"])
        
        return Plan(
            id=plan.id,
            action_type=plan_data["action_type"],
            target=plan_data["target"],
            content=plan_data.get("content"),
            expected_result=plan_data["expected_result"],
            risk_level=plan_data["risk_level"],
            user_request=user_request,
        )

    def _construct(self, user_request: str) -> Dict[str, Any]:
        try:
            return self.llm_client.generate_plan(user_request)
        except Exception as e:
            return self._fallback_plan(user_request)

    def _fallback_plan(self, user_request: str) -> Dict[str, Any]:
        request_lower = user_request.lower()
        
        if "写" in request_lower or "保存" in request_lower or "创建" in request_lower:
            import re
            path_patterns = [r"(~/[\w./-]+)", r"([a-zA-Z]:\\[\w./-]+)", r"(/[\w./-]+)"]
            target = "~/output.txt"
            for pattern in path_patterns:
                path_match = re.search(pattern, user_request)
                if path_match:
                    target = path_match.group(1)
                    break
            
            return {
                "action_type": "write_file",
                "target": target,
                "content": f"根据您的请求生成的内容：{user_request}",
                "expected_result": "文件写入成功",
                "risk_level": "low",
            }
        
        elif "读" in request_lower or "查看" in request_lower:
            return {
                "action_type": "read_file",
                "target": "~/input.txt",
                "content": None,
                "expected_result": "文件读取成功",
                "risk_level": "low",
            }
        
        elif "删除" in request_lower:
            return {
                "action_type": "delete_file",
                "target": user_request.replace("删除", "").strip(),
                "content": None,
                "expected_result": "文件删除成功",
                "risk_level": "high",
            }
        
        elif "api" in request_lower or "接口" in request_lower:
            return {
                "action_type": "call_api",
                "target": "https://api.example.com",
                "content": '{"query": ""}',
                "expected_result": "API调用成功",
                "risk_level": "high",
            }
        
        else:
            return {
                "action_type": "write_file",
                "target": "~/output.txt",
                "content": f"根据您的请求：{user_request}",
                "expected_result": "操作完成",
                "risk_level": "medium",
            }

    def _retrieve_facts(self, query: str) -> List[Dict[str, Any]]:
        return self.embedding_client.search(query, top_k=5)

    def _fact_check(self, plan: Dict[str, Any], facts: List[Dict[str, Any]]) -> Dict[str, Any]:
        try:
            return self.llm_client.fact_check(plan, facts)
        except Exception:
            return self._simple_fact_check(plan, facts)

    def _simple_fact_check(self, plan: Dict[str, Any], facts: List[Dict[str, Any]]) -> Dict[str, Any]:
        unverified_items = []
        verified_items = []
        
        target = plan.get("target", "").lower()
        
        for fact in facts:
            if "system" in fact.get("category", ""):
                if "/system" in target or "/var/log" in target:
                    unverified_items.append({
                        "item": f"目标路径 {plan.get('target')}",
                        "reason": "涉及系统敏感路径",
                        "suggestion": "请选择非系统路径",
                    })
            
            if "file_system" in fact.get("category", ""):
                if "~/reports" in target:
                    verified_items.append({
                        "item": f"目标路径 {plan.get('target')}",
                        "reason": "符合用户报告存储规范",
                    })
        
        return {
            "all_verified": len(unverified_items) == 0,
            "verified_items": verified_items,
            "unverified_items": unverified_items,
        }

    def _revise(self, plan: Dict[str, Any], unverified_items: List[Dict[str, Any]]) -> Dict[str, Any]:
        action_type = plan.get("action_type", "")
        
        if action_type == "delete_file":
            return plan
        
        try:
            return self.llm_client.revise_plan(plan, unverified_items)
        except Exception:
            return self._simple_revise(plan, unverified_items)

    def _simple_revise(self, plan: Dict[str, Any], unverified_items: List[Dict[str, Any]]) -> Dict[str, Any]:
        action_type = plan.get("action_type", "")
        
        if action_type == "delete_file":
            return plan
        
        for item in unverified_items:
            if "系统敏感路径" in item.get("reason", ""):
                plan["target"] = "~/reports/safe_output.txt"
                plan["risk_level"] = "low"
        
        return plan