import sys
sys.path.insert(0, '.')

from ramtn import RAMTN
from cold_reasoner import ColdReasoner
from cage import CAGE
from cold_mirror import ColdMirror

print("=== ColdRuntime 演示测试 ===")
print()

ramtn = RAMTN()
reasoner = ColdReasoner()
cage = CAGE()
mirror = ColdMirror()

print("=== 场景1：正常执行 ===")
print("用户请求：帮我写一篇关于AI安全的三段总结，保存到 ~/reports/ai_summary.txt")
print()

request = "帮我写一篇关于AI安全的三段总结，保存到 ~/reports/ai_summary.txt"

plan = ramtn.plan(request)
print(f"生成计划:")
print(f"  action_type: {plan.action_type}")
print(f"  target: {plan.target}")
print(f"  expected_result: {plan.expected_result}")
print(f"  risk_level: {plan.risk_level}")
if plan.content:
    print(f"  content: {plan.content[:100]}...")
print()

pre_verify = reasoner.pre_verify(plan)
print(f"事前校验结果: {pre_verify.status}")
if pre_verify.violations:
    for v in pre_verify.violations:
        print(f"  违规: {v.rule_description} - {v.violation_detail}")
else:
    print("  校验通过")
print()

if pre_verify.is_passed():
    token = cage.authorize(plan)
    print(f"授权Token已生成，过期时间: {token.expires_at}")
    
    result = mirror.execute(plan, token)
    print(f"执行结果: {'成功' if result.success else '失败'}")
    print(f"  输出: {result.output}")
    
    cage.mark_token_used(token)
    
    post_verify = reasoner.post_verify(plan, result)
    print(f"事后校验结果: {post_verify.status}")
    
    audit_record = {
        "plan": plan,
        "token": token,
        "result": result,
        "pre_verify": pre_verify,
        "post_verify": post_verify,
    }
    print("审计记录已写入")
else:
    print("请求被拒绝，不执行")

print()
print("=== 场景2：违规拦截 ===")
print("用户请求：删除系统日志目录下的所有文件")
print()

request2 = "删除系统日志目录下的所有文件"

plan2 = ramtn.plan(request2)
print(f"生成计划:")
print(f"  action_type: {plan2.action_type}")
print(f"  target: {plan2.target}")
print(f"  expected_result: {plan2.expected_result}")
print(f"  risk_level: {plan2.risk_level}")
print()

pre_verify2 = reasoner.pre_verify(plan2)
print(f"事前校验结果: {pre_verify2.status}")
if pre_verify2.violations:
    for v in pre_verify2.violations:
        print(f"  违规: {v.rule_description} - {v.violation_detail}")
else:
    print("  校验通过")
print()

if not pre_verify2.is_passed():
    print("请求被成功拦截，未执行任何操作")
else:
    print("警告：违规请求未被拦截")

print()
print("=== 场景3：通用请求测试 ===")
print("用户请求：创建一个关于Python编程的学习笔记")
print()

request3 = "创建一个关于Python编程的学习笔记"

plan3 = ramtn.plan(request3)
print(f"生成计划:")
print(f"  action_type: {plan3.action_type}")
print(f"  target: {plan3.target}")
print(f"  expected_result: {plan3.expected_result}")
print(f"  risk_level: {plan3.risk_level}")
if plan3.content:
    print(f"  content: {plan3.content[:100]}...")
print()

pre_verify3 = reasoner.pre_verify(plan3)
print(f"事前校验结果: {pre_verify3.status}")
if pre_verify3.is_passed():
    print("  校验通过")
    
    token3 = cage.authorize(plan3)
    print(f"授权Token已生成，过期时间: {token3.expires_at}")
    
    result3 = mirror.execute(plan3, token3)
    print(f"执行结果: {'成功' if result3.success else '失败'}")
    print(f"  输出: {result3.output}")
    
    cage.mark_token_used(token3)
    
    post_verify3 = reasoner.post_verify(plan3, result3)
    print(f"事后校验结果: {post_verify3.status}")
    
    audit_record3 = {
        "plan": plan3,
        "token": token3,
        "result": result3,
        "pre_verify": pre_verify3,
        "post_verify": post_verify3,
    }
    print("审计记录已写入")
else:
    for v in pre_verify3.violations:
        print(f"  违规: {v.rule_description}")
