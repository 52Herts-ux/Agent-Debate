# Agent Debate — 多Agent讨论群

多个 AI Agent 组成讨论组，从不同专业角度思考、辩论、收敛，给你最佳方案。

**支持每个 Agent 使用不同的 LLM 供应商**（OpenAI、DeepSeek、通义千问、Moonshot 等 14 家）。

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt
pip install -r requirements-web.txt  # Web 界面需要

# 2. 设置 API Key
#    方式一：在 config.yaml 中直接配置（每个 agent 或全局 llm）
#    方式二：设置环境变量
export DEEPSEEK_API_KEY=sk-xxxx

# 3. 运行
python3 main.py                        # CLI 模式
python3 web.py                         # Web 界面（http://127.0.0.1:5000）
python3 web.py --host 0.0.0.0 --port 8080  # 指定地址
```

## 文件结构

```
agent-debate/
├── main.py              # CLI 入口
├── web.py               # Web 服务（Flask + SSE 实时推送）
├── agent.py             # Agent 定义（支持 14 种 LLM 供应商）
├── orchestrator.py      # 讨论协调者（CLI 版本）
├── config.yaml          # 配置文件
├── templates/
│   └── index.html       # Web 前端（暗色主题，实时辩论界面）
├── requirements.txt     # CLI 依赖
└── requirements-web.txt # Web 依赖
```

## 讨论流程

```
Phase 1  🧠 独立思考    → 每个 Agent 独立回答
Phase 2  ⚔️ 交叉辩论    → 看到所有观点，反驳/补充（2-3轮）
Phase 3  📋 最终立场    → 每人给出结论
Phase 4  🎯 讨论总结    → AI 综合生成最终方案
```

## 支持的 LLM 供应商

| 供应商 | 环境变量 | 模型示例 |
|--------|----------|----------|
| OpenAI | `OPENAI_API_KEY` | gpt-4o, gpt-4o-mini |
| DeepSeek | `DEEPSEEK_API_KEY` | deepseek-chat, deepseek-reasoner |
| Anthropic (Claude) | `ANTHROPIC_API_KEY` | claude-sonnet-4-20250514 |
| Google Gemini | `GEMINI_API_KEY` | gemini-2.0-flash, gemini-2.5-pro |
| 通义千问 (阿里) | `DASHSCOPE_API_KEY` | qwen-max, qwen-plus |
| 豆包 (字节) | `ARK_API_KEY` | doubao-pro-32k |
| Moonshot (月之暗面) | `MOONSHOT_API_KEY` | moonshot-v1-128k |
| 智谱 (GLM) | `ZHIPU_API_KEY` | glm-4-plus, glm-4-flash |
| 文心一言 (百度) | `BAIDU_API_KEY` | ernie-4.0-turbo |
| 讯飞星火 | `SPARK_API_KEY` | 4.0Ultra |
| MiniMax | `MINIMAX_API_KEY` | abab6.5s-chat |
| 零一万物 (Yi) | `YI_API_KEY` | yi-lightning, yi-large |
| Ollama (本地) | 不需要 | llama3.1, qwen2.5 |
| SiliconFlow | `SILICONFLOW_API_KEY` | Qwen2.5-72B 等 |

## 配置说明

### 每个 Agent 用不同的 LLM

```yaml
agents:
  - name: "老王"
    role: "后端工程师"
    persona: "务实直接"
    focus: "技术可行性"
    provider: "deepseek"        # ← 用 DeepSeek
    model: "deepseek-chat"

  - name: "小李"
    role: "产品经理"
    persona: "热情善沟通"
    focus: "用户体验"
    provider: "qwen"            # ← 用通义千问
    model: "qwen-max"
```

### 添加新供应商

在 `config.yaml` 的 `providers` 下添加：

```yaml
providers:
  my_provider:
    name: "我的供应商"
    base_url: "https://api.example.com/v1"
    models: ["model-a", "model-b"]
```

## Web 界面功能

- 🎨 暗色主题，实时 SSE 推送
- 💬 输入问题 + 背景信息
- 👀 实时看到每个 Agent 的思考过程和回复
- ⚔️ 辩论中的分歧会高亮标记
- ⚙️ 可在界面上修改 Agent 配置、切换供应商和模型
- 📱 响应式布局
