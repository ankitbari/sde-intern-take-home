from tools.data import progress_logs, student_by_id, get_now, caller_can, coach_assigned

def handle(request):
    """
    request: dict with caller_id, role, args containing student_id, from (optional date string), to (optional date string)
    Returns list of progress entries within date range (inclusive).
    Dates format in data: "YYYY-MM-DD". We'll compare as strings.
    """
    caller_id = request.get("caller_id")
    caller_role = request.get("role")
    args = request.get("args", {})
    student_id = args.get("student_id")
    f = args.get("from")  # optional
    t = args.get("to")      # optional

    if not student_id:
        return {"ok": False, "error": {"code": "invalid_request", "message": "student_id required"}}

    # Privacy check
    allowed = False
    if caller_role == "teen":
        allowed = (caller_id == student_id)
    elif caller_role == "parent":
        stu = student_by_id.get(student_id)
        if stu and caller_id in stu.get("parent_ids", []):
            allowed = True
    elif caller_role == "coach":
        allowed = coach_assigned(caller_id, student_id)
    else:
        return {"ok": False, "error": {"code": "invalid_request", "message": "Unknown role"}}

    if not allowed:
        return {"ok": False, "error": {"code": "forbidden", "message": "Not allowed to view this student's progress"}}

    # Filter progress logs for student
    entries = [e for e in progress_logs if e["student_id"] == student_id]

    # Apply date range filter inclusive
    if f or t:
        # parse dates as strings; data dates are "YYYY-MM-DD"
        # ensure f and t are in same format
        filtered = []
        for e in entries:
            d = e["date"]
            if f and d < f:
                continue
            if t and d > t:
                continue
            filtered.append(e)
        entries = filtered
    # If no range, return all (already)

    # Format output
    result = [
        {
            "log_id": e["log_id"],
            "student_id": e["student_id"],
            "date": e["date"],
            "text": e["text"],
        }
        for e in entries
    ]
    return {"ok": True, "data": {"entries": result}}
