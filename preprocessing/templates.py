import json
import re

UUID = re.compile(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", re.I)
LIST = re.compile(r"\b(product_ids|context_words)\s*=\s*\[[^\]]*\]", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}")
IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
HEX = re.compile(r"\b[0-9a-f]{16,}\b", re.I)
NUMBER = re.compile(r"\d+(?:\.\d+)?")
CONTROL = re.compile(
    r"chaosblade|stress-ng|fault\s+inject|inject(?:ed|ing)?\s+fault|kubectl|litmus",
    re.I,
)


def normalize_request(message):
    text = str(message)
    # Redis wall clock is redundant with the independently preserved timestamp.
    text = re.sub(
        r"^\d+:[A-Z] \d{1,2} [A-Za-z]{3} \d{4} \d{2}:\d{2}:\d{2}\.\d+ ",
        "<redis-clock> ",
        text,
    )
    text = UUID.sub("<uuid>", text)
    text = EMAIL.sub("<email>", text)
    text = IP.sub("<ip>", text)
    text = HEX.sub("<hex>", text)
    text = LIST.sub(lambda m: m[1] + "=<list>", text)
    text = re.sub(r'(user_currency\s*=\s*"?)[A-Z]{3}', r"\1<currency>", text)
    text = re.sub(r'("currency_code"\s*:\s*")[A-Z]{3}', r"\1<currency>", text)
    text = re.sub(r"(Amount:\s*)[A-Z]{3}(?=\d)", r"\1<currency>", text)
    # Retain explicit diagnostic codes while normalizing ordinary measurements.
    codes = []

    def protect(m):
        codes.append(m[0])
        return "<protected-code-" + chr(97 + len(codes) - 1) + ">"

    text = re.sub(
        r'\b(?:status(?:_?code)?|errno|error_?code)\s*[=:]\s*"?\d+|\bHTTP\s+\d{3}\b',
        protect,
        text,
        flags=re.I,
    )
    text = NUMBER.sub("<num>", text)
    for i, code in enumerate(codes):
        text = text.replace("<protected-code-" + chr(97 + i) + ">", code)
    return " ".join(text.lower().split())


SPRING = re.compile(
    r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}\.\d+\s+(TRACE|DEBUG|INFO|WARN|ERROR|FATAL)\s+\d+\s+---\s+\[([^\]]+)\]\s+(.+?)\s+:\s?(.*)$",
    re.S,
)
ACCESS = re.compile(
    r'^\S+\s+-\s+\S+\s+\[[^\]]+\]\s+"(\w+)\s+(\S+)\s+HTTP/[^\"]+"\s+(\d{3})\b'
)
ISO = re.compile(
    r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?\b"
)
DATE = re.compile(
    r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun),?\s+(?:\d{1,2}\s+[A-Z][a-z]{2}|[A-Z][a-z]{2}\s+\d{1,2})\s+(?:\d{4}\s+)?\d{2}:\d{2}:\d{2}(?:\s+(?:GMT|UTC)(?:\s+\d{4})?)?",
    re.I,
)
LIST_START = re.compile(r"\bsoldTickets\s*=\s*\[", re.I)
DIAGNOSTIC = re.compile(
    r"\b(?:error|exception|timeout|timed\s+out|failed|failure|refused|unavailable|denied|fatal)\b|\b(?:status(?:_?code)?|errno|error_?code)\s*[=:]\s*\"?\d+|\bHTTP\s+\d{3}\b",
    re.I,
)


def collapse_ticket_lists(text):
    """Balanced brackets, not a greedy expression which can eat a later error."""
    position = 0
    pieces = []
    while True:
        m = LIST_START.search(text, position)
        if m is None:
            pieces.append(text[position:])
            return "".join(pieces)
        depth = 1
        end = m.end()
        while end < len(text) and depth:
            if text[end] == "[":
                depth += 1
            elif text[end] == "]":
                depth -= 1
            end += 1
        if depth:
            pieces.append(text[position:])
            return "".join(pieces)
        pieces.extend([text[position : m.start()], "soldTickets=<list>"])
        position = end


def parse_message(message):
    raw = str(message)
    body = raw
    level = ""
    logger = ""
    match = SPRING.match(raw)
    if match:
        level, _, logger, body = match.groups()
        logger = logger.strip()
    else:
        access = ACCESS.match(raw)
        if access:
            method, uri, status = access.groups()
            body = f"access {method} {uri} HTTP {status}"
        elif raw.startswith('{"t"'):
            try:
                value = json.loads(raw)
                # Mongo clock, connection/thread context are not template identity.
                body = json.dumps(
                    {
                        k: value[k]
                        for k in ["s", "c", "id", "msg", "attr"]
                        if k in value
                    },
                    ensure_ascii=False,
                    sort_keys=True,
                )
            except (ValueError, TypeError):
                pass
    body = collapse_ticket_lists(body)
    body = ISO.sub("<clock>", body)
    body = DATE.sub("<date>", body)
    body = normalize_request(body)
    if len(body) > 2048:
        diagnostic = sorted(set(m.group(0) for m in DIAGNOSTIC.finditer(body)))
        body = body[:2048] + " <truncated> " + " ".join(diagnostic)
    return " ".join(f"{level} {logger} {body}".lower().split())
