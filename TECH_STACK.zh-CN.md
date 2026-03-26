# Linknote 技术栈说明

## 概览

Linknote 是一个本地优先的内容处理与笔记生成应用。它支持输入视频链接、文章链接或本地视频，提取结构化文本，可选执行 ASR 转写，并生成 AI 整理后的 Markdown 笔记。

项目主要由以下部分组成：

- 一个 `FastAPI` 后端，用于任务编排、文件生成、设置管理、模型管理与内容处理
- 一个 `Next.js` 前端，用于本地 Web UI
- 基于本地文件系统的持久化，用于保存任务产物、设置、临时文件与模型文件

## 架构

### 前端

- 框架：`Next.js 15.5.7`
- 运行模式：App Router，结合服务端渲染页面与交互型客户端组件
- UI 库：`React 19.1.0`
- 语言：`TypeScript 5.8.3`
- 样式：手写全局 CSS，位于 `frontend/app/globals.css`
- 包管理器：`npm`
- 路由结构：
  - `/` 工作台与输入入口
  - `/history` 任务历史与批量删除
  - `/settings` 本地配置与模型管理
  - `/tasks/[taskId]` 任务详情与导出文件

### 后端

- Web 框架：`FastAPI 0.116.1`
- ASGI 服务：`uvicorn[standard] 0.35.0`
- 校验与数据模型：`Pydantic 2.11.7`
- HTTP 客户端：`httpx 0.28.1`
- Multipart 上传处理：`python-multipart 0.0.20`
- 语言：`Python 3`

### 存储与执行模型

- 任务数据保存在本地输出目录中
- 临时工作文件保存在 temp 目录中
- 下载后的模型文件保存在 models 目录中
- 应用设置持久化在 `backend/settings.json`
- 整个应用按本地前后端两个独立进程运行

## 前端技术栈细节

### 应用框架

- 使用 `Next.js` App Router 进行页面组合与数据获取
- 客户端组件用于实现交互功能，例如：
  - 首页输入工作流
  - 历史页批量选择与删除
  - 设置页保存 / 测试 / 模型操作
  - 任务删除按钮

### 类型系统

- 前端全面使用 `TypeScript`
- 共享 API 类型定义位于 `frontend/lib/types.ts`
- API 封装位于 `frontend/lib/api.ts`

### 样式策略

- 全局样式文件：`frontend/app/globals.css`
- 未使用 Tailwind 等 CSS 框架
- 未使用 MUI、Ant Design、Chakra 等组件库
- 采用自定义视觉样式，包括：
  - CSS 变量管理主题色
  - 自定义卡片、按钮、工具栏与响应式布局类
  - 首页卡片、历史表格、设置页分区等响应式网格

### 前端交互模式

- 通过 `frontend/components/layout/locale-provider.tsx` 提供中英文文案
- 中英文消息字典直接维护在代码中
- UI 通过轻量 API 封装直接使用 `fetch` 调用后端
- 路由与跳转由 `next/navigation` 负责

### 前端构建与运行

- 开发脚本：`next dev -H 0.0.0.0 -p 3000`
- 生产构建：`next build`
- 生产运行：`next start -H 0.0.0.0 -p 3000`
- 前端当前配置包括：
  - `typedRoutes: true`
  - `devIndicators: false`
  - `experimental.devtoolSegmentExplorer: false`

## 后端技术栈细节

### API 层

后端暴露了以下 REST 风格接口：

- 基于 URL 创建任务
- 基于本地视频上传创建任务
- 任务列表与任务详情查询
- 单个任务删除与批量任务删除
- 设置读取与更新
- AI 笔记配置测试
- ASR 配置测试
- 本地模型列表、下载与删除
- 已生成文件访问

主要路由模块包括：

- `backend/app/api/routes/tasks.py`
- `backend/app/api/routes/settings.py`
- `backend/app/api/routes/models.py`
- `backend/app/api/routes/files.py`

### 核心处理能力

后端包含以下领域逻辑：

- 任务处理流水线编排
- 本地任务持久化
- 链接与文章内容提取
- ASR 语音转写
- AI 笔记生成
- Markdown 与结构化结果渲染

代表性目录包括：

- `backend/app/core/pipeline/`
- `backend/app/core/storage/`
- `backend/app/core/extractors/`
- `backend/app/core/ai/`
- `backend/app/core/renderer/`
- `backend/app/core/models/`
- `backend/app/core/providers/`

### 数据建模

- 请求与响应模型使用 `Pydantic` 定义
- 任务与设置模型位于 `backend/app/models/` 与 `backend/app/schemas/`
- 设置使用强类型的 `AppSettings` 对象建模

## AI 与内容处理技术栈

### LLM 接入

- 客户端传输：`httpx`
- 请求风格：兼容 OpenAI 的 `chat/completions`
- 可配置参数包括：
  - provider 名称
  - API base URL
  - API key
  - 模型名称
  - 笔记 prompt 模板

LLM 在项目中的职责：

- 生成结构化笔记 JSON
- 将提取内容整理为可复用的 Markdown 风格笔记
- 支持设置页中的连通性测试

### Prompt 体系

- Prompt 模板作为设置的一部分保存
- 后端内置了一套默认中文笔记整理 Prompt
- Prompt 组合逻辑位于 `backend/app/core/ai/prompts.py`

