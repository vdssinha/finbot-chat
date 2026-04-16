import uuid
from pathlib import Path

from docling.document_converter import DocumentConverter
from docling.chunking import HierarchicalChunker

_converter = DocumentConverter()
_chunker = HierarchicalChunker()

_LABEL_TO_CHUNK_TYPE = {
    "section_header": "heading",
    "table":          "table",
    "code":           "code",
}


def _chunk_type(doc_items: list) -> str:
    for item in doc_items:
        label = str(getattr(item, "label", "")).lower()
        for key, val in _LABEL_TO_CHUNK_TYPE.items():
            if key in label:
                return val
    return "text"


def _page_number(doc_items: list) -> int:
    for item in doc_items:
        prov = getattr(item, "prov", None)
        if prov:
            return prov[0].page_no
    return 1


def parse_and_chunk(file_path: str, collection: str, access_roles: list[str]) -> list[dict]:
    """Parse a document with Docling and return a flat list of chunk dicts ready for Qdrant."""
    result = _converter.convert(file_path)
    raw_chunks = list(_chunker.chunk(result.document))
    filename = Path(file_path).name

    parent_id_cache: dict[str, str] = {}
    chunks: list[dict] = []

    for raw in raw_chunks:
        headings: list[str] = getattr(raw.meta, "headings", []) or []
        doc_items: list     = getattr(raw.meta, "doc_items", []) or []
        section_key         = " > ".join(headings) if headings else filename

        # Create a parent (section) chunk the first time we see this section
        if section_key not in parent_id_cache:
            parent_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{filename}:{section_key}"))
            parent_id_cache[section_key] = parent_id
            chunks.append({
                "id":   parent_id,
                "text": section_key,
                "metadata": {
                    "source_document": filename,
                    "collection":      collection,
                    "access_roles":    access_roles,
                    "section_title":   headings[-1] if headings else filename,
                    "page_number":     _page_number(doc_items),
                    "chunk_type":      "heading",
                    "parent_chunk_id": None,
                    "is_parent":       True,
                },
            })

        chunks.append({
            "id":   str(uuid.uuid4()),
            "text": raw.text,
            "metadata": {
                "source_document": filename,
                "collection":      collection,
                "access_roles":    access_roles,
                "section_title":   headings[-1] if headings else filename,
                "page_number":     _page_number(doc_items),
                "chunk_type":      _chunk_type(doc_items),
                "parent_chunk_id": parent_id_cache[section_key],
                "is_parent":       False,
            },
        })

    return chunks
