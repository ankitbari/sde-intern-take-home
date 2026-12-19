from tools.data import students, student_by_id, caller_can, coach_assigned, get_now

def handle(request):
    """
    request: dict with keys caller_id, role, args
    args may contain "name" optional filter
    Returns dict ok true/false and data.
    """
    caller_id = request.get("caller_id")
    caller_role = request.get("role")
    args = request.get("args", {})
    name_filter = args.get("name")

    # Determine which students caller can see
    if caller_role == "teen":
        # only themselves
        students_list = [s for s in students if s["student_id"] == caller_id]
    elif caller_role == "parent":
        # students whose parent_ids includes caller_id
        students_list = [s for s in students if caller_id in s.get("parent_ids", [])]
    elif caller_role == "coach":
        # students assigned to any coach? Actually coach knows their own ID from context;
        # but we don't have coach_id in request. We'll assume caller_id is coach_id.
        # Return students where coach_id matches caller_id
        students_list = [s for s in students if s.get("coach_id") == caller_id]
    else:
        return {"ok": False, "error": {"code": "invalid_request", "message": "Unknown role"}}

    # optional name filter (case-insensitive)
    if name_filter:
        students_list = [s for s in students_list if name_filter.lower() in s.get("name", "").lower()]

    # format output: only expose student_id, name, grade, coach_id, status
    result = [
        {
            "student_id": s["student_id"],
            "name": s["name"],
            "grade": s.get("grade"),
            "coach_id": s.get("coach_id"),
            "status": s.get("status"),
        }
        for s in students_list
    ]
    return {"ok": True, "data": {"students": result}}
