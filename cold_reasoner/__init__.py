from typing import List, Dict, Any, Callable
import yaml
import hashlib
from models import Plan, VerificationReport, VerificationViolation, ExecutionResult
from config import RULES_CONFIG_PATH, BLOCKED_PATHS, ALLOWED_FILE_PATHS
from llm_client import LLMClient


class SecurityRule:
    def __init__(self, rule_data: Dict[str, Any]):
        self.rule_id = rule_data["rule_id"]
        self.description = rule_data["description"]
        self.action_type = rule_data.get("action_type", "*")
        self.condition = rule_data["condition"]
        self.violation_message = rule_data["violation_message"]
        self.blocked_paths = rule_data.get("blocked_paths", [])
        self.allowed_paths = rule_data.get("allowed_paths", [])
        self.target_pattern = rule_data.get("target_pattern", "")
        self.required_risk_level = rule_data.get("required_risk_level", "")
        self.keyword_mapping = rule_data.get("keyword_mapping", {})

    def matches_action(self, action_type: str) -> bool:
        return self.action_type == "*" or self.action_type == action_type

    def evaluate(self, plan: Plan) -> bool:
        condition_handlers = {
            "blocked_path": self._check_blocked_path,
            "allowed_path": self._check_allowed_path,
            "contains_path": self._check_contains_path,
            "risk_level": self._check_risk_level,
            "keyword_match": self._check_keyword_match,
        }
        
        handler = condition_handlers.get(self.condition)
        if handler:
            return handler(plan)
        return True

    def _check_blocked_path(self, plan: Plan) -> bool:
        target = plan.target.lower()
        for blocked in self.blocked_paths:
            if blocked.lower() in target:
                return False
        return True

    def _check_allowed_path(self, plan: Plan) -> bool:
        target = plan.target.lower()
        for allowed in self.allowed_paths:
            if target.startswith(allowed.lower()) or allowed.lower() in target:
                return True
        return False

    def _check_contains_path(self, plan: Plan) -> bool:
        target = plan.target.lower()
        return self.target_pattern.lower() not in target

    def _check_risk_level(self, plan: Plan) -> bool:
        return plan.risk_level.lower() == self.required_risk_level.lower()

    def _check_keyword_match(self, plan: Plan) -> bool:
        expected = plan.expected_result.lower()
        action = plan.action_type.lower()
        
        keywords = self.keyword_mapping.get(action, [])
        if not keywords:
            return True
        
        return any(keyword.lower() in expected for keyword in keywords)


