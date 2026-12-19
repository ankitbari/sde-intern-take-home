from tools.data import sessions, student_by_id, get_now, caller_can, coach_assigned
import json
import os

BASE = os.path.dirname(__file__)

def handle(request):
    """
    request: dict with caller_id, role, args containing session_id and new_datetime
    Returns ok:true and updated session data, or error.
    """
    caller_id = request.get("caller_id")
    caller_role = request.get("role")
    args = request.get("args", {})
    session_id = args.get("session_id")
    new_datetime = args.get("new_datetime")

    if not session_id or not new_datetime:
        return {"ok": False, "error": {"code": "invalid_request", "message": "session_id and new_datetime required"}}

    # Find session
    session = None
    for s in sessions:
        if s["session_id"] == session_id:
            session = s
            break
    if not session:
        return {"ok": False, "error": {"code": "not_found", "message": "Session not found"}}

    # Privacy check: caller must be parent or coach of the student
    student_id = session["student_id"]
    allowed = False
    if caller_role == "parent":
        stu = student_by_id.get(student_id)
        if stu and caller_id in stu.get("parent_ids", []):
            allowed = True
    elif caller_role == "coach":
        allowed = coach_assigned(caller_id, student_id)
    elif caller_role == "teen":
        # teen can only reschedule their own session
        allowed = (caller_id == student_id)
    else:
        return {"ok": False, "error": {"code": "invalid_request", "message": "Unknown role"}}

    if not allowed:
        return {"ok": False, "error": {"code": "forbidden", "message": "Not allowed to reschedule this session"}>

    # Optionally validate new_datetime is after now? We'll accept any ISO string.
    # Update session start time
    session["start"] = new_datetime
    # Also update status maybe keep scheduled

    # Persist changed sessions back to file (optional)
    # Write entire sessions.json with updated data
    with open(os.path.join(BASE, "data", "sessions.json"), "w", encoding="utf-8") as f:
        json.dump(load_sessions(), f, ensure_ascii=False, indent=2)

    # Log action
    log_action("reschedule_session", request, {"session_id": session_id, "new_datetime": new_datetime, "session": session})

    return {"ok": True, "data": {"session": {
        "session_id": session["session_id"],
        "student_id": session["student_id"],
        "type": session.get("type"),
        "mentor_name": session.get("mentor_name"),
        "start": session.get("start"),
        "duration_min": session.get("duration_min"),
        "status": session.get("status"),
        "summary": session.get("summary_for_family"),
    }}}

def load_sessions():
    """Reload sessions from data file (in case we need fresh copy)."""
    import json
    with open(os.path.join(BASE, "data", "sessions.json"), "r", encoding="utf-8") as f:
        return json.load(f)

def log_action(tool, request, result):
    """Append a JSON line to actions_log.jsonl."""
    log_entry = {
        "tool": tool,
        "caller_id": request.get("caller_id"),
        "role": request.get("role"),
        "args": request.get("args", {}),
        "result": result,
        "timestamp": get_now().isoformat() if get_now() else None,
    }
    log_path = os.path.join(BASE, "actions_log.jsonl")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_entry) + "\n")
