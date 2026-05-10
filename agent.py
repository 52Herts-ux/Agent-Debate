"""
Agent 定义 —— 每个 Agent 是一个独立的讨论参与者
支持每个 Agent 使用不同的 LLM 供应商
"""
import os
from dataclasses import dataclass, field
from openai import OpenAI


# 供应商环境变量名映射
PROVIDER_ENV_KEYS = {
    "openai": "OPENAI_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "qwen": "DASHSCOPE_API_KEY",
    "doubao": "ARK_API_KEY",
    "moonshot": "MOONSHOT_API_KEY",
    "zhipu": "ZHIPU_API_KEY",
    "baidu": "BAIDU_API_KEY",
    "spark": "SPARK_API_KEY",
    "minimax": "MINIMAX_API_KEY",
    "yi": "YI_API_KEY",
    "ollama": "",
    "siliconflow": "SILICONFLOW_API_KEY",
}


def resolve_api_key(provider: str, explicit_key: str) -> str:
    """解析 API Key：优先显式配置 > 环境变量"""
    if explicit_key:
        return explicit_key
    env_var = PROVIDER_ENV_KEYS.get(provider, "")
    if env_var:
        return os.environ.get(env_var, "")
    return ""


@dataclass
class Agent:
    name: str
    role: str
    persona: str
    focus: str
    provider: str = "openai"
    api_key: str = ""
    model: str = ""
    base_url: str = ""
    temperature: float = 0.8

    client: OpenAI = field(default=None, repr=False)
    memory: list = field(default_factory=list)

    def __post_init__(self):
        """初始化 LLM 客户端"""
        if self.client is None:
            key = resolve_api_key(self.provider, self.api_key)
            # 允许无 key 初始化（运行时再报错），ollama 不需要 key
            self.client = OpenAI(base_url=self.base_url, api_key=key or "no-key-set")

    @classmethod
    def from_config(cls, agent_cfg: dict, providers: dict, global_llm: dict) -> "Agent":
        """从配置文件创建 Agent"""
        provider_name = agent_cfg.get("provider", global_llm.get("provider", "openai"))
        provider_cfg = providers.get(provider_name, {})

        base_url = agent_cfg.get("base_url") or provider_cfg.get("base_url") or global_llm.get("base_url", "")
        api_key = agent_cfg.get("api_key", "") or global_llm.get("api_key", "")
        model = agent_cfg.get("model") or (provider_cfg.get("models", [""])[0]) or global_llm.get("model", "")
        temperature = agent_cfg.get("temperature", global_llm.get("temperature", 0.8))

        return cls(
            name=agent_cfg["name"],
            role=agent_cfg["role"],
            persona=agent_cfg["persona"],
            focus=agent_cfg["focus"],
            provider=provider_name,
            api_key=api_key,
            model=model,
            base_url=base_url,
            temperature=temperature,
        )

    def _system_prompt(self) -> str:
        return f"""你是「{self.name}」，身份是{self.role}。

性格特点：{self.persona}

你擅长从以下角度思考问题：{self.focus}

## 讨论规则
1. 你在一个多人讨论群中，所有人的发言你都能看到
2. 发表观点时，从你的专业角度出发，给出有深度的见解
3. 如果你不同意某人的观点，明确指出分歧并说明理由
4. 保持你的性格特点，不要变得千篇一律
5. 回复简洁有力，不要废话，不要重复别人已经说过的内容
6. 可以用口语化的方式表达，像真实讨论一样"""

    def _call_llm(self, messages: list, max_tokens: int = 500) -> str:
        """调用 LLM（统一入口）"""
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=max_tokens,
        )
        return resp.choices[0].message.content.strip()

    def think(self, question: str, context: str = "") -> str:
        """独立思考阶段"""
        messages = [{"role": "system", "content": self._system_prompt()}]

        prompt = f"问题：{question}"
        if context:
            prompt += f"\n\n背景信息：{context}"
        prompt += "\n\n请从你的专业角度，给出你的独立观点（200字以内）："

        messages.append({"role": "user", "content": prompt})
        result = self._call_llm(messages)
        self.memory.append({"phase": "think", "content": result})
        return result

    def debate(self, question: str, all_views: str, round_num: int) -> str:
        """辩论阶段"""
        messages = [{"role": "system", "content": self._system_prompt()}]

        if self.memory:
            history = "\n".join(f"[之前的想法] {m['content']}" for m in self.memory[-3:])
            messages.append({"role": "user", "content": f"你之前的想法：\n{history}"})
            messages.append({"role": "assistant", "content": "好的，我记住了。"})

        prompt = f"""当前讨论的问题：{question}

以下是所有人的观点（包括你自己）：
{all_views}

这是第 {round_num} 轮讨论。

请做以下其中一件事：
- 如果你同意大部分观点，补充你认为被遗漏的重要角度
- 如果你不同意某人的观点，明确指出是谁、哪个观点、为什么不同意，并给出你的替代方案
- 如果你被说服了，可以说"我改变了想法"并说明原因

保持你的风格，200字以内："""

        messages.append({"role": "user", "content": prompt})
        result = self._call_llm(messages)
        self.memory.append({"phase": "debate", "round": round_num, "content": result})
        return result

    def conclude(self, question: str, full_discussion: str) -> str:
        """总结阶段"""
        messages = [{"role": "system", "content": self._system_prompt()}]

        prompt = f"""讨论的问题：{question}

完整的讨论记录：
{full_discussion}

讨论已经结束。请给出你的最终立场：
1. 你是否改变了最初的想法？
2. 你认为最佳方案是什么？
3. 你最担心的风险是什么？

100字以内："""

        messages.append({"role": "user", "content": prompt})
        return self._call_llm(messages, max_tokens=300)
