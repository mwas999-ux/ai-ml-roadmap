import re

import numpy as np

TOKEN_PATTERN = r"(?u)\b[a-zA-Z]{3,}\b"


def malware_feats(r):
    """EMBER row -> features. has_tls is deliberately left out (it drifted)."""
    g = r.get("general", {}) or {}
    secs = (r.get("section", {}) or {}).get("sections", []) or []
    ents = [s.get("entropy", 0.0) for s in secs] or [0.0]
    imps = r.get("imports", {}) or {}
    st = r.get("strings", {}) or {}
    size = g.get("size", 0)
    vsize = g.get("vsize", 0)
    return {
        "size": size,
        "vsize": vsize,
        "vsize_over_size": vsize / size if size else 0,
        "has_debug": g.get("has_debug", 0),
        "exports": g.get("exports", 0),
        "imports": g.get("imports", 0),
        "has_relocations": g.get("has_relocations", 0),
        "has_resources": g.get("has_resources", 0),
        "has_signature": g.get("has_signature", 0),
        "symbols": g.get("symbols", 0),
        "n_sections": len(secs),
        "max_sec_entropy": max(ents),
        "mean_sec_entropy": float(np.mean(ents)),
        "min_sec_entropy": min(ents),
        "n_dlls": len(imps),
        "n_funcs": sum(len(v) for v in imps.values()),
        "str_num": st.get("numstrings", 0),
        "str_avlen": st.get("avlength", 0),
        "str_printables": st.get("printables", 0),
        "str_entropy": st.get("entropy", 0),
        "str_paths": st.get("paths", 0),
        "str_urls": st.get("urls", 0),
        "str_registry": st.get("registry", 0),
        "str_MZ": st.get("MZ", 0),
    }


def clean(text):
    """Remove clues that identify the data source, not spam."""
    t = str(text).lower()
    t = re.sub(r"https?://\S+|www\.\S+", " URLTOKEN ", t)
    t = re.sub(r"\S+@\S+", " ", t)
    t = re.sub(r"\b(date|from|to|cc|subject|sent|received|message-id)\s*:", " ", t)
    return t


def email_text(subject, body):
    return clean(str(subject or "") + " " + str(body or "")[:3000])
