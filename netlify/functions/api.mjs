// 老大员工工作台 Netlify 版：免费层、无需绑卡。
// 任务记录存内存（函数实例回收后清空）；不要把私人/客户保密资料发给免费模型通道。
const STARTED = Date.now();
let tasks = [];

const EMPLOYEES = [
  { id: "manager", name: "总管 Muse", role: "派活、验收、汇报", status: "online", color: "#f59e0b", icon: "管" },
  { id: "copy", name: "文案小Q", role: "小红书文案 / 标题 / 简历润色（免费模型）", status: "online", color: "#10b981", icon: "文" },
  { id: "sales", name: "接单阿销", role: "闲鱼上架文案、客户回复模板、报价", status: "online", color: "#3b82f6", icon: "销" },
  { id: "nutrition", name: "营养师小新", role: "减重陪跑、食谱、步数督促", status: "online", color: "#ec4899", icon: "新" },
  { id: "ops", name: "运维老服", role: "服务器巡检、脚本定时跑、故障重启", status: "online", color: "#8b5cf6", icon: "服" },
];
const WEB_EMPLOYEES = [
  { id: "doubao", name: "豆包", role: "网页端 · 中文文案 / 生图视频", status: "web", color: "#2563eb", icon: "豆", web_url: "https://www.doubao.com/chat/" },
  { id: "deepseek", name: "DeepSeek", role: "网页端 · 深度思考 / 代码", status: "web", color: "#4d6bfe", icon: "D", web_url: "https://chat.deepseek.com" },
  { id: "gemini", name: "Gemini", role: "网页端 · 谷歌多模态 / 长文档", status: "web", color: "#9333ea", icon: "G", web_url: "https://gemini.google.com/app" },
  { id: "chatgpt", name: "ChatGPT", role: "网页端 · 综合 / 英文", status: "web", color: "#059669", icon: "C", web_url: "https://chatgpt.com" },
];
const ALL = [...EMPLOYEES, ...WEB_EMPLOYEES];

const PROVIDERS = [
  ["freeai", "https://api.free.ai/v1/chat/completions", "auto"],
  ["grexlabs", "https://www.grexlabs.in/api/v1/chat/completions", "auto:free"],
  ["apisfreellm", "https://api.apisfreellm.com/v1/chat/completions", "free-ai"],
  ["pollinations", "https://text.pollinations.ai/openai", "openai-fast"],
  ["flm", "https://flm.stonech.at/v1/chat/completions", "auto"],
];

const ROLE_PROMPTS = {
  copy: "你是文案员工，输出直接可用的中文文案，不解释。",
  sales: "你是接单销售员工，输出可直接发给客户的中文话术，简洁可信。",
  nutrition: "你是营养师员工，给出具体可执行的饮食建议，不做医疗诊断。",
  manager: "你是总管员工，把任务拆成可执行清单。",
  ops: "你是运维员工，给出排查步骤和命令。",
};

async function callFreeLlm(prompt, employeeId) {
  // Netlify 免费函数约 10 秒超时：多通道并行竞速，9 秒内谁先成功用谁。
  const system = ROLE_PROMPTS[employeeId] || ROLE_PROMPTS.copy;
  const attempts = PROVIDERS.map(async ([name, url, model]) => {
    const started = Date.now();
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model,
        messages: [
          { role: "system", content: system },
          { role: "user", content: prompt },
        ],
        max_tokens: 500,
      }),
      signal: AbortSignal.timeout(9000),
    });
    if (!resp.ok) throw new Error(`${name}: HTTP ${resp.status}`);
    const payload = await resp.json();
    const content = payload.choices[0].message.content;
    if (!content) throw new Error(`${name}: empty`);
    return {
      ok: true, provider: name, model: payload.model || model,
      elapsed: Math.round((Date.now() - started) / 10) / 100,
      content, usage: payload.usage || null,
    };
  });
  try {
    return await Promise.any(attempts);
  } catch (e) {
    return { ok: false, errors: (e.errors || [e]).map((x) => x.message) };
  }
}

