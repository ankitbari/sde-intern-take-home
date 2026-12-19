from tools.data import faqs

def handle(request):
    """
    request: dict with caller_id, role, args containing query string
    Returns FAQ entries that answer the query.
    Matching is simple: case-insensitive substring match on question or answer.
    """
    query = request.get("args", {}).get("query", "")
    if not query:
        return {"ok": False, "error": {"code": "invalid_request", "message": "query required"}}

    query_lower = query.lower()
    results = []
    for f in faqs:
        # check if query appears in question or answer
        if query_lower in f.get("question", "").lower() or query_lower in f.get("answer", "").lower():
            results.append({
                "faq_id": f["faq_id"],
                "question": f["question"],
                "answer": f["answer"],
                "updated_at": f.get("updated_at"),
            })
    return {"ok": True, "data": {"results": results}}
