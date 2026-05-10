"""
Orchestrator —— 讨论协调者（CLI 版本）
"""
from agent import Agent
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

console = Console()
AGENT_COLORS = ["bold cyan", "bold green", "bold magenta", "bold yellow", "bold blue", "bold red"]


class Orchestrator:
    def __init__(self, agents: list[Agent]):
        self.agents = agents

    def run(self, question: str, context: str = "", max_rounds: int = 3):
        console.print()
        console.print(Panel(f"[bold white]{question}[/bold white]", title="💬 讨论问题", border_style="bright_white"))
        console.print(f"\n[dim]参与者：{'、'.join(f'{a.name}({a.role}·{a.provider})' for a in self.agents)}[/dim]\n")

        # Phase 1
        console.rule("[bold blue]🧠 Phase 1: 独立思考[/bold blue]")
        thoughts = {}
        for i, agent in enumerate(self.agents):
            color = AGENT_COLORS[i % len(AGENT_COLORS)]
            with console.status(f"[bold]{agent.name}[/bold] ({agent.provider}) 正在思考..."):
                thought = agent.think(question, context)
            thoughts[agent.name] = thought
            console.print(Panel(thought, title=f"💭 {agent.name}（{agent.role} · {agent.provider}）", border_style=color.split()[-1]))
            console.print()

        # Phase 2
        for rnd in range(1, max_rounds + 1):
            console.rule(f"[bold yellow]⚔️  Phase 2: 交叉辩论（第 {rnd}/{max_rounds} 轮）[/bold yellow]")
            all_views = "\n\n".join(f"【{n}】：{v}" for n, v in thoughts.items())
            round_resp = {}
            for i, agent in enumerate(self.agents):
                color = AGENT_COLORS[i % len(AGENT_COLORS)]
                with console.status(f"[bold]{agent.name}[/bold] 正在回应..."):
                    resp = agent.debate(question, all_views, rnd)
                round_resp[agent.name] = resp
                icon = "⚔️" if any(kw in resp for kw in ["不同意", "反对", "但是", "然而"]) else "💬"
                console.print(Panel(resp, title=f"{icon} {agent.name}（{agent.role}）", border_style=color.split()[-1]))
                console.print()
            thoughts.update(round_resp)

        # Phase 3
        console.rule("[bold green]📋 Phase 3: 最终立场[/bold green]")
        full_disc = "\n".join(f"【{n}】：{v}" for n, v in thoughts.items())
        conclusions = {}
        for i, agent in enumerate(self.agents):
            color = AGENT_COLORS[i % len(AGENT_COLORS)]
            with console.status(f"[bold]{agent.name}[/bold] 总结中..."):
                conc = agent.conclude(question, full_disc)
            conclusions[agent.name] = conc
            console.print(Panel(conc, title=f"📌 {agent.name} 的最终立场", border_style=color.split()[-1]))
            console.print()

        # Phase 4
        console.rule("[bold bright_white]🎯 讨论总结[/bold bright_white]")
        summary = self._generate_summary(agents[0], question, full_disc, conclusions, max_rounds)
        console.print(Panel(Markdown(summary), title="📋 最终方案", border_style="bright_white", padding=(1, 2)))
        console.print()

    def _generate_summary(self, agent, question, discussion, conclusions, max_rounds):
        conclusions_text = "\n".join(f"- {n}：{c}" for n, c in conclusions.items())
        resp = agent.client.chat.completions.create(
            model=agent.model,
            messages=[
                {"role": "system", "content": "你是专业的讨论总结者。综合多方观点，给出平衡、可执行的最终建议。用中文。"},
                {"role": "user", "content": f"讨论问题：{question}\n\n各方最终立场：\n{conclusions_text}\n\n讨论记录：\n{discussion}\n\n请生成结构化总结：\n1. **核心共识**\n2. **主要分歧**\n3. **推荐方案**\n4. **风险提示**\n\nMarkdown 格式："},
            ],
            temperature=0.5,
            max_tokens=1000,
        )
        return resp.choices[0].message.content.strip()
