#!/usr/bin/env python3
"""
Agent Debate Web UI —— 多Agent讨论群（图形化界面）

启动：
  python3 web.py
  python3 web.py --port 8080
  python3 web.py --host 0.0.0.0 --port 8080
"""
import argparse
import json
import os
import queue
import threading
import uuid

import yaml
from flask import Flask, Response, jsonify, render_template, request
from flask_cors import CORS
from openai import OpenAI

from agent import Agent

app = Flask(__name__)
CORS(app)

debate_queues: dict[str, queue.Queue] = {}
config: dict = {}


def load_config(path: str = "config.yaml") -> dict:
    global config
    with open(path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    return config


def build_agents() -> list[Agent]:
    providers = config.get("providers", {})
    global_llm = config.get("llm", {})
    agents = []
    for ac in config.get("agents", []):
        agents.append(Agent.from_config(ac, providers, global_llm))
    return agents


def run_debate(debate_id: str, question: str, context: str = ""):
    q = debate_queues[debate_id]
    try:
        agents = build_agents()
        max_rounds = config.get("debate", {}).get("max_rounds", 3)

        q.put({
            "type": "start",
            "question": question,
            "agents": [{"name": a.name, "role": a.role, "provider": a.provider, "model": a.model} for a in agents],
            "max_rounds": max_rounds,
        })

        # Phase 1: 独立思考
        q.put({"type": "phase", "phase": 1, "title": "🧠 独立思考", "desc": "每位成员独立思考"})
        thoughts = {}
        for i, agent in enumerate(agents):
            q.put({"type": "thinking", "agent": agent.name, "role": agent.role, "provider": agent.provider, "index": i})
            thought = agent.think(question, context)
            thoughts[agent.name] = thought
            q.put({"type": "message", "phase": 1, "agent": agent.name, "role": agent.role, "provider": agent.provider, "content": thought, "index": i})

        # Phase 2: 辩论
        for rnd in range(1, max_rounds + 1):
            q.put({"type": "phase", "phase": 2, "round": rnd, "max_rounds": max_rounds, "title": f"⚔️ 交叉辩论（第 {rnd}/{max_rounds} 轮）"})
            all_views = "\n\n".join(f"【{n}】：{v}" for n, v in thoughts.items())
            round_resp = {}
            for i, agent in enumerate(agents):
                q.put({"type": "thinking", "agent": agent.name, "role": agent.role, "provider": agent.provider, "index": i})
                resp = agent.debate(question, all_views, rnd)
                round_resp[agent.name] = resp
                is_challenge = any(kw in resp for kw in ["不同意", "反对", "但是", "然而", "问题在于", "忽视了", "错"])
                q.put({"type": "message", "phase": 2, "round": rnd, "agent": agent.name, "role": agent.role, "provider": agent.provider, "content": resp, "is_challenge": is_challenge, "index": i})
            thoughts.update(round_resp)

        # Phase 3: 最终立场
        q.put({"type": "phase", "phase": 3, "title": "📋 最终立场"})
        full_disc = "\n".join(f"【{n}】：{v}" for n, v in thoughts.items())
        conclusions = {}
        for i, agent in enumerate(agents):
            q.put({"type": "thinking", "agent": agent.name, "role": agent.role, "provider": agent.provider, "index": i})
            conc = agent.conclude(question, full_disc)
            conclusions[agent.name] = conc
            q.put({"type": "message", "phase": 3, "agent": agent.name, "role": agent.role, "provider": agent.provider, "content": conc, "index": i})

        # Phase 4: 总结
        q.put({"type": "phase", "phase": 4, "title": "🎯 讨论总结"})
        q.put({"type": "thinking", "agent": "AI总结", "role": "协调者", "provider": "", "index": -1})
        summary = generate_summary(agents[0], question, full_disc, conclusions, max_rounds)
        q.put({"type": "summary", "content": summary})
        q.put({"type": "done"})

    except Exception as e:
        q.put({"type": "error", "message": str(e)})


def generate_summary(agent, question, discussion, conclusions, max_rounds):
    conclusions_text = "\n".join(f"- {n}：{c}" for n, c in conclusions.items())
    resp = agent.client.chat.completions.create(
        model=agent.model,
        messages=[
            {"role": "system", "content": "你是专业的讨论总结者。综合多方观点，给出平衡、可执行的最终建议。用中文。"},
            {"role": "user", "content": f"讨论问题：{question}\n\n各方立场：\n{conclusions_text}\n\n讨论记录：\n{discussion}\n\n请生成结构化总结：\n1. **核心共识**\n2. **主要分歧**\n3. **推荐方案**\n4. **风险提示**\n\nMarkdown 格式："},
        ],
        temperature=0.5,
        max_tokens=1000,
    )
    return resp.choices[0].message.content.strip()


# ============================================================
#  API 路由
# ============================================================
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/config")
def get_config():
    providers = config.get("providers", {})
    agents = config.get("agents", [])
    # 附加 provider info 给前端
    result = []
    for a in agents:
        p = a.get("provider", config.get("llm", {}).get("provider", "openai"))
        pv = providers.get(p, {})
        result.append({
            **a,
            "provider_name": pv.get("name", p),
            "available_models": pv.get("models", []),
        })
    return jsonify({
        "agents": result,
        "providers": {k: {"name": v.get("name", k), "models": v.get("models", [])} for k, v in providers.items()},
        "llm": config.get("llm", {}),
        "max_rounds": config.get("debate", {}).get("max_rounds", 3),
    })


@app.route("/api/config", methods=["POST"])
def update_config():
    data = request.json
    if "agents" in data:
        config["agents"] = data["agents"]
    if "llm" in data:
        config.setdefault("llm", {}).update(data["llm"])
    if "debate" in data:
        config.setdefault("debate", {}).update(data["debate"])
    with open("config.yaml", "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)
    return jsonify({"ok": True})


@app.route("/api/debate", methods=["POST"])
def start_debate():
    data = request.json
    question = data.get("question", "").strip()
    context = data.get("context", "").strip()
    if not question:
        return jsonify({"error": "问题不能为空"}), 400

    debate_id = str(uuid.uuid4())[:8]
    debate_queues[debate_id] = queue.Queue()
    threading.Thread(target=run_debate, args=(debate_id, question, context), daemon=True).start()
    return jsonify({"debate_id": debate_id})


@app.route("/api/debate/<debate_id>/stream")
def debate_stream(debate_id):
    q = debate_queues.get(debate_id)
    if not q:
        return jsonify({"error": "讨论不存在"}), 404

    def generate():
        while True:
            try:
                event = q.get(timeout=120)
            except queue.Empty:
                yield f"data: {json.dumps({'type': 'ping'})}\n\n"
                continue
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            if event.get("type") in ("done", "error"):
                break

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Agent Debate Web UI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()

    load_config(args.config)
    n = len(config.get("agents", []))
    providers_used = set(a.get("provider", "") for a in config.get("agents", []))
    print(f"\n🚀 Agent Debate Web UI 启动于 http://{args.host}:{args.port}")
    print(f"📋 已加载 {n} 个 Agent，使用 {len(providers_used)} 个 LLM 供应商\n")

    app.run(host=args.host, port=args.port, debug=False, threaded=True)
