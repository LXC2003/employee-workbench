# 老大员工工作台服务器

零依赖 Python 服务器：员工可视化、派活、任务记录，文案员工走免密钥免费大模型 API（自动切换 5 条通道）。不要把私人或客户保密资料发给免费第三方模型。

## 本地 / Muse 云电脑运行
端口 8765。注意：必须在带代理环境变量的 exec 里启动（nohup），systemd 直接启动会因缺代理导致免费模型通道 SSL 失败。已设定时巡检每 30 分钟查 /health，挂了自动重启。employee-workbench.service 仅作参考。

## 部署到 Render 免费层（不绑卡）
1. 把本目录推到一个 GitHub 仓库。
2. Render 注册（可用 GitHub 登录，不绑卡）→ New → Blueprint → 选仓库，render.yaml 会自动建免费 Web Service。
3. 部署完成得到 onrender.com 地址。
注意：Render 免费服务 15 分钟无流量会休眠，下次访问约 1 分钟唤醒；每月 750 小时。适合工作台，不适合真·24 小时后台脚本。长期定时脚本用 Muse 的定时任务或 GitHub Actions（公开仓库免费）。

## 接口
- GET / 工作台页面
- GET /health 健康检查
- GET /api/status 服务器状态
- GET /api/employees 员工列表
- GET /api/tasks 任务记录
- POST /api/run {employee, prompt} 派活给员工（免费模型执行）
- POST /api/tasks {employee, prompt} 新建待办