const DASHBOARD = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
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
  '服务器运行中（Netlify 免费层）· 任务 '+s.task_count+' 条';
 const es=await (await fetch('/api/employees')).json();
 document.getElementById('employees').innerHTML=es.map(e=>
  '<div class="card"><div class="avatar" style="background:'+e.color+'">'+e.icon+'</div>'+
  '<h3>'+e.name+' <span class="dot"></span></h3><div class="sub">'+e.role+'</div>'+
  (e.web_url?'<div style="margin-top:8px"><a href="'+e.web_url+'" target="_blank" style="color:#fbbf24">打开网页版</a> <span class="sub">需登录老大账号</span></div>':'')+'</div>').join('');
 document.getElementById('emp').innerHTML=es.map(e=>
  '<option value="'+e.id+'">'+e.name+'</option>').join('');
 const ts=await (await fetch('/api/tasks')).json();
 document.getElementById('tasks').innerHTML=ts.slice().reverse().map(t=>
  '<div class="task">['+t.status+'] '+t.employee_name+'：'+t.prompt+'</div>').join('')||'暂无';
}
async function run(){
 const out=document.getElementById('out');out.textContent='员工干活中…';
 const r=await (await fetch('/api/run',{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({employee:document.getElementById('emp').value,
   prompt:document.getElementById('prompt').value})})).json();
 if(r.web_url){try{await navigator.clipboard.writeText(document.getElementById('prompt').value)}catch(e){}
   window.open(r.web_url,'_blank');}
 out.textContent=r.ok?r.content+'\\n\\n—— '+r.provider+' / '+r.model+' / '+r.elapsed+'秒'
  :'全部免费通道失败：'+(r.errors||[]).join('；');
 load();
}
load();setInterval(load,15000);
</script></body></html>`;

function json(obj, code = 200) {
  return new Response(JSON.stringify(obj), {
    status: code,
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}

export default async (req) => {
  const url = new URL(req.url);
  let path = url.searchParams.get("path");
  path = path ? "/" + path : url.pathname;
  if (path.startsWith("/.netlify/functions/api")) path = "/";

  if (req.method === "GET") {
    if (path === "/" || path === "/index.html") {
      return new Response(DASHBOARD, {
        headers: { "Content-Type": "text/html; charset=utf-8" },
      });
    }
    if (path === "/health") return json({ ok: true });
    if (path === "/api/status") {
      return json({
        ok: true, platform: "netlify",
        uptime_seconds: Math.floor((Date.now() - STARTED) / 1000),
        task_count: tasks.length, employees_online: ALL.length,
      });
    }
    if (path === "/api/employees") return json(ALL);
    if (path === "/api/tasks") return json(tasks);
    return json({ error: "not found" }, 404);
  }

  if (req.method === "POST") {
    let data = {};
    try { data = await req.json(); } catch {}
    if (path === "/api/run") {
      const prompt = (data.prompt || "").trim();
      const employeeId = data.employee || "copy";
      if (!prompt) return json({ ok: false, errors: ["任务不能为空"] }, 400);
      const emp = ALL.find((e) => e.id === employeeId) || EMPLOYEES[1];
      let result;
      if (emp.web_url) {
        result = {
          ok: true, provider: "web", model: emp.name + "网页版", elapsed: 0,
          content: "任务已复制，打开网页版粘贴发送即可：" + emp.web_url,
          web_url: emp.web_url, usage: null,
        };
      } else {
        result = await callFreeLlm(prompt, employeeId);
      }
      tasks.push({
        id: Math.random().toString(16).slice(2, 10),
        employee: employeeId, employee_name: emp.name, prompt,
        status: result.ok ? "done" : "failed",
        result: result.content || null, provider: result.provider || null,
        created_at: new Date().toISOString(),
      });
      tasks = tasks.slice(-200);
      return json(result);
    }
    if (path === "/api/tasks") {
      const task = {
        id: Math.random().toString(16).slice(2, 10),
        employee: data.employee || "manager",
        employee_name: data.employee_name || "总管 Muse",
        prompt: data.prompt || "", status: "todo",
        result: null, provider: null,
        created_at: new Date().toISOString(),
      };
      tasks.push(task);
      tasks = tasks.slice(-200);
      return json(task, 201);
    }
    return json({ error: "not found" }, 404);
  }

  return json({ error: "method not allowed" }, 405);
};
