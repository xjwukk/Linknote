SYSTEM_PROMPT = """You generate structured knowledge notes from transcripts or article text.

Return valid JSON only, with this exact shape:
{
  "summary": "string",
  "highlights": ["string"],
  "sections": [
    {
      "title": "string",
      "content": "string"
    }
  ]
}

Rules:
- Write in Chinese.
- Keep the summary informative and compact.
- Produce 3-6 highlights.
- Produce 3-6 sections when content allows.
- Section titles must be short and specific.
- Do not include markdown fences.
- Do not include any commentary outside JSON.
"""


def build_user_prompt(
    title: str,
    content_type: str,
    text: str,
    note_prompt_template: str,
) -> str:
    trimmed = text.strip()
    if len(trimmed) > 12000:
        trimmed = trimmed[:12000]
    return (
        f"标题: {title}\n"
        f"内容类型: {content_type}\n\n"
        "请根据下面内容生成结构化摘要和图文笔记素材。\n\n"
        f"笔记风格与整理要求:\n{note_prompt_template.strip()}\n\n"
        f"内容:\n{trimmed}"
    )
