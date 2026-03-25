# Linknote

一个本地优先的单链接工作台，用于导出原始资源、提取文本，并生成 AI 整理后的 Markdown 笔记。

当前支持的输入方式：
- 文章、帖子以及后续远程视频的 URL 输入
- 本地视频上传，并保留原始视频导出

## 后端
```bash
cd /Users/rawley/Desktop/Linknote/backend
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## 前端
```bash
cd /Users/rawley/Desktop/Linknote/frontend
npm install
NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000 npm run dev
```

## 当前状态
- 文章处理链路已经端到端打通
- Bilibili 与小红书 provider 已完成基础脚手架
- 本地视频上传已支持原始视频导出
- 本地 ASR 链路已接入 `funasr` 与 `ffmpeg`
- 如果 ASR 依赖或运行环境失败，Linknote 会回退到诊断型占位转录结果
- 文章提取现已采用分层抓取：浏览器化 HTTP 抓取、正文提取器，以及 Playwright 回退

## 当前稳定运行基线
- Python `3.13.12`
- Node.js `22.22.1` LTS
- Next.js `15.5.7`

## ASR 说明
- 拉取最新代码后，请重新安装一次后端依赖
- 请确保 `ffmpeg` 已安装，并在设置页中正确配置
- 上传视频任务现在会尽量生成真实的 `transcript.txt` 和 `segments.json`

## 文章提取说明
- 某些站点，例如知乎，即使启用浏览器回退也可能拦截匿名访问
- 当前文章链路支持：
  - 浏览器化 HTTP 抓取
  - 基于 `trafilatura` 的正文提取
  - 面向复杂站点的 Playwright 浏览器回退
- 对于强风控站点，后续仍可能需要登录态 Cookie 或站点级授权方案
