import re


def build_summary(text: str) -> tuple[str, list[str]]:
    sentences = _select_summary_sentences(_split_sentences(text))
    if not sentences:
        return "当前内容较少，暂时无法生成有效摘要。", ["暂无清晰要点。"]

    summary = _compose_summary(sentences)
    highlights: list[str] = []
    for sentence in sentences:
        cleaned = sentence.strip()
        if len(cleaned) < 20:
            continue
        if cleaned in highlights:
            continue
        highlights.append(_to_highlight(cleaned))
        if len(highlights) >= 5:
            break

    if not summary:
        summary = sentences[0][:200].strip()
    if not highlights:
        highlights = [f"核心内容：{sentences[0][:80].strip()}"]
    return summary, highlights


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
    cleaned = " ".join(sentence.split())
    cleaned = re.sub(r"[🎵🎶🎼]+", "", cleaned)
    cleaned = re.sub(
        r"^(那个|然后|就是|所以|其实|大家|各位|那么)+", "", cleaned
    ).strip()
    cleaned = cleaned.strip(" -•\t")
    return cleaned


def _to_highlight(sentence: str) -> str:
    trimmed = sentence[:88].strip(" ，。！？；")
    if not trimmed.endswith(("。", "！", "？")):
        trimmed = f"{trimmed}。"
    return trimmed


def normalize_highlights(items: list[str] | None) -> list[str]:
    cleaned = [item.strip() for item in (items or []) if item and item.strip()]
    return cleaned[:6]


def _select_summary_sentences(sentences: list[str]) -> list[str]:
    preferred: list[str] = []
    secondary: list[str] = []
    weak_prefixes = ("你知道", "请问", "没关系", "那么", "各位", "然后")

    for sentence in sentences:
        lowered = sentence.strip()
        if len(lowered) < 16:
            continue
        if any(lowered.startswith(prefix) for prefix in weak_prefixes):
            secondary.append(sentence)
            continue
        preferred.append(sentence)

    ordered = preferred + secondary
    deduped: list[str] = []
    for sentence in ordered:
        if sentence not in deduped:
            deduped.append(sentence)
        if len(deduped) >= 6:
            break
    return deduped


def _compose_summary(sentences: list[str]) -> str:
    chosen: list[str] = []
    total = 0
    for sentence in sentences:
        if total >= 140:
            break
        normalized = sentence.strip(" ，。！？；")
        if not normalized:
            continue
        chosen.append(normalized)
        total += len(normalized)
        if len(chosen) >= 2:
            break
    summary = "；".join(chosen).strip("；")
    if summary and not summary.endswith(("。", "！", "？")):
        summary = f"{summary}。"
    return summary[:160]
