#!/usr/bin/env python3
"""老大员工工作台服务器：零依赖，本地与 Render 免费层都能跑。

员工 = 不同职责的 AI 角色；文案员工通过免密钥免费大模型 API 干活。
不要把私人或客户保密资料发给免费第三方模型通道。
"""
import json
import os
import time
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data.json"
if os.environ.get("VERCEL"):
    DATA = Path("/tmp/data.json")
PORT = int(os.environ.get("PORT", "8765"))
STARTED = time.time()

EMPLOYEES = [
    {"id": "manager", "name": "总管 Muse", "role": "派活、验收、汇报",
     "status": "online", "color": "#f59e0b", "icon": "管"},
    {"id": "copy", "name": "文案小Q", "role": "小红书文案 / 标题 / 简历润色（免费模型）",
     "status": "online", "color": "#10b981", "icon": "文"},
    {"id": "sales", "name": "接单阿销", "role": "闲鱼上架文案、客户回复模板、报价",
     "status": "online", "color": "#3b82f6", "icon": "销"},
    {"id": "nutrition", "name": "营养师小新", "role": "减重陪跑、食谱、步数督促",
     "status": "online", "color": "#ec4899", "icon": "新"},
    {"id": "ops", "name": "运维老服", "role": "服务器巡检、脚本定时跑、故障重启",
     "status": "online", "color": "#8b5cf6", "icon": "服"},
]

WEB_EMPLOYEES = [
    {"id": "doubao", "name": "豆包", "role": "网页端 · 中文文案 / 生图视频",
     "status": "web", "color": "#2563eb", "icon": "豆",
     "web_url": "https://www.doubao.com/chat/"},
    {"id": "deepseek", "name": "DeepSeek", "role": "网页端 · 深度思考 / 代码",
     "status": "web", "color": "#4d6bfe", "icon": "D",
     "web_url": "https://chat.deepseek.com"},
    {"id": "gemini", "name": "Gemini", "role": "网页端 · 谷歌多模态 / 长文档",
     "status": "web", "color": "#9333ea", "icon": "G",
     "web_url": "https://gemini.google.com/app"},
    {"id": "chatgpt", "name": "ChatGPT", "role": "网页端 · 综合 / 英文",
     "status": "web", "color": "#059669", "icon": "C",
     "web_url": "https://chatgpt.com"},
]
ALL_EMPLOYEES = EMPLOYEES + WEB_EMPLOYEES

PROVIDERS = [
    ("freeai", "https://api.free.ai/v1/chat/completions", "auto"),
    ("grexlabs", "https://www.grexlabs.in/api/v1/chat/completions", "auto:free"),
    ("apisfreellm", "https://api.apisfreellm.com/v1/chat/completions", "free-ai"),
    ("pollinations", "https://text.pollinations.ai/openai", "openai-fast"),
    ("flm", "https://flm.stonech.at/v1/chat/completions", "auto"),
]

ROLE_PROMPTS = {
    "copy": "你是文案员工，输出直接可用的中文文案，不解释。",
    "sales": "你是接单销售员工，输出可直接发给客户的中文话术，简洁可信。",
    "nutrition": "你是营养师员工，给出具体可执行的饮食建议，不做医疗诊断。",
    "manager": "你是总管员工，把任务拆成可执行清单。",
    "ops": "你是运维员工，给出排查步骤和命令。",
}


