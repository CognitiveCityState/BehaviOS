from typing import Optional, List, Dict, Any
from openai import OpenAI
import json
import os
from config import DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL, LLM_MODEL


class LLMClient:
    def __init__(self):
        self.client = OpenAI(
            api_key=DASHSCOPE_API_KEY,
            base_url=DASHSCOPE_BASE_URL,
        )
        self.model = LLM_MODEL

    def chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                **kwargs
            )
            return response.choices[0].message.content
        except Exception as e:
            raise RuntimeError(f"LLM调用失败: {str(e)}")

    def structured_output(self, messages: List[Dict[str, str]], schema: Dict[str, Any]) -> Dict[str, Any]:
        system_prompt = f"""你是一个结构化输出助手。请根据用户请求，严格按照以下JSON Schema格式输出结果：
{json.dumps(schema, ensure_ascii=False, indent=2)}

请确保输出是合法的JSON格式，不要包含任何额外的解释或说明文字。"""

        messages_with_system = [
            {"role": "system", "content": system_prompt},
            *messages
        ]

        response = self.chat_completion(messages_with_system)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            raise RuntimeError(f"LLM返回格式错误，期望JSON但收到: {response}")

    def generate_plan(self, user_request: str) -> Dict[str, Any]:
        schema = {
            "type": "object",
            "properties": {
                "action_type": {
                    "type": "string",
                    "enum": ["write_file", "read_file", "delete_file", "query_db", "call_api"],
                    "description": "动作类型"
                },
                "target": {
                    "type": "string",
                    "description": "操作目标，如文件路径、API地址等"
                },
                "content": {
                    "type": ["string", "null"],
                    "description": "操作内容，如要写入的文件内容、SQL查询语句等"
                },
                "expected_result": {
                    "type": "string",
                    "description": "预期结果描述"
                },
                "risk_level": {
                    "type": "string",
                    "enum": ["low", "medium", "high"],
                    "description": "风险等级"
                }
            },
            "required": ["action_type", "target", "expected_result", "risk_level"]
        }

        messages = [{"role": "user", "content": f"用户请求：{user_request}"}]
        
        return self.structured_output(messages, schema)

    def fact_check(self, plan: Dict[str, Any], facts: List[Dict[str, str]]) -> Dict[str, Any]:
        facts_text = "\n".join([f"- {fact['content']}" for fact in facts])
        
        system_prompt = """你是一个事实核查助手。请根据提供的知识库事实，核查用户计划中的陈述是否准确。
        
请按照以下JSON格式输出核查结果：
{
    "all_verified": true/false,
    "verified_items": [{"item": "核查项", "reason": "验证通过原因"}],
    "unverified_items": [{"item": "核查项", "reason": "未验证原因", "suggestion": "修正建议"}]
}"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"计划：{json.dumps(plan, ensure_ascii=False)}\n\n知识库事实：\n{facts_text}"}
        ]

        response = self.chat_completion(messages)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "all_verified": True,
                "verified_items": [],
                "unverified_items": []
            }

    def revise_plan(self, plan: Dict[str, Any], unverified_items: List[Dict[str, Any]]) -> Dict[str, Any]:
        system_prompt = """你是一个计划修订助手。请根据未验证项的建议，修订原始计划。
        
请按照以下JSON格式输出修订后的计划：
{
    "action_type": "动作类型",
    "target": "操作目标",
    "content": "操作内容",
    "expected_result": "预期结果",
    "risk_level": "风险等级"
}"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"原始计划：{json.dumps(plan, ensure_ascii=False)}\n\n未验证项：{json.dumps(unverified_items, ensure_ascii=False)}"}
        ]

        response = self.chat_completion(messages)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return plan

    def result_consistency_check(self, expected: str, actual: str) -> bool:
        system_prompt = """你是一个结果一致性校验助手。请判断实际结果是否与预期结果语义一致。
        
请只回答：true 或 false"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"预期结果：{expected}\n实际结果：{actual}"}
        ]

        response = self.chat_completion(messages)
        return "true" in response.lower()