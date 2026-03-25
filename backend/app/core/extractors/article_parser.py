def extract_article_text(raw_text: str) -> str:
    lines = [line.strip() for line in raw_text.splitlines()]
    cleaned = []
    seen: set[str] = set()
    noisy_tokens = (
        "上一篇",
        "下一篇",
        "登录",
        "注册",
        "打开知乎",
        "赞同",
        "评论",
        "分享",
    )

    for line in lines:
        if len(line) <= 2:
            continue
        if any(token in line for token in noisy_tokens):
            continue
        if line in seen:
            continue
        seen.add(line)
        cleaned.append(line)

    return "\n\n".join(cleaned[:500])