### ASR 技术栈

- 主 ASR 包：`funasr 1.3.1`
- 模型族：`SenseVoiceSmall`
- Torch 运行时：
  - `torch 2.8.0`
  - `torchaudio 2.8.0`
- 支持的配置项包括：
  - ASR provider
  - 模型 ID
  - 本地模型路径
  - 语言
  - 设备
  - 计算类型

ASR 在项目中的职责：

- 对上传或处理后的视频音频执行转写
- 生成纯文本 transcript
- 生成带时间轴的 segment JSON
- 支持设置页中的本地 ASR 配置验证

### 模型管理

- 模型下载能力：`huggingface_hub 1.6.0`
- 本地模型管理当前主要集中在 ASR 模型的下载、删除与状态查看
- 模型元数据由 `backend/app/core/models/registry.py` 维护

## 内容获取与提取技术栈

### 网页与文章解析

- HTML 解析：`beautifulsoup4 4.13.4`
- HTTP 请求：`requests 2.32.5` 与 `httpx 0.28.1`
- 正文提取：`trafilatura 1.12.2`
- 高难站点浏览器回退：`playwright 1.53.0`
- 当前文章链路采用分层抓取：浏览器化 HTTP 抓取 + 正文提取 + Playwright 回退

### 视频与平台处理

- 视频 / 链接下载工具：`yt-dlp 2026.3.3`
- 媒体处理工具：通过可配置路径接入 `ffmpeg`
- 整体策略是优先走通用下载器，再按平台规则补充处理

## 输出格式与文件

任务可能生成的产物包括：

- 原始视频文件
- 文章 HTML 快照
- 提取后的纯文本
- transcript segments JSON
- summary JSON
- `original.md`
- `note.md`

文档导出支持包括：

- 默认 Markdown 输出
- Word 相关依赖：`python-docx 1.2.0`

## 配置与环境

### 本地设置

关键运行设置包括：

- server host
- backend / frontend 端口
- 输出目录
- temp 目录
- models 目录
- `ffmpeg` 路径
- `yt-dlp` 路径
- LLM 连接配置
- 笔记 prompt 模板
- ASR 模型与运行参数

### 环境变量

当前项目使用到的环境变量包括：

- `NEXT_PUBLIC_API_BASE`
- `NEXT_TELEMETRY_DISABLED`

### 启动脚本

项目级辅助脚本包括：

- `scripts/start.sh`
- `scripts/stop.sh`

这些脚本用于从仓库根目录统一启动和停止本地开发服务。

## 依赖汇总

### 前端依赖

- `next`
- `react`
- `react-dom`
- `typescript`
- `@types/node`
- `@types/react`
- `@types/react-dom`

### 后端依赖

- `fastapi`
- `uvicorn[standard]`
- `pydantic`
- `httpx`
- `beautifulsoup4`
- `trafilatura`
- `playwright`
- `python-multipart`
- `certifi`
- `funasr`
- `huggingface_hub`
- `torch`
- `torchaudio`
- `python-docx`
- `requests`
- `yt-dlp`

## 开发说明

### 当前前端稳定性说明

这个项目最近在 `Next.js 15` 开发模式下出现过反复不稳定，主要表现为：

- React Client Manifest 查找失败
- chunk 解析失败，例如 `Cannot find module './294.js'`
- `.next/server/webpack-runtime.js` 的 runtime 映射错乱

当前已经采取的缓解措施包括：

- 在 `frontend/next.config.ts` 中关闭 `experimental.devtoolSegmentExplorer`
- 采用安全重启流程：先停前端进程，再清 `.next`
- 避免在仍有 dev server 运行时直接删除 `.next`

### 推荐的本地运行顺序

1. 启动后端
2. 启动前端
3. 如果前端 dev runtime 损坏，先停止当前前端进程
4. 再删除 `frontend/.next`
5. 最后干净重启前端

## 仓库结构快照

高层目录结构如下：

```text
Linknote/
├─ backend/
│  ├─ app/
│  │  ├─ api/
│  │  ├─ core/
│  │  ├─ models/
│  │  └─ schemas/
│  ├─ requirements.txt
│  └─ settings.json
├─ frontend/
│  ├─ app/
│  ├─ components/
│  ├─ lib/
│  ├─ package.json
│  └─ next.config.ts
├─ scripts/
│  ├─ start.sh
│  └─ stop.sh
├─ README.en.md
├─ README.zh-CN.md
├─ TECH_STACK.en.md
└─ TECH_STACK.zh-CN.md
```

## 总结

Linknote 当前采用的是一套相对精简但实用的技术栈：

- `Next.js + React + TypeScript` 构建本地 UI
- `FastAPI + Pydantic + Uvicorn` 构建后端 API 与任务编排
- `funasr + torch` 负责本地 ASR
- 兼容 OpenAI 风格的 LLM HTTP 接口负责笔记生成
- `yt-dlp + ffmpeg + trafilatura + Playwright` 负责内容获取与提取
- 本地文件系统负责输出、设置与模型持久化

它本质上是一个把链接输入、语音 / 文本提取、AI 笔记整理与 Markdown 导出串起来的本地生产力工具。
