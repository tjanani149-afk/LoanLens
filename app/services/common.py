def like_pattern(query):
    """Turn user text into a safe ILIKE pattern (%, _ and \\ are literal)."""
    query = query.replace("\x00", "").strip()[:100]
    for char in ("\\", "%", "_"):
        query = query.replace(char, "\\" + char)
    return f"%{query}%"
