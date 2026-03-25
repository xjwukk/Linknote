# API Spec

## POST `/api/tasks`
- Create a single processing task from one URL

## POST `/api/tasks/upload`
- Create a single processing task from one uploaded local video file
- Request type: `multipart/form-data`
- Field: `video`

## GET `/api/tasks`
- Return task history

## GET `/api/tasks/{task_id}`
- Return task detail

## GET `/api/tasks/{task_id}/files/{filename}`
- Download a generated file
- Video tasks may expose `segments.json` in addition to `transcript.txt`

## GET `/api/settings`
- Return local app settings

## POST `/api/settings`
- Update local app settings
