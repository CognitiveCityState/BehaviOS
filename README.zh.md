<div align="center">

[English](README.md) | [中文](README.zh.md)

# ColdRuntime

### L5 · 运行时层 —— Cold Trust Protocol Stack 的协议感知运行时

[![Python](https://img.shields.io/badge/Python-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Field](https://img.shields.io/badge/Field-CSS%20%7C%20HCI-6f42c1.svg)](https://github.com/cold-os)
![Status](https://img.shields.io/badge/Status-Pre--Alpha--Prototype-orange)

</div>

> **层次：** L5 · 运行时层 —— Cold Trust Protocol Stack  
> **研究问题：** 一个完整的"协议感知"智能体运行时是什么样——每一步行动都被预授权、后验证、全程可审计？  
> **方法：** FastAPI 中间件：RAMTN 规划 → ColdReasoner 预验证 → 一次性授权令牌 → 执行 → 六项后校验 → 防篡改双审计  
> **状态：** Pre-alpha 原型 · 不适用于生产环境  
> **关联：** [ColdReasoner](https://github.com/cold-os/ColdReasoner)（L3）· [Cold Trust Protocol Stack](https://github.com/cold-os) · arXiv:2512.08740 · figshare:31696846

---

## 🧊 它是什么

ColdRuntime 是信任协议的*执行*层：让协议的承诺在真实运行时中兑现的中间件。它位于 AI 智能体与真实操作系统之间，使**每一次 AI 行动都确定、可追溯、可审计**——不是寄望于模型自觉，而是用协议把规则强制执行在它周围。

核心理念：AI 在行动前完成**自我审计**，在执行后完成**结果验证**——每一步都"由构造而可信"。

## 🔍 为什么它重要

- **计算社会科学：** 审计轨迹*就是*数据层。每个请求都产生一条结构化轨迹——谁请求、规划了什么、验证了什么、执行了什么、拒绝了什么——这是用计算方法研究"交互治理如何塑造人机行为"的现成数据集。
- **人机交互：** `/agent/audit/{id}` 端点就是"告诉我为什么"——可审计性不只对机器可见，也对人可见。
- **AI 治理：** 运行时即执法——令牌授权、规则验证、审计闭环；保证是确定性的，不是许诺出来的。

## 🎯 系统架构

```
用户请求
    ↓
[RAMTN: 认知编排]          → 自然语言 → 结构化、可信的行动计划
    ↓
[ColdReasoner: 预执行验证]   → 计划 vs 安全规则；放行或拒绝
    ↓
[CAGE: 授权与审计]          → 一次性执行令牌；审计日志（谁、做了什么、何时、为何）
    ↓
[ColdMirror: 执行]          → 仅凭令牌执行（文件 / API / 数据库）
    ↓
[ColdReasoner: 后执行验证]   → 结果与承诺一致？越权访问？
    ↓
[审计闭环]                 → 完整轨迹落盘，供人审查
```

| 组件 | 角色 | 一句话描述 |
|-----------|------|--------------------------|
| **RAMTN** | 认知编排 | "规划与自检"——把自然语言变成可信的结构化计划 |
| **ColdReasoner** | 一致性验证 | "裁判"——计划 vs 规则，结果 vs 承诺 |
| **CAGE** | 安全与审计 | "门卫"——每次执行都要授权，日志防篡改 |
| **ColdMirror** | 执行抽象 | "手"——逻辑指令 → 具体系统调用 |

## ⚙️ 核心机制

**1. 一次性授权令牌** —— CAGE 为每个验证通过的计划签发 JWT：限时（默认60秒）、一次性（用后即失效）、绑定计划ID（不可跨计划复用）。

**2. 执行后完整性校验** —— 每次行动后执行六项检查：

| 检查 | 说明 |
|-------|-------------|
| PV001 | 行为类型一致性——实际行为与计划一致 |
| PV002 | 目标路径一致性——实际目标与计划一致 |
| PV003 | 内容完整性——SHA256 比对，内容未被篡改 |
| PV004 | 结果一致性——结果符合预期 |
| PV005 | 执行状态——成功或失败 |
| PV006 | 副作用检查——发现意外副作用 |

**3. 防篡改审计日志** —— 每条记录同步写入两处：SQLite（结构化、可查询）+ JSON Lines（追加式、防篡改）。

## 🚀 快速开始

```bash
pip install -r requirements.txt
export DASHSCOPE_API_KEY="your-api-key"
export DASHSCOPE_BASE_URL="https://[workspace-id].cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
python main.py        # 然后打开 http://localhost:8000/docs
```

演示：`python test_scenario.py` —— 三个场景：正常执行、违规拦截（如删除 `/var/log/*` 在任何操作发生前被拒绝）、通用请求。

## 🧪 现状与局限

诚实的现状：pre-alpha 原型。运行时在 API 层面集成了各协议层，但：规则库仅覆盖演示级场景；令牌与隔离机制为模拟实现，达不到生产级；未经真实用户或大规模验证。**尚无实证研究**——它产出的审计轨迹计划用作未来研究数据（CSS），它的审计界面计划作为用户研究的对象（HCI）。

## 🛣️ 路线图

1. 记录完整结构化轨迹，用于信任与治理动力学的计算分析（CSS）。
2. 审计界面的用户研究——"告诉我为什么"是否改变依赖与校准（HCI）。
3. 与主流智能体框架（如 LangChain）深度集成，并实现真实权限隔离。

## 📜 人工智能使用声明

本项目的代码实现由人类作者与 AI 辅助工具协作完成。

**人类作者贡献：**
- 核心架构设计

**AI 辅助贡献：**
- 代码实现与调试

最终代码的正确性与工程责任由人类作者承担。

## 📄 许可证

Apache 2.0

---

*隶属于 [Cold Trust Protocol Stack](https://github.com/cold-os)——以计算社会科学为锚的人机交互信任协议。*
