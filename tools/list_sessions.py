from tools.data import student_by_id, sessions, get_now, caller_can, coach_assigned

def handle(request):
    """
    request: dict with caller_id, role, args containing student_id and optionally status ("upcoming","past")
    Returns list of sessions matching status.
    """
    caller_id = request.get("caller_id")
    caller_role = request.get("role")
    args = request.get("args", {})
    student_id = args.get("student_id")
    status = args.get("status")  # optional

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
        return {"ok": False, "error": {"code": "forbidden", "message": "Not allowed to view this student's sessions"}>

    # Filter sessions for this student
    student_sessions = [s for s in sessions if s["student_id"] == student_id]

    # Apply status filter if provided
    if status == "upcoming":
        # upcoming means start > now and status scheduled
        now = get_now()
        student_sessions = [
            s for s in student_sessions
            if s.get("start") > now.isoformat() and s.get("status") == "scheduled"
        ]
    elif status == "past":
        now = get_now()
        student_sessions = [
            s for s in student_sessions
            if s.get("start") <= now.isoformat() and s.get("status") != "scheduled"
        ]
    # if status omitted, return all

    # Format output similar to sample_calls
    result = [
        {
            "session_id": s["session_id"],
            "student_id": s["student_id"],
            "type": s.get("type"),
            "mentor_name": s.get("mentor_name"),
            "start": s.get("start"),
            "duration_min": s.get("duration_min"),
            "status": s.get("status"),
            "summary": s.get("summary_for_family"),
        }
        for s in student_sessions
    ]
    return {"ok": True, "data": {"sessions": result}}
