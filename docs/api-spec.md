# API Spec

## POST `/api/tasks`
- Create a single processing task from one URL

## POST `/api/tasks/upload`
- Create a single processing task from one uploaded local video file
- Request type: `multipart/form-data`
- Field: `video`

## POST `/api/tasks/zsxq-curl`
- Create a single processing task from one full Knowledge Planet `curl (cmd)` input
- Request type: `application/json`
- Body:

```json
{
  "curl": "curl \"https://videos.zsxq.com/...m3u8?...\" ..."
}
```

- Behavior: returns quickly with `task_id`, processing continues in the background

## GET `/api/tasks`
- Return task history

## GET `/api/tasks/{task_id}`
- Return task detail
- Includes current task status and generated file references when available

## GET `/api/tasks/{task_id}/files/{filename}`
- Download a generated file
- Video tasks may expose `segments.json` in addition to `transcript.txt`

## GET `/api/settings`
- Return local app settings

## POST `/api/settings`
- Update local app settings

## POST `/api/settings/test-note-llm`
- Test current note LLM configuration

## POST `/api/settings/test-asr`
- Test current ASR configuration

## GET `/api/models`
- Return local model status list

## POST `/api/models/download`
- Download required local model assets

## POST `/api/models/delete`
- Delete downloaded local model assets
