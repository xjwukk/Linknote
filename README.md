# LinkNote

LinkNote 是一个本地优先的长内容整理工作区，用来把文章、视频和受鉴权内容整理成可复用的笔记资产。

English documentation: `README.en.md`

它可以：
- 将源内容下载或导入到本地
- 从文章和视频中提取文本
- 通过 AI 生成结构化 Markdown 笔记
- 将所有任务产物保存在本地 `output/` 目录下

## 当前能力

当前支持的输入类型：
- 文章 URL
- 本地视频上传
- 知识星球视频 `curl (cmd)` 导入

当前处理流程：
- 内容识别与导入
- 原始资源导出
- 转写生成
- AI 摘要与笔记生成
- Markdown 渲染与文件下载

## 长视频 ASR

项目当前有两条 ASR 路径：
- 短音频使用 `SenseVoiceSmall`
- 超过 10 分钟的音频使用 `faster-whisper medium`

当前自动切换规则：
- 音频时长 `<= 10 分钟`：`SenseVoiceSmall`
- 音频时长 `> 10 分钟`：`faster-whisper medium`

这样做的原因：
- `SenseVoiceSmall` 更适合短音频、速度更快
- `faster-whisper medium` 对长课程、长讲解、长录音更稳定

## 知识星球视频导入

首页支持直接粘贴从浏览器复制出来的完整知识星球 `curl (cmd)`。

期望输入：
- 完整 `curl` 命令
- 来自 `videos.zsxq.com` 的 `m3u8` 地址
- 有效的 `zsxq_access_token` Cookie

当前处理行为：
- 先快速创建任务
- 后台继续执行下载与转写
- 避免前端长时间阻塞等待

注意事项：
- 知识星球 `m3u8` 签名链接时效很短
- 建议复制后立即粘贴提交
- 任务元数据里只保存脱敏来源标记，不保存原始 Cookie

## 启动服务

macOS / Linux：

```bash
sh scripts/start.sh
```

Windows PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

## 停止服务

macOS / Linux：

```bash
sh scripts/stop.sh
```

Windows PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\stop.ps1
```

## 本地地址

- 前端：`http://127.0.0.1:3000`
- 后端：`http://127.0.0.1:8000`
- 后端健康检查：`http://127.0.0.1:8000/api/health`

## 运行说明

- 需要本机安装并配置 `ffmpeg`
- 后端设置保存在 `backend/settings.json`
- 所有任务产物输出在 `output/<task_id>/`
- 日志输出在 `logs/backend.log` 和 `logs/frontend.log`

## 任务行为

当前任务创建已经改成快速返回，实际处理在后台继续执行。

尤其适用于：
- 知识星球视频导入任务
- 长时音频转写任务

前端行为：
- 创建任务
- 跳转到任务详情页
- 轮询任务状态直到完成

## 主要输出文件

视频任务常见输出文件：
- `raw/video.mp4`
- `extracted/transcript.txt`
- `extracted/segments.json`
- `ai/summary.json`
- `rendered/original.md`
- `rendered/note.md`

## 后端依赖

关键运行组件：
- FastAPI
- Next.js
- `ffmpeg`
- `funasr`
- `modelscope`
- `faster-whisper`

如果拉取了涉及 ASR 的最新改动，建议重新安装后端依赖：

```powershell
cd backend
.\.venv\Scripts\python -m pip install -r requirements.txt
```

## 当前限制

- 部分受保护文章站点仍然可能需要登录态
- 知识星球视频链接有时效限制
- AI 笔记质量依赖转写质量与当前配置的 LLM 可用性
- 如果配置的 LLM 调用失败，会退回本地 fallback，质量会明显下降

## 文档入口

- 文档索引：`docs/README.md`
- API 说明：`docs/api-spec.md`
- Demo PRD：`docs/demo-prd.md`
- UI 规范：`docs/ui-spec.md`
