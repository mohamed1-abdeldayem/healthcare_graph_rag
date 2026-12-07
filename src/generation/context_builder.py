"""Turns retrieved results into one LLM-ready context plus a trusted source list."""

import re

RELATION_LABELS = {
    "symptoms": "Symptom",
    "risk_factors": "Risk factor",
    "complications": "Possible complication",
    "tests": "Diagnostic test",
    "treatments": "Treatment / management",
}
MAX_GRAPH_ITEMS = 15  # per relation, keeps the prompt small
MAX_CHUNK_CHARS = 1500  # long document chunks are cut at a word boundary

# Words ignored when deciding whether two symptom names mean the same sign.
STOPWORDS = {
    "your", "you", "in", "of", "the", "a", "an", "that", "or", "and",
    "with", "to", "when", "lot", "some", "more", "than",
}


def _clean(value) -> str:
    return " ".join(str(value).split())


def _add_source(sources: dict, name, url) -> None:
    if url:
        sources.setdefault(url, {"name": name or "Source", "url": url})


# ---------- Symptom grouping (used for comparisons) ----------

def _stem(word: str) -> str:
    for suffix in ("ness", "ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def _tokens(symptom: str) -> frozenset:
    words = re.findall(r"[a-z]+", symptom.lower())
    tokens = frozenset(_stem(w) for w in words if w not in STOPWORDS)
    return tokens or frozenset({symptom.lower()})


def _same_sign(a: frozenset, b: frozenset) -> bool:
    """Same wording after cleanup, or a one-word name found inside a longer one
    (for example 'Coughing' and 'Frequent coughing')."""
    if a == b:
        return True
    small, large = (a, b) if len(a) <= len(b) else (b, a)
    return len(small) == 1 and small <= large


def _group_comparison(d1: str, d2: str, record: dict) -> list:
    entries = (
        [(n, {d1}) for n in record.get("disease1_only_symptoms") or []]
        + [(n, {d2}) for n in record.get("disease2_only_symptoms") or []]
        + [(n, {d1, d2}) for n in record.get("shared_symptoms") or []]
    )
    groups: list = []
    for name, owners in entries:
        tok = _tokens(name)
        target = next(
            (g for g in groups if any(_same_sign(tok, t) for t in g["tokens"])),
            None,
        )
        if target is None:
            target = {"tokens": [], "names": {d1: [], d2: []}}
            groups.append(target)
        target["tokens"].append(tok)
        for owner in owners:
            if name not in target["names"][owner]:
                target["names"][owner].append(name)
    return groups


def _group_label(group: dict, d1: str, d2: str) -> str:
    all_names: list = []
    for owner in (d1, d2):
        for name in group["names"][owner]:
            if name not in all_names:
                all_names.append(name)
    label = min(all_names, key=len)
    if len(all_names) == 1:
        return label
    parts = [f"{o}: {', '.join(group['names'][o])}" for o in (d1, d2) if group["names"][o]]
    return f"{label} (recorded as - {'; '.join(parts)})"


def _format_comparison(r: dict) -> str:
    d1, d2 = r.get("disease1"), r.get("disease2")
    groups = _group_comparison(d1, d2, r)

    shared = [_group_label(g, d1, d2) for g in groups if g["names"][d1] and g["names"][d2]]
    only1 = [_group_label(g, d1, d2) for g in groups if g["names"][d1] and not g["names"][d2]]
    only2 = [_group_label(g, d1, d2) for g in groups if g["names"][d2] and not g["names"][d1]]
    join = lambda xs: "; ".join(xs) if xs else "none recorded"

    return (
        f"KNOWLEDGE GRAPH - Symptom comparison: {d1} vs {d2} "
        "(based only on symptoms recorded in the knowledge graph; "
        "similar wordings are already grouped into one sign)\n"
        f"- Shared symptoms: {join(shared)}\n"
        f"- Recorded only for {d1}: {join(only1)}\n"
        f"- Recorded only for {d2}: {join(only2)}"
    )


# ---------- Other formatters ----------

def _format_disease_info(records: list, relation, sources: dict) -> str:
    label = RELATION_LABELS.get(relation, "Related item")
    lines, seen = [], set()
    for r in records[:MAX_GRAPH_ITEMS]:
        item = _clean(r.get("information", ""))
        if not item or item.lower() in seen:
            continue
        seen.add(item.lower())
        line = f"- {label}: {item}"
        if r.get("section"):
            line += f" (section: {_clean(r['section'])})"
        if r.get("evidence"):
            line += f'\n  Evidence: "{_clean(r["evidence"])}"'
        lines.append(line)
        _add_source(sources, r.get("source"), r.get("source_url"))
    disease = records[0].get("disease", "Unknown disease")
    return f"KNOWLEDGE GRAPH - Disease: {disease}\n" + "\n".join(lines)


def _format_shared(records: list) -> str:
    disease = records[0].get("disease", "the disease")
    lines = []
    for r in records[:MAX_GRAPH_ITEMS]:
        shared = ", ".join(r.get("shared_symptoms", []))
        lines.append(
            f"- {r.get('related_disease')}: shared symptoms: {shared} "
            f"(overlap {r.get('jaccard_percentage')}%)"
        )
    return (
        f"KNOWLEDGE GRAPH - Diseases sharing recorded symptoms with {disease} "
        "(overlap = shared / total distinct recorded symptoms)\n" + "\n".join(lines)
    )


def _shorten(text: str) -> str:
    if len(text) <= MAX_CHUNK_CHARS:
        return text
    return text[:MAX_CHUNK_CHARS].rsplit(" ", 1)[0] + " ..."


def _format_chunks(chunks: list, sources: dict, max_distance) -> str:
    blocks, seen = [], set()
    for c in chunks:
        text = _clean(c.get("text", ""))
        if not text or text in seen:
            continue
        if max_distance is not None and c.get("distance", 0) > max_distance:
            continue
        seen.add(text)
        meta = c.get("metadata") or {}
        header = f"Document {len(blocks) + 1}"
        if meta.get("disease"):
            header += f" | Disease: {meta['disease']}"
        if meta.get("section"):
            header += f" | Section: {meta['section']}"
        blocks.append(f"{header}\n{_shorten(text)}")
        name = f"MedlinePlus - {meta['disease']}" if meta.get("disease") else "Retrieved document"
        _add_source(sources, name, meta.get("url"))
    return "RETRIEVED DOCUMENTS:\n\n" + "\n\n".join(blocks) if blocks else ""


def build_context(dispatch_result: dict, max_distance: float | None = None) -> dict:
    """
    Input: the dict returned by dispatch_query().
    Output: {"text": str, "sources": [{"name","url"}], "has_evidence": bool}
    """
    results = dispatch_result.get("results") or []
    relation = dispatch_result.get("relation")  # set by the dispatcher
    sources: dict = {}

    disease_info, shared, comparisons, chunks = [], [], [], []
    for r in results:
        if not isinstance(r, dict):
            continue
        if "text" in r:
            chunks.append(r)
        elif "disease1_only_symptoms" in r:
            comparisons.append(r)
        elif "related_disease" in r:
            shared.append(r)
        elif "information" in r:
            disease_info.append(r)

    sections = []

    # Hybrid records carry their own "relation"; single-route records use
    # the dispatcher's relation.
    by_relation: dict = {}
    for r in disease_info:
        by_relation.setdefault(r.get("relation") or relation, []).append(r)
    for rel, records in by_relation.items():
        sections.append(_format_disease_info(records, rel, sources))

    if shared:
        sections.append(_format_shared(shared))
    for comp in comparisons:
        sections.append(_format_comparison(comp))
    chunk_text = _format_chunks(chunks, sources, max_distance)
    if chunk_text:
        sections.append(chunk_text)

    return {
        "text": "\n\n".join(sections),
        "sources": list(sources.values()),
        "has_evidence": bool(sections),
    }