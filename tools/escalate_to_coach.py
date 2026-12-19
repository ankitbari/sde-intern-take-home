from tools.data import student_by_id, get_now, caller_can, coach_assigned
import json
import os

BASE = os.path.dirname(__file__)

def handle(request):
    """
    request: dict with caller_id, role, args containing student_id, reason, summary
    Creates a task for the student's coach. Returns task dict.
    """
    caller_id = request.get("caller_id")
    caller_role = request.get("role")
    args = request.get("args", {})
    student_id = args.get("student_id")
    reason = args.get("reason")
    summary = args.get("summary")

    if not student_id or not reason:
        return {"ok": False, "error": {"code": "invalid_request", "message": "student_id and reason required"}}

    # Privacy check: parent or coach can escalate
    allowed = False
    if caller_role == "parent":
        stu = student_by_id.get(student_id)
        if stu and caller_id in stu.get("parent_ids", []):
            allowed = True
    elif caller_role == "coach":
        allowed = coach_assigned(caller_id, student_id)
    elif caller_role == "teen":
        # teen can escalate about themselves maybe
        allowed = (caller_id == student_id)
    else:
        return {"ok": False, "error": {"code": "invalid_request", "message": "Unknown role"}}

    if not allowed:
        return {"ok": False, "error": {"code": "forbidden", "message": "Not allowed to escalate for this student"}}

    # Generate a simple unique task_id
    task_id = f"T-{hash((caller_id, student_id, reason)) % 10000:04d}"

    # Build task object
    task = {
        "task_id": task_id,
        "student_id": student_id,
        "coach_id": student_by_id.get(student_id, {}).get("coach_id"),
        "reason": reason,
        "summary": summary,
    }

    # Log action
    log_action("escalate_to_coach", request, task)

    return {"ok": True, "data": {"task": task}}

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
