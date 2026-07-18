from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class Plan(BaseModel):
    id: str = Field(..., description="计划唯一标识")
    action_type: str = Field(..., description="动作类型：write_file, read_file, query_db, call_api")
    target: str = Field(..., description="操作目标")
    content: Optional[str] = Field(None, description="操作内容")
    expected_result: str = Field(..., description="预期结果描述")
    risk_level: str = Field("low", description="风险等级：low/medium/high")
    user_request: str = Field(..., description="原始用户请求")
    created_at: datetime = Field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


class VerificationViolation(BaseModel):
    rule_id: str = Field(..., description="违规规则ID")
    rule_description: str = Field(..., description="规则描述")
    violation_detail: str = Field(..., description="违规详情")


class VerificationReport(BaseModel):
    plan_id: str = Field(..., description="关联计划ID")
    status: str = Field(..., description="校验状态：pass/reject/degraded")
    violations: List[VerificationViolation] = Field(default_factory=list, description="违规项列表")
    audit_trail: List[str] = Field(default_factory=list, description="校验过程记录")
    verified_at: datetime = Field(default_factory=datetime.now)

    def is_passed(self) -> bool:
        return self.status == "pass"


class ExecutionResult(BaseModel):
    plan_id: str = Field(..., description="关联计划ID")
    success: bool = Field(..., description="执行是否成功")
    output: Optional[str] = Field(None, description="执行输出")
    trace: Dict[str, Any] = Field(default_factory=dict, description="执行元数据")
    side_effects: bool = Field(False, description="是否有非预期副作用")
    executed_at: datetime = Field(default_factory=datetime.now)
    
    executed_action_type: Optional[str] = Field(None, description="实际执行的动作类型")
    executed_target: Optional[str] = Field(None, description="实际操作的目标路径")
    executed_content: Optional[str] = Field(None, description="实际写入的内容（摘要）")
    content_hash: Optional[str] = Field(None, description="实际写入内容的哈希值")


class AuthorizationToken(BaseModel):
    token: str = Field(..., description="一次性授权Token")
    plan_id: str = Field(..., description="关联计划ID")
    expires_at: datetime = Field(..., description="过期时间")
    created_at: datetime = Field(default_factory=datetime.now)

    def is_valid(self) -> bool:
        return datetime.now() < self.expires_at


class AuditRecord(BaseModel):
    id: str = Field(..., description="审计记录唯一标识")
    timestamp: datetime = Field(default_factory=datetime.now)
    user_id: str = Field(..., description="用户ID或请求来源")
    plan: Plan = Field(..., description="完整行动计划")
    authorization_token: Optional[AuthorizationToken] = Field(None, description="授权Token")
    execution_result: Optional[ExecutionResult] = Field(None, description="执行结果")
    pre_verification: Optional[VerificationReport] = Field(None, description="事前校验报告")
    post_verification: Optional[VerificationReport] = Field(None, description="事后校验报告")
    status: str = Field(..., description="操作状态：authorized/executed/verified/rejected")