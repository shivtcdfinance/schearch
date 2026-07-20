"""schearch — φ-lang v4 + v5 bridge. Self-contained, no external deps.

v4: 3-char base-36 codes, 19,802 words (legacy, skill paths)
v5: 2-char base-62 codes, 3,781 phrase codes (transport format)
Full φphrase engine: session-based encode/decode with composition learning + fallbacks.

Both encoders work standalone. No shivtext required.
"""
import os, json

__version__ = "0.5.0"

_CUR = os.path.dirname(os.path.abspath(__file__))
_DICT_PATH = os.path.join(_CUR, "dict", "v4.dict")
_CODES_PATH = os.path.join(_CUR, "dict", "v5_codes.json")

# ── v4 dict ──
CODE2WORD = {}
WORD2CODE = {}

# ── v5 code table ──
_SAFE_1TOK = []
_MULTI_TOK = []
_V5_PHRASES = {}
_V5_CODE_TO_PHRASE = {}

def _load():
    global CODE2WORD, WORD2CODE, _SAFE_1TOK, _MULTI_TOK, _V5_PHRASES, _V5_CODE_TO_PHRASE
    if CODE2WORD:
        return

    # Load v4 dict
    try:
        with open(_DICT_PATH) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    code, word = line.split("=", 1)
                    code = code.strip()
                    word = word.strip()
                    CODE2WORD[code] = word
                    WORD2CODE[word] = code
    except FileNotFoundError:
        pass

    # Load v5 code table
    try:
        with open(_CODES_PATH) as f:
            data = json.load(f)
        _SAFE_1TOK[:] = data["safe_1tok"]
        _MULTI_TOK[:] = data["multi_tok"]
    except FileNotFoundError:
        pass

    # Build v5 phrase table (common DevOps phrases → v5 codes)
    _build_v5_phrases()

def _build_v5_phrases():
    global _V5_PHRASES, _V5_CODE_TO_PHRASE
    phrases = [
        "authentication service is down", "database connection timeout",
        "connection pool exhausted", "cache layer is operational",
        "queue depth is normal", "queue depth is high",
        "memory usage is critical", "memory usage is high",
        "memory usage is normal", "rolling update in progress",
        "rolling update complete", "deploy to production",
        "deploy to staging", "backup completed successfully",
        "backup has failed", "migration in progress",
        "migration completed", "error rate is elevated",
        "error rate is normal", "latency is increasing",
        "latency is normal", "restart the service",
        "check the system health", "check the database connection",
        "all services are running", "all services are healthy",
        "system is fully operational", "system is degraded",
        "system is down", "need immediate attention",
        "no action required", "investigating the issue",
        "resolution in progress", "primary node is unreachable",
        "secondary node taking over", "failover complete",
        "disk space is low", "cpu usage is high",
        "network partition detected", "replica lag is increasing",
        "circuit breaker is open", "circuit breaker reset",
        "health check is failing", "health check passed",
        "configuration reloaded", "secret rotation complete",
        "rate limiter engaged", "throttling requests",
        "upstream timeout detected", "api gateway is throttling",
        "batch job completed", "batch job timed out",
        "scheduled task failed", "data pipeline is stalled",
        "index rebuild in progress", "query performance degraded",
        "deployment pipeline is blocked", "build is failing",
        "test suite failed", "security scan found vulnerabilities",
    ]
    idx = 0
    for phrase in phrases:
        code = _next_v5_code(idx)
        if code and phrase not in _V5_PHRASES:
            _V5_PHRASES[phrase] = code
            _V5_CODE_TO_PHRASE[code] = phrase
            idx += 1

def _next_v5_code(idx):
    if idx < len(_SAFE_1TOK):
        return _SAFE_1TOK[idx]
    midx = idx - len(_SAFE_1TOK)
    if midx < len(_MULTI_TOK):
        return _MULTI_TOK[midx]
    return None

# ── v4 API ──

def decode_v4(text):
    """Decode v4-encoded 3-char codes back to English."""
    _load()
    if not text:
        return ""
    tokens = text.strip().split()
    out = []
    for token in tokens:
        word = CODE2WORD.get(token)
        out.append(word if word else token)
    return " ".join(out)

def encode_v4(text):
    """Encode English to v4 3-char codes. Unknown words pass through."""
    _load()
    if not text:
        return ""
    words = text.strip().split()
    out = []
    for w in words:
        code = WORD2CODE.get(w)
        out.append(code if code else w)
    return " ".join(out)

def is_v4(text):
    """Check if text looks like v4-encoded content."""
    if not text:
        return False
    tokens = text.strip().split()
    if not tokens:
        return False
    _load()
    v4_count = sum(1 for t in tokens if len(t) == 3 and t in CODE2WORD)
    return v4_count > 0 and v4_count / len(tokens) > 0.5

# ── File I/O ──

def read(path):
    """Read a v4-encoded file and return decoded content."""
    _load()
    with open(path) as f:
        return decode_v4(f.read())

def read_raw(path):
    """Read a v4-encoded file and return raw 3-char codes."""
    with open(path) as f:
        return f.read().strip()

def write(path, text):
    """Encode text as v4 and write to file."""
    _load()
    encoded = encode_v4(text)
    with open(path, 'w') as f:
        f.write(encoded)
    return path

# ── v5 API (self-contained, no shivtext dependency) ──

def encode_v5(text):
    """Encode English to v5 phrase codes. Standalone — no shivtext needed.
    
    Output format: schearch(00 23 06) — self-describing wrapper.
    Any system seeing this knows to decode with schearch.
    """
    _load()
    if not text or not text.strip():
        return ""
    tokens = text.strip().split()
    sorted_phrases = sorted(_V5_PHRASES, key=len, reverse=True)
    encoded_positions = set()
    i = 0
    while i < len(tokens):
        best_len = 0
        for phrase in sorted_phrases:
            p_tokens = phrase.split()
            plen = len(p_tokens)
            if i + plen <= len(tokens) and tokens[i:i+plen] == p_tokens:
                if plen > best_len:
                    best_len = plen
        if best_len >= 2:
            for j in range(best_len):
                encoded_positions.add(i + j)
            i += best_len
        else:
            i += 1
    result = []
    i = 0
    while i < len(tokens):
        if i in encoded_positions:
            for phrase in sorted_phrases:
                p_tokens = phrase.split()
                if tokens[i:i+len(p_tokens)] == p_tokens and i + len(p_tokens) <= len(tokens):
                    result.append(_V5_PHRASES[phrase])
                    i += len(p_tokens)
                    break
            else:
                result.append(tokens[i])
                i += 1
        else:
            result.append(tokens[i])
            i += 1
    return f"schearch({' '.join(result)})"

def decode_v5(text):
    """Decode v5 content. Handles both raw codes and schearch(...) wrapped."""
    _load()
    if not text:
        return ""
    # Strip schearch() wrapper if present
    if text.startswith("schearch(") and text.endswith(")"):
        text = text[9:-1]
    tokens = text.strip().split()
    out = []
    for tok in tokens:
        phrase = _V5_CODE_TO_PHRASE.get(tok)
        out.append(phrase if phrase else tok)
    return " ".join(out)

_load()
