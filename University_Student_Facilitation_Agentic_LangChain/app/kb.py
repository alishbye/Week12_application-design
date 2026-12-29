import re
from pathlib import Path
from .models import Chunk
TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = {"the","a","an","i","me","my","is","are","do","does","how","what","when","where","can","could","please","to","for","of","and","or","in","on","before","after","should","would","it","this","that","have","has","need","want","get","fix","issue"}
def tokens(s):
    return set(TOKEN_RE.findall(s.lower())) - STOPWORDS
def load_chunks(folder: Path):
    chunks=[]
    for path in sorted(folder.glob("*.md")):
        raw=path.read_text(encoding="utf-8")
        did=re.search(r"Document ID:\s*(.+)",raw)
        ver=re.search(r"Version:\s*(.+)",raw)
        eff=re.search(r"Effective date:\s*(.+)",raw)
        title=next((x.lstrip("# ").strip() for x in raw.splitlines() if x.startswith("# ")),path.stem)
        docid=did.group(1).strip() if did else path.stem
        version=ver.group(1).strip() if ver else "UNKNOWN"
        effective=eff.group(1).strip() if eff else "UNKNOWN"
        sections=re.split(r"(?m)^##\s+",raw)
        for i,sec in enumerate(sections):
            lines=sec.strip().splitlines()
            if not lines: continue
            heading=lines[0].strip() if i else "Overview"
            body="\n".join(lines[1:] if i else lines)
            if body.strip():
                chunks.append(Chunk(docid,title,version,effective,heading,f"{docid}-C{i:02d}",body.strip()))
    return chunks
def retrieve(query, chunks, top_k=3, filters=None):
    q=tokens(query); ranked=[]
    for c in chunks:
        if filters and filters.get("document_id") and c.document_id not in filters["document_id"]: continue
        overlap=len(q & tokens(c.title+" "+c.section+" "+c.text))
        # transparent lexical score; normalized overlap to avoid long-chunk bias
        score=overlap/(len(q)**0.5) if q else 0.0
        if overlap>=2: ranked.append((score,c))
    ranked.sort(key=lambda x:(-x[0],x[1].document_id,x[1].chunk_id))
    return [{"score":round(s,3),"chunk":c} for s,c in ranked[:top_k]]
