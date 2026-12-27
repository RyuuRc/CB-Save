import json
import re

URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)
COLOR_RE = re.compile(
    r"^(#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})|rgba?\([^)]+\)|hsla?\([^)]+\))$"
)
SQL_RE = re.compile(
    r"\b(SELECT|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM|CREATE\s+TABLE|ALTER\s+TABLE|DROP\s+TABLE)\b",
    re.IGNORECASE,
)
CMD_RE = re.compile(
    r"^(git|php\s+artisan|npm|npx|composer|docker|docker-compose|python|pip|cd|ls|dir|curl|wget|ssh|wsl)\b",
    re.IGNORECASE,
)
SENSITIVE_RE = re.compile(
    r"(APP_KEY=|DB_PASSWORD=|sb_secret_|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9\-._~+/]+=*|"
    r"^\s*password\s*[:=]\s*\S+)",
    re.IGNORECASE,
)


def classify_text(text: str) -> tuple[str, bool]:
    """Return (tag, is_sensitive) for a copied text string."""
    stripped = text.strip()
    if not stripped:
        return "text", False

    # Flag secrets first so they can be masked and auto-expired
    if SENSITIVE_RE.search(stripped):
        return "sensitive", True

    if URL_RE.match(stripped):
        return "url", False

    if COLOR_RE.match(stripped):
        return "color", False

    if (stripped.startswith("{") and stripped.endswith("}")) or (
        stripped.startswith("[") and stripped.endswith("]")
    ):
        try:
            json.loads(stripped)
            return "json", False
        except json.JSONDecodeError:
            pass

    if SQL_RE.search(stripped):
        return "sql", False

    if CMD_RE.match(stripped):
        return "command", False

    return "text", False