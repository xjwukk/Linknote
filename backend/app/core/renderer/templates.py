def render_original_template(
    title: str,
    source_url: str,
    platform: str,
    content_type: str,
    author: str,
    published_at: str,
    summary: str,
    content: str,
) -> str:
    return f"""# {title}

- 来源链接: {source_url}
- 平台: {platform}
- 内容类型: {content_type}
- 作者: {author or "Unknown"}
- 发布时间: {published_at or "Unknown"}

## 摘要
{summary}

## 原始正文 / 原始转写
{content}
"""


def render_note_template(
    title: str,
    source_url: str,
    platform: str,
    author: str,
    published_at: str,
    summary: str,
    highlights: list[str],
    sections: list[dict[str, str]],
) -> str:
    lines = [
        f"# {title}",
        "",
        f"- 来源链接: {source_url}",
        f"- 平台: {platform}",
        f"- 作者: {author or 'Unknown'}",
        f"- 发布时间: {published_at or 'Unknown'}",
        "",
        "## AI 摘要",
        summary,
        "",
        "## 关键要点",
    ]
    for item in highlights:
        lines.append(f"- {item}")
    lines.extend(["", "## 图文笔记", ""])
    for section in sections:
        lines.append(f"### {section['title']}")
        lines.append(section["content"])
        lines.append("")
    return "\n".join(lines).strip() + "\n"

