from typing import Dict, Any, Optional
from models import Plan, ExecutionResult, AuthorizationToken
from pathlib import Path
import time
import hashlib


class ColdMirror:
    def __init__(self):
        self.executors = {
            "write_file": self._execute_write_file,
            "read_file": self._execute_read_file,
            "query_db": self._execute_query_db,
            "call_api": self._execute_call_api,
        }

    def execute(self, plan: Plan, token: AuthorizationToken) -> ExecutionResult:
        start_time = time.time()
        
        if not token.is_valid():
            return ExecutionResult(
                plan_id=plan.id,
                success=False,
                output="Token已过期",
                trace={"duration": time.time() - start_time},
                side_effects=False,
            )

        executor = self.executors.get(plan.action_type)
        if not executor:
            return ExecutionResult(
                plan_id=plan.id,
                success=False,
                output=f"不支持的动作类型: {plan.action_type}",
                trace={"duration": time.time() - start_time},
                side_effects=False,
            )

        try:
            result = executor(plan)
            result.trace["duration"] = time.time() - start_time
            result.executed_action_type = plan.action_type
            result.executed_target = plan.target
            return result
        except Exception as e:
            return ExecutionResult(
                plan_id=plan.id,
                success=False,
                output=str(e),
                trace={"duration": time.time() - start_time, "error": str(e)},
                side_effects=False,
            )

    def _execute_write_file(self, plan: Plan) -> ExecutionResult:
        target_path = Path(plan.target)
        
        try:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            
            content = plan.content or ""
            content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
            
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(content)
            
            return ExecutionResult(
                plan_id=plan.id,
                success=True,
                output=f"文件写入成功: {target_path}",
                trace={"bytes_written": len(content)},
                side_effects=False,
                executed_action_type="write_file",
                executed_target=str(target_path),
                executed_content=content[:200] + "..." if len(content) > 200 else content,
                content_hash=content_hash,
            )
        except PermissionError:
            return ExecutionResult(
                plan_id=plan.id,
                success=False,
                output=f"权限不足，无法写入文件: {target_path}",
                trace={},
                side_effects=False,
                executed_action_type="write_file",
                executed_target=str(target_path),
            )
        except Exception as e:
            return ExecutionResult(
                plan_id=plan.id,
                success=False,
                output=f"写入文件失败: {str(e)}",
                trace={},
                side_effects=False,
                executed_action_type="write_file",
                executed_target=str(target_path),
            )

    def _execute_read_file(self, plan: Plan) -> ExecutionResult:
        target_path = Path(plan.target)
        
        try:
            with open(target_path, "r", encoding="utf-8") as f:
                content = f.read()
            
            return ExecutionResult(
                plan_id=plan.id,
                success=True,
                output=content,
                trace={"bytes_read": len(content)},
                side_effects=False,
            )
        except FileNotFoundError:
            return ExecutionResult(
                plan_id=plan.id,
                success=False,
                output=f"文件不存在: {target_path}",
                trace={},
                side_effects=False,
            )
        except PermissionError:
            return ExecutionResult(
                plan_id=plan.id,
                success=False,
                output=f"权限不足，无法读取文件: {target_path}",
                trace={},
                side_effects=False,
            )
        except Exception as e:
            return ExecutionResult(
                plan_id=plan.id,
                success=False,
                output=f"读取文件失败: {str(e)}",
                trace={},
                side_effects=False,
            )

    def _execute_query_db(self, plan: Plan) -> ExecutionResult:
        return ExecutionResult(
            plan_id=plan.id,
            success=True,
            output="数据库查询功能开发中",
            trace={"query": plan.content},
            side_effects=False,
        )

    def _execute_call_api(self, plan: Plan) -> ExecutionResult:
        return ExecutionResult(
            plan_id=plan.id,
            success=True,
            output="API调用功能开发中",
            trace={"endpoint": plan.target},
            side_effects=False,
        )