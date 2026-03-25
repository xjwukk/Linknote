import re


def build_note_sections(text: str) -> list[dict[str, str]]:
    sentences = _split_sentences(text)
    if not sentences:
        return [
            {"title": "内容概览", "content": "当前内容较少，暂时无法生成结构化笔记。"}
        ]

    chunk_size = 4 if len(sentences) <= 12 else 5
    sections = []
    for index in range(0, len(sentences[:24]), chunk_size):
        chunk = sentences[index : index + chunk_size]
        if not chunk:
            continue
        title = _build_section_title(chunk, len(sections) + 1)
        body = _build_section_body(chunk)
        sections.append({"title": title, "content": body[:1200].strip()})
        if len(sections) >= 5:
            break
    return sections or [{"title": "内容概览", "content": text[:800].strip()}]


def normalize_sections(sections: list[dict[str, str]] | None) -> list[dict[str, str]]:
    normalized: list[dict[str, str]] = []
    for item in sections or []:
        title = str(item.get("title", "")).strip()
        content = str(item.get("content", "")).strip()
        if not title or not content:
            continue
        normalized.append({"title": title[:80], "content": content[:1200]})
    return normalized[:6]


def _split_sentences(text: str) -> list[str]:
    normalized = text.replace("\r", "\n").replace("\u3000", " ")
    parts: list[str] = []
    buffer = []
    enders = "。！？!?；;\n"
    for char in normalized:
        buffer.append(char)
        if char in enders:
            candidate = "".join(buffer).strip()
            buffer = []
            if candidate:
                parts.append(_clean_sentence(candidate))
    tail = "".join(buffer).strip()
    if tail:
        parts.append(_clean_sentence(tail))
    return [part for part in parts if len(part) >= 8]


def _clean_sentence(sentence: str) -> str:
    cleaned = " ".join(sentence.split()).strip(" -•\t")
    cleaned = re.sub(r"[🎵🎶🎼]+", "", cleaned)
    cleaned = re.sub(
        r"^(那个|然后|就是|所以|其实|各位|大家|那么)+", "", cleaned
    ).strip()
    return cleaned


def _build_section_title(chunk: list[str], index: int) -> str:
    for sentence in chunk:
        seed = sentence.split("，")[0].split("。")[0].strip(" ，。！？；")
        if seed.startswith(("你知道", "请问", "没关系", "那么")):
            continue
        if len(seed) >= 6:
            return seed[:18]
    fallback_titles = ["核心观点", "问题表现", "案例分析", "作者判断", "结论延伸"]
    if index <= len(fallback_titles):
        return fallback_titles[index - 1]
    return f"内容要点 {index}"


def _build_section_body(chunk: list[str]) -> str:
    lead = chunk[0].strip(" ，。！？；")
    details = chunk[1:]
    lines = [f"核心内容：{lead}。"]

    for sentence in details[:4]:
        trimmed = sentence.strip(" ，。！？；")
        if not trimmed:
            continue
        lines.append(f"- {trimmed}。")

    return "\n".join(lines)
