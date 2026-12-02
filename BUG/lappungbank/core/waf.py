import re

RULES = [
    ("WAF-001", r"\bcat\b", "block shell 'cat'"),
    ("WAF-002", r"/etc/passwd", "block passwd path"),
    ("WAF-003", r"\bpasswd\b|\bshadow\b", "block credential files"),
    ("WAF-004", r"\bwhoami\b|\bid\b", "block recon commands"),
    ("WAF-005", r"\b(bash|sh|zsh)\b", "block shells"),
    ("WAF-006", r"\b(nc|ncat|nmap|telnet)\b", "block network tools"),
    ("WAF-007", r"\b(wget|curl)\b", "block downloads"),
    ("WAF-008", r";|&&", "block command separators (pipe allowed!)"),
    ("WAF-009", r"\bunion\b\s+\bselect\b", "block UNION SELECT"),
    ("WAF-010", r"--", "block SQL comments"),
    ("WAF-011", r"\.\./", "block path traversal"),
    ("WAF-012", r"<script", "block script tags"),
    ("WAF-013", r"\b(chmod|chown|mkfifo|base64)\b", "block privilege helpers"),
    ("WAF-014", r"\$\(", "block command substitution"),
    ("WAF-015", r"\$\{", "block brace expansion"),
]

_COMPILED = [(rid, re.compile(p, re.IGNORECASE), desc) for rid, p, desc in RULES]


def check(value):
    for rid, rx, desc in _COMPILED:
        if rx.search(value or ""):
            return True, rid, desc
    return False, None, None


def cmd_check(value):
    blocked, rid, desc = check(value)
    if blocked:
        bump(rid)
        return f"{rid}: {desc}"
    return None


def rules_for_display():
    return [{"id": rid, "pattern": p, "desc": d, "hits": HITS.get(rid, 0)}
            for rid, p, d in RULES]


HITS = {}


def bump(rid):
    HITS[rid] = HITS.get(rid, 0) + 1


def sqli_filter(value):
    v = value or ""
    for p in (r"or\s+1\s*=\s*1", r"union\s+select", r"'\s*or\s*'", r"--", r"sleep\s*\("):
        if re.search(p, v, re.IGNORECASE):
            return True
    return False


def lfi_filter(value):
    v = value or ""
    if "../" in v or "..\\" in v or "/etc/" in v or v.startswith("/") or "\\" in v:
        return True
    return False


def ssrf_filter(value):
    v = (value or "").strip().lower()
    for p in ("127.0.0.1", "localhost", "169.254.169.254", "0.0.0.0", "[::1]", "::1"):
        if p in v:
            return True
    return False


def xss_filter(value):
    v = value or ""
    for tag in ("<script>", "</script>", "<script "):
        v = v.replace(tag, "")
    return v
