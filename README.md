# LinkNote

LinkNote 是一个**本地视频下载器**，把所有视频/受鉴权资源直接保存到 `output/downloads/`。

English documentation: `README.en.md`

它提供两种入口：

- **视频链接**：粘贴 yt-dlp 支持的链接（B 站、YouTube、X/Twitter、TikTok、抖音、微博等），自动下载到本地。
- **粘贴 curl**：从浏览器 DevTools 复制的任意 `curl` 命令，系统原样重放；如果是 m3u8 / HLS 播放列表，自动下载所有分片并用 ffmpeg 合成 mp4。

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

## API

| Method | Path                  | Body / Query           | 用途 |
|--------|-----------------------|------------------------|------|
| GET    | `/api/health`         | —                      | 健康检查 |
| POST   | `/api/download/url`   | `?url=https://...`     | yt-dlp 下载任意视频链接 |
| POST   | `/api/download/curl`  | `{"curl": "curl ..."}` | 重放粘贴的 curl |

返回示例：

```json
{
  "filename": "video-title.mp4",
  "title": "video title",
  "size": 12345678,
  "path": "E:\\LinkNote\\output\\downloads\\video-title.mp4",
  "source": "url"
}
```

## 运行说明

- 需要本机安装 `ffmpeg`（HLS 合成时使用）
- `yt-dlp` 由 venv 提供，providers 会自动找到它
- 所有产物平铺到 `output/downloads/`，文件名冲突时自动追加 `-1`、`-2`
- HLS 下载在临时目录完成分段合并，只有最终 `.mp4` 留在 `output/downloads/`
- 日志输出在 `logs/backend.log`

## 文档入口

- 文档索引：`docs/README.md`
- API 说明：`docs/api-spec.md`
