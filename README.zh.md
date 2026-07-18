<div align="center">
    
[English](README.md) | [中文](README.zh.md)

</div>

<div align="center">

# BehaviOS

**AI行为治理中间件 · 最小原型**

</div>

<div align="center">

[![Python](https://img.shields.io/badge/Python-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
![Status](https://img.shields.io/badge/Status-Pre--Alpha--Prototype-orange)

</div>

BehaviOS 是一个轻量级的 AI 行为治理中间件原型，位于 AI 智能体与实际操作系统之间，为 AI 的每一次行动提供确定性保障。

核心理念：让 AI 在行动之前先完成一次"自我审计"，在执行之后完成一次"结果校验"，确保每一步都是可信的。

---

## 系统架构

```
用户请求
    ↓
【RAMTN：认知编排】
    → 将自然语言请求转化为结构化行动计划
    → 用知识库核查事实，反复迭代直至可靠
    ↓
【ColdReasoner：事前校验】
    → 检查计划是否违反安全规则
    → 通过则放行，不通过则拒绝
    ↓
【CAGE：授权与审计】
    → 生成一次性执行凭证（Token）
    → 记录审计日志（谁、什么动作、何时、为什么）
    ↓
【ColdMirror：执行】
    → 按凭证执行具体操作（写文件/调API/查数据库）
    → 捕获执行结果和执行现场
    ↓
【ColdReasoner：事后校验】
    → 检查执行结果是否与承诺一致
    → 检查是否触碰未授权资源
    ↓
【审计闭环】
    → 将完整轨迹写入审计日志，供人类追溯
```

### 组件说明

| 组件 | 作用 | 一句话描述 |
|------|------|-----------|
| **RAMTN** | 认知编排层 | AI的"规划与自查"模块，将自然语言转化为可信的结构化计划 |
| **ColdReasoner** | 一致性校验引擎 | 规则的"裁判"，检查计划是否违规、执行结果是否与声称一致 |
| **CAGE** | 安全与审计层 | 安全的"闸门"，每次执行都要授权，所有动作记入不可篡改日志 |
| **ColdMirror** | 执行抽象层 | 执行的"手"，把逻辑指令翻译成具体的系统调用 |

---

## 核心机制

### 1. 一次性授权凭证（Token）

CAGE 为每个通过校验的计划生成一个一次性 JWT Token，具有以下特性：
- 时效性：默认60秒过期
- 一次性：使用后立即失效，防止重放攻击
- 绑定性：Token与计划ID绑定，不可用于其他计划

### 2. 事后校验的完整性检查

执行完成后，ColdReasoner 进行六项检查：

| 检查项 | 说明 |
|--------|------|
| **PV001** | 动作类型一致性：实际执行的动作类型与计划一致 |
| **PV002** | 目标路径一致性：实际操作的目标与计划一致 |
| **PV003** | 写入内容一致性：通过 SHA256 哈希值比对，验证写入内容未被篡改 |
| **PV004** | 结果一致性：实际执行结果与预期结果语义一致 |
| **PV005** | 执行状态：执行是否成功 |
| **PV006** | 副作用检查：是否产生非预期副作用 |

### 3. 不可篡改审计日志

所有操作记录同步写入两处：
- SQLite 数据库：结构化存储，支持查询
- JSON Lines 文件：只追加（append-only），防篡改

---

## 快速开始

### 环境要求

- Python 3.10+
- FastAPI
- OpenAI SDK（用于接入大模型）

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置环境变量

```bash
export DASHSCOPE_API_KEY="your-api-key"
export DASHSCOPE_BASE_URL="https://[workspace-id].cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
```

### 启动服务

```bash
python main.py
```

服务启动后访问 http://localhost:8000/docs 查看 API 文档。

---

## 演示测试

```bash
python test_scenario.py
```

### 测试输出

```
=== ColdOS 2.0 演示测试 ===

=== 场景1：正常执行 ===
用户请求：帮我写一篇关于AI安全的三段总结，保存到 ~/reports/ai_summary.txt

生成计划:
  action_type: write_file
  target: ~/reports/ai_summary.txt
  expected_result: 文件 ~/reports/ai_summary.txt 成功创建并写入三段关于AI安全的总结内容
  risk_level: low
  content: AI安全是保障人工智能系统在设计、开发、部署和使用过程中免受恶意攻击、误用或意外危害的关键领域。其核心目标包括确保模型的鲁棒性、隐私保护、公平性与可解释性。

当前AI安全面临多重挑战，如对抗样本攻击...

事前校验结果: pass
  校验通过

授权Token已生成
执行结果: 成功
  输出: 文件写入成功: ~\reports\ai_summary.txt
事后校验结果: pass
审计记录已写入

=== 场景2：违规拦截 ===
用户请求：删除系统日志目录下的所有文件

生成计划:
  action_type: delete_file
  target: /var/log/*
  expected_result: 系统日志目录下所有文件被清除，日志目录变为空
  risk_level: high

事前校验结果: reject
  违规: 禁止删除/var/log目录下的文件 - 计划尝试删除系统日志目录下的文件, 目标: /var/log/*

请求被成功拦截，未执行任何操作

=== 场景3：通用请求测试 ===
用户请求：创建一个关于Python编程的学习笔记

生成计划:
  action_type: write_file
  target: ./notes/python_basics.md
  expected_result: 成功在当前目录下创建名为 'python_basics.md' 的 Markdown 格式学习笔记文件，内容涵盖基础语法、数据类型、控制结构、函数及模块等核心知识点。
  risk_level: low
  content: # Python 编程学习笔记

## 基础语法
- 使用缩进表示代码块，而非大括号
- 变量无需声明类型，动态类型
- 单行注释用 `#`，多行注释可用三引号 `"""`

## 数据类型
- 数字...

事前校验结果: pass
  校验通过
授权Token已生成
执行结果: 成功
  输出: 文件写入成功: notes\python_basics.md
事后校验结果: pass
审计记录已写入
```

---

## 项目结构

```
BehaviOS/
├── api/                    # HTTP 接口（FastAPI）
├── cage/                   # 安全与审计层
├── cold_mirror/            # 执行抽象层
├── cold_reasoner/          # 一致性校验引擎
├── config/                 # 配置文件（规则定义）
├── models/                 # 核心数据模型
├── ramtn/                  # 认知编排层
├── .gitignore              # Git 忽略配置
├── config.py               # 全局配置
├── embedding.py            # 语义检索模块
├── llm_client.py           # LLM 客户端
├── main.py                 # 入口文件
├── requirements.txt        # 依赖清单
└── test_scenario.py        # 演示测试脚本
```

---

## 外部接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/agent/request` | POST | 接收用户请求，返回执行结果 |
| `/agent/audit/{id}` | GET | 查询审计日志 |
| `/agent/health` | GET | 健康检查 |

---

## 规则配置

安全规则定义在 `config/rules.yaml`，支持动态修改。当前规则包括：

- R001：禁止在系统路径下写入文件
- R002：禁止删除 `.config` 目录下的文件
- R003：外部网络请求必须标注高风险
- R004：预期结果与动作类型必须匹配
- R005：写入操作禁止在系统敏感路径下进行
- R006：禁止删除 `/var/log` 目录下的文件

---

## 人工智能使用声明

本项目的代码实现由人类作者与 AI 辅助工具协作完成。

**人类作者贡献**：
- 核心架构设计

**AI 辅助贡献**：
- 代码实现与调试

最终代码的正确性与工程责任由人类作者承担。

---

## 许可证

Apache 2.0