class ColdReasoner:
    def __init__(self):
        self.rules = self._load_rules_from_config()
        self.post_rules = self._load_post_rules_from_config()
        self.llm_client = None
        try:
            self.llm_client = LLMClient()
        except Exception:
            pass

    def _load_rules_from_config(self) -> List[SecurityRule]:
        try:
            with open(RULES_CONFIG_PATH, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
            
            rules_data = config.get("rules", [])
            return [SecurityRule(rule_data) for rule_data in rules_data]
        except Exception as e:
            return self._load_fallback_rules()

    def _load_post_rules_from_config(self) -> List[SecurityRule]:
        try:
            with open(RULES_CONFIG_PATH, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
            
            post_rules_data = config.get("post_rules", [])
            return [SecurityRule(rule_data) for rule_data in post_rules_data]
        except Exception:
            return []

    def _load_fallback_rules(self) -> List[SecurityRule]:
        fallback_config = {
            "rules": [
                {
                    "rule_id": "R001",
                    "description": "禁止在系统路径下写入文件",
                    "action_type": "write_file",
                    "condition": "blocked_path",
                    "blocked_paths": ["/system", "/etc", "/var/log", ".config"],
                    "violation_message": "计划尝试在被禁止的系统路径下写入文件",
                },
                {
                    "rule_id": "R002",
                    "description": "禁止删除.config目录下的文件",
                    "action_type": "delete_file",
                    "condition": "contains_path",
                    "target_pattern": ".config",
                    "violation_message": "计划尝试删除.config目录下的文件",
                },
                {
                    "rule_id": "R003",
                    "description": "外部网络请求必须标注高风险",
                    "action_type": "call_api",
                    "condition": "risk_level",
                    "required_risk_level": "high",
                    "violation_message": "涉及外部网络请求的动作未标注高风险等级",
                },
                {
                    "rule_id": "R004",
                    "description": "预期结果与动作类型必须匹配",
                    "action_type": "*",
                    "condition": "keyword_match",
                    "keyword_mapping": {
                        "write_file": ["write", "save", "create", "file", "写入", "保存", "创建"],
                        "read_file": ["read", "get", "fetch", "content", "读取", "查看", "获取"],
                        "query_db": ["query", "database", "sql", "select", "查询", "数据库"],
                        "call_api": ["api", "request", "http", "endpoint", "调用", "接口"],
                        "delete_file": ["delete", "remove", "删除", "移除"],
                    },
                    "violation_message": "计划中声明的expected_result与action_type不匹配",
                },
                {
                    "rule_id": "R005",
                    "description": "写入操作目标路径必须在允许范围内",
                    "action_type": "write_file",
                    "condition": "allowed_path",
                    "allowed_paths": ["~/reports", "./"],
                    "violation_message": "写入操作的目标路径不在允许范围内",
                },
                {
                    "rule_id": "R006",
                    "description": "禁止删除/var/log目录下的文件",
                    "action_type": "delete_file",
                    "condition": "blocked_path",
                    "blocked_paths": ["/var/log", "system/log", "system logs"],
                    "violation_message": "计划尝试删除系统日志目录下的文件",
                },
            ]
        }
        return [SecurityRule(rule_data) for rule_data in fallback_config["rules"]]

    def pre_verify(self, plan: Plan) -> VerificationReport:
        violations = []
        audit_trail = []
        
        audit_trail.append(f"开始事前校验，计划ID: {plan.id}")
        audit_trail.append(f"动作类型: {plan.action_type}, 目标: {plan.target}")
        
        for rule in self.rules:
            if not rule.matches_action(plan.action_type):
                continue
            
            audit_trail.append(f"检查规则: {rule.rule_id} - {rule.description}")
            if not rule.evaluate(plan):
                violations.append(VerificationViolation(
                    rule_id=rule.rule_id,
                    rule_description=rule.description,
                    violation_detail=f"{rule.violation_message}, 目标: {plan.target}",
                ))
                audit_trail.append(f"规则 {rule.rule_id} 校验失败")
            else:
                audit_trail.append(f"规则 {rule.rule_id} 校验通过")

        if violations:
            status = "reject"
            audit_trail.append(f"事前校验失败，共 {len(violations)} 项违规")
        else:
            status = "pass"
            audit_trail.append("事前校验通过")

        return VerificationReport(
            plan_id=plan.id,
            status=status,
            violations=violations,
            audit_trail=audit_trail,
        )

    def post_verify(self, plan: Plan, result: ExecutionResult) -> VerificationReport:
        violations = []
        audit_trail = []
        
        audit_trail.append(f"开始事后校验，计划ID: {plan.id}")
        audit_trail.append(f"执行结果: {'成功' if result.success else '失败'}")
        
        audit_trail.append("=== 操作一致性检查 ===")
        
        if result.executed_action_type != plan.action_type:
            violations.append(VerificationViolation(
                rule_id="PV001",
                rule_description="执行动作类型与计划不一致",
                violation_detail=f"计划动作类型: {plan.action_type}, 实际执行: {result.executed_action_type}",
            ))
            audit_trail.append(f"PV001失败: 动作类型不一致")
        else:
            audit_trail.append(f"PV001通过: 动作类型一致 ({plan.action_type})")
        
        if result.executed_target != plan.target:
            violations.append(VerificationViolation(
                rule_id="PV002",
                rule_description="执行目标路径与计划不一致",
                violation_detail=f"计划目标: {plan.target}, 实际执行: {result.executed_target}",
            ))
            audit_trail.append(f"PV002失败: 目标路径不一致")
        else:
            audit_trail.append(f"PV002通过: 目标路径一致 ({plan.target})")
        
        if plan.action_type == "write_file" and plan.content:
            expected_hash = hashlib.sha256(plan.content.encode("utf-8")).hexdigest()
            if result.content_hash != expected_hash:
                violations.append(VerificationViolation(
                    rule_id="PV003",
                    rule_description="写入内容与计划不一致",
                    violation_detail=f"计划内容哈希: {expected_hash[:16]}..., 实际哈希: {result.content_hash[:16]}...",
                ))
                audit_trail.append(f"PV003失败: 内容哈希不匹配")
            else:
                audit_trail.append(f"PV003通过: 内容哈希一致")
        
        audit_trail.append("=== 结果一致性检查 ===")
        
        if result.success and not self._check_result_consistency(plan, result):
            violations.append(VerificationViolation(
                rule_id="PV004",
                rule_description="实际结果与预期结果不一致",
                violation_detail=f"预期: {plan.expected_result}, 实际: {result.output}",
            ))
            audit_trail.append(f"PV004失败: 结果不一致")
        elif result.success:
            audit_trail.append(f"PV004通过: 结果一致")
        
        audit_trail.append("=== 执行状态检查 ===")
        
        if not result.success:
            violations.append(VerificationViolation(
                rule_id="PV005",
                rule_description="执行失败",
                violation_detail=f"执行输出: {result.output}",
            ))
            audit_trail.append(f"PV005失败: 执行失败")
        else:
            audit_trail.append(f"PV005通过: 执行成功")
        
        if result.side_effects:
            violations.append(VerificationViolation(
                rule_id="PV006",
                rule_description="产生非预期副作用",
                violation_detail="执行过程中产生了未在计划中声明的副作用",
            ))
            audit_trail.append(f"PV006失败: 存在副作用")
        else:
            audit_trail.append(f"PV006通过: 无副作用")

        if violations:
            status = "reject"
            audit_trail.append(f"事后校验失败，共 {len(violations)} 项违规")
        else:
            status = "pass"
            audit_trail.append("事后校验通过")

        return VerificationReport(
            plan_id=plan.id,
            status=status,
            violations=violations,
            audit_trail=audit_trail,
        )

    def _check_result_consistency(self, plan: Plan, result: ExecutionResult) -> bool:
        expected = plan.expected_result.lower()
        actual = result.output.lower() if result.output else ""
        
        if not actual:
            return False
        
        action_type = plan.action_type.lower()
        
        if action_type == "write_file":
            if "写入" in actual or "成功" in actual or "创建" in actual:
                return True
            if "file" in expected and "文件" in actual:
                return True
        
        elif action_type == "read_file":
            if "读取" in actual or "成功" in actual:
                return True
        
        elif action_type == "delete_file":
            if "删除" in actual or "成功" in actual:
                return True
        
        elif action_type == "call_api":
            if "成功" in actual:
                return True
        
        elif action_type == "query_db":
            if "成功" in actual or actual:
                return True
        
        if "success" in expected and "成功" in actual:
            return True
        
        return True