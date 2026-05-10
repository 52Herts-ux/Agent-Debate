#!/usr/bin/env python3
"""
Agent Debate —— 多Agent讨论群（CLI 版本）

用法：
  python3 main.py                    # 交互模式
  python3 main.py -q "你的问题"      # 直接提问
  python3 main.py -c my_config.yaml  # 指定配置文件
"""
import argparse
import os
import sys
import yaml
from rich.console import Console
from rich.prompt import Prompt
from rich.panel import Panel

from agent import Agent
from orchestrator import Orchestrator

console = Console()


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_agents(config: dict) -> list[Agent]:
    providers = config.get("providers", {})
    global_llm = config.get("llm", {})
    agents = []
    for ac in config.get("agents", []):
        try:
            agents.append(Agent.from_config(ac, providers, global_llm))
        except ValueError as e:
            console.print(f"[bold red]{e}[/bold red]")
            sys.exit(1)
    return agents


def main():
    parser = argparse.ArgumentParser(description="Agent Debate - 多Agent讨论群")
    parser.add_argument("-q", "--question", type=str, help="直接提问")
    parser.add_argument("-c", "--config", type=str, default="config.yaml", help="配置文件路径")
    parser.add_argument("--context", type=str, default="", help="背景信息")
    args = parser.parse_args()

    config = load_config(args.config)
    agents = build_agents(config)
    if len(agents) < 2:
        console.print("[bold red]至少需要 2 个 Agent[/bold red]")
        sys.exit(1)

    orch = Orchestrator(agents)
    max_rounds = config.get("debate", {}).get("max_rounds", 3)

    console.print()
    console.print(Panel("[bold bright_white]Agent Debate[/bold bright_white]\n[dim]多Agent讨论群[/dim]", border_style="bright_blue"))
    console.print(f"[dim]成员：{' · '.join(f'{a.name}({a.role}·{a.provider})' for a in agents)}[/dim]")
    console.print(f"[dim]辩论轮数：{max_rounds}[/dim]\n")

    if args.question:
        orch.run(args.question, args.context, max_rounds)
    else:
        console.print("[dim]输入问题开始讨论，quit 退出[/dim]\n")
        while True:
            try:
                question = Prompt.ask("[bold bright_white]💬 你的问题[/bold bright_white]")
            except (EOFError, KeyboardInterrupt):
                console.print("\n[dim]再见！[/dim]")
                break
            if not question.strip():
                continue
            if question.strip().lower() in ("quit", "exit", "q"):
                console.print("[dim]再见！[/dim]")
                break
            orch.run(question.strip(), args.context, max_rounds)
            console.print("[dim]" + "─" * 60 + "[/dim]\n")


if __name__ == "__main__":
    main()
