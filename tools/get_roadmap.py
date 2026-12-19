from tools.data import student_by_id, roadmaps, get_now, caller_can, coach_assigned

def handle(request):
    """
    request: dict with caller_id, role, args containing student_id
    Returns roadmap data if allowed, else forbidden.
    """
    caller_id = request.get("caller_id")
    caller_role = request.get("role")
    args = request.get("args", {})
    student_id = args.get("student_id")

    if not student_id:
        return {"ok": False, "error": {"code": "invalid_request", "message": "student_id required"}}

    # Privacy check
    # teen can see own roadmap, parent if linked, coach if assigned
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
        return {"ok": False, "error": {"code": "forbidden", "message": "Not allowed to view this roadmap"}}

    roadmap = roadmaps.get(student_id)
    if not roadmap:
        return {"ok": False, "error": {"code": "not_found", "message": "Roadmap not found for this student"}}

    # Return the roadmap as-is (already structured)
    return {"ok": True, "data": roadmap}
