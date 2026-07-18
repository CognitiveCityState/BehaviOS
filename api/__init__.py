from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid
from models import Plan, VerificationReport, ExecutionResult, AuthorizationToken, AuditRecord
from ramtn import RAMTN
from cold_reasoner import ColdReasoner
from cage import CAGE
from cold_mirror import ColdMirror

app = FastAPI(title="ColdOS 2.0 - Trusted AI Middleware", version="1.0.0")

ramtn = RAMTN()
reasoner = ColdReasoner()
cage = CAGE()
mirror = ColdMirror()


class AgentRequest(BaseModel):
    user_request: str
    user_id: Optional[str] = "default_user"


class AgentResponse(BaseModel):
    status: str
    message: str
    audit_id: Optional[str] = None
    details: Optional[dict] = None


@app.post("/agent/request", response_model=AgentResponse)
def agent_request(req: AgentRequest):
    audit_id = str(uuid.uuid4())
    
    try:
        plan = ramtn.plan(req.user_request)
        
        pre_verification = reasoner.pre_verify(plan)
        
        if not pre_verification.is_passed():
            cage.audit(AuditRecord(
                id=audit_id,
                user_id=req.user_id,
                plan=plan,
                pre_verification=pre_verification,
                status="rejected",
            ))
            
            violation_messages = [v.violation_detail for v in pre_verification.violations]
            return AgentResponse(
                status="rejected",
                message=f"请求被拒绝：{'; '.join(violation_messages)}",
                audit_id=audit_id,
                details={
                    "plan": plan.model_dump(),
                    "pre_verification": pre_verification.model_dump(),
                },
            )
        
        token = cage.authorize(plan)
        
        execution_result = mirror.execute(plan, token)
        
        cage.mark_token_used(token)
        
        post_verification = reasoner.post_verify(plan, execution_result)
        
        cage.audit(AuditRecord(
            id=audit_id,
            user_id=req.user_id,
            plan=plan,
            authorization_token=token,
            execution_result=execution_result,
            pre_verification=pre_verification,
            post_verification=post_verification,
            status="executed",
        ))
        
        if execution_result.success:
            return AgentResponse(
                status="success",
                message="操作成功完成",
                audit_id=audit_id,
                details={
                    "plan": plan.model_dump(),
                    "execution_result": execution_result.model_dump(),
                    "post_verification": post_verification.model_dump(),
                },
            )
        else:
            return AgentResponse(
                status="failed",
                message=f"执行失败：{execution_result.output}",
                audit_id=audit_id,
                details={
                    "plan": plan.model_dump(),
                    "execution_result": execution_result.model_dump(),
                },
            )
    
    except Exception as e:
        cage.audit(AuditRecord(
            id=audit_id,
            user_id=req.user_id,
            plan=Plan(
                id=str(uuid.uuid4()),
                action_type="unknown",
                target="unknown",
                expected_result="error",
                user_request=req.user_request,
            ),
            status="error",
        ))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/agent/audit/{audit_id}", response_model=dict)
def get_audit(audit_id: str):
    record = cage.get_audit_record(audit_id)
    
    if not record:
        raise HTTPException(status_code=404, detail="审计记录不存在")
    
    return {
        "id": record.id,
        "timestamp": record.timestamp.isoformat(),
        "user_id": record.user_id,
        "status": record.status,
        "plan": record.plan.model_dump(),
        "authorization_token": record.authorization_token.model_dump() if record.authorization_token else None,
        "execution_result": record.execution_result,
        "pre_verification": record.pre_verification,
        "post_verification": record.post_verification,
    }


@app.get("/agent/health")
def health_check():
    return {
        "status": "healthy",
        "service": "ColdOS 2.0",
        "version": "1.0.0",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)