def load_tasks():
    if DATA.exists():
        try:
            return json.loads(DATA.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def save_tasks(tasks):
    DATA.write_text(json.dumps(tasks, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def call_free_llm(prompt, employee_id):
    system = ROLE_PROMPTS.get(employee_id, ROLE_PROMPTS["copy"])
    errors = []
    for name, url, model in PROVIDERS:
        body = json.dumps({
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 500,
        }).encode("utf-8")
        req = urllib.request.Request(
            url, data=body, method="POST",
            headers={"Content-Type": "application/json"})
        started = time.time()
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                content = payload["choices"][0]["message"]["content"]
                return {"ok": True, "provider": name,
                        "model": payload.get("model"),
                        "elapsed": round(time.time() - started, 2),
                        "content": content, "usage": payload.get("usage")}
        except Exception as exc:
            errors.append(f"{name}: {exc}")
    return {"ok": False, "errors": errors}


DASHBOARD = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>老大员工工作台</title>
<style>
body{font-family:system-ui,-apple-system,'PingFang SC',sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:20px}
h1{font-size:22px} .sub{color:#94a3b8;font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px;margin:16px 0}
.card{background:#1e293b;border-radius:14px;padding:14px}
.avatar{width:44px;height:44px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:700;color:#fff;font-size:18px}
.dot{width:9px;height:9px;border-radius:50%;background:#22c55e;display:inline-block}
textarea,select{width:100%;background:#0f172a;color:#e2e8f0;border:1px solid #334155;border-radius:10px;padding:10px;box-sizing:border-box}
button{background:#f59e0b;border:0;border-radius:10px;padding:10px 18px;font-weight:700;cursor:pointer}
pre{white-space:pre-wrap;background:#020617;border-radius:10px;padding:12px;min-height:60px}
.task{border-bottom:1px solid #334155;padding:8px 0;font-size:14px}
</style></head><body>
<h1>老大员工工作台</h1><div class="sub" id="status">加载中…</div>
<div class="grid" id="employees"></div>
<div class="card"><h3>派活</h3>
<select id="emp"></select><br><br>
<textarea id="prompt" rows="3" placeholder="例如：给减脂餐小店写5个小红书标题"></textarea><br>
<button onclick="run()">派给员工干</button>
<pre id="out">结果会出现在这里</pre></div>
<div class="card" style="margin-top:12px"><h3>任务记录</h3><div id="tasks"></div></div>
<script>
async function load(){
 const s=await (await fetch('/api/status')).json();
 document.getElementById('status').textContent=
  `服务器运行中 · 已运行 ${s.uptime_seconds} 秒 · 端口 ${s.port} · 任务 ${s.task_count} 条`;
 const es=await (await fetch('/api/employees')).json();
 document.getElementById('employees').innerHTML=es.map(e=>
  `<div class="card"><div class="avatar" style="background:${e.color}">${e.icon}</div>
   <h3>${e.name} <span class="dot"></span></h3><div class="sub">${e.role}</div>
   ${e.web_url?`<div style="margin-top:8px"><a href="${e.web_url}" target="_blank" style="color:#fbbf24">打开网页版</a> <span class="sub">需登录老大账号</span></div>`:''}</div>`).join('');
 document.getElementById('emp').innerHTML=es.map(e=>
  `<option value="${e.id}">${e.name}</option>`).join('');
 const ts=await (await fetch('/api/tasks')).json();
 document.getElementById('tasks').innerHTML=ts.slice().reverse().map(t=>
  `<div class="task">[${t.status}] ${t.employee_name}：${t.prompt}</div>`).join('')||'暂无';
}
async function run(){
 const out=document.getElementById('out');out.textContent='员工干活中…';
 const r=await (await fetch('/api/run',{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({employee:document.getElementById('emp').value,
   prompt:document.getElementById('prompt').value})})).json();
 if(r.web_url){try{await navigator.clipboard.writeText(document.getElementById('prompt').value)}catch(e){}
   window.open(r.web_url,'_blank');}
 out.textContent=r.ok?`${r.content}\n\n—— ${r.provider} / ${r.model} / ${r.elapsed}秒`
  :'全部免费通道失败：'+(r.errors||[]).join('；');
 load();
}
load();setInterval(load,15000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _normalize_path(self):
        # Vercel rewrites every route to /api/index?path=<original>
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(self.path)
        if parsed.path == "/api/index":
            original = parse_qs(parsed.query).get("path", [""])[0]
            self.path = "/" + original if original else "/"
        else:
            self.path = parsed.path

    def do_GET(self):
        self._normalize_path()
        if self.path in ("/", "/index.html"):
            body = DASHBOARD.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/health":
            self.send_json({"ok": True})
        elif self.path == "/api/status":
            self.send_json({
                "ok": True, "port": PORT,
                "uptime_seconds": int(time.time() - STARTED),
                "task_count": len(load_tasks()),
                "employees_online": len(ALL_EMPLOYEES),
            })
        elif self.path == "/api/employees":
            self.send_json(ALL_EMPLOYEES)
        elif self.path == "/api/tasks":
            self.send_json(load_tasks())
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        self._normalize_path()
        length = int(self.headers.get("Content-Length", "0"))
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            data = {}
        if self.path == "/api/run":
            prompt = (data.get("prompt") or "").strip()
            employee_id = data.get("employee") or "copy"
            if not prompt:
                self.send_json({"ok": False, "errors": ["任务不能为空"]}, 400)
                return
            emp = next((e for e in ALL_EMPLOYEES if e["id"] == employee_id),
                       EMPLOYEES[1])
            if emp.get("web_url"):
                result = {"ok": True, "provider": "web",
                          "model": emp["name"] + "网页版", "elapsed": 0,
                          "content": "任务已复制，打开网页版粘贴发送即可："
                                     + emp["web_url"],
                          "web_url": emp["web_url"], "usage": None}
            else:
                result = call_free_llm(prompt, employee_id)
            tasks = load_tasks()
            tasks.append({
                "id": uuid.uuid4().hex[:8],
                "employee": employee_id, "employee_name": emp["name"],
                "prompt": prompt,
                "status": "done" if result.get("ok") else "failed",
                "result": result.get("content"),
                "provider": result.get("provider"),
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            })
            save_tasks(tasks[-200:])
            self.send_json(result)
        elif self.path == "/api/tasks":
            tasks = load_tasks()
            tasks.append({
                "id": uuid.uuid4().hex[:8],
                "employee": data.get("employee", "manager"),
                "employee_name": data.get("employee_name", "总管 Muse"),
                "prompt": data.get("prompt", ""), "status": "todo",
                "result": None, "provider": None,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            })
            save_tasks(tasks[-200:])
            self.send_json(tasks[-1], 201)
        else:
            self.send_json({"error": "not found"}, 404)


if __name__ == "__main__":
    print(f"employee-workbench listening on 0.0.0.0:{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
