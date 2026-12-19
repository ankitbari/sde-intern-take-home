from tools.data import student_by_id, get_now, caller_can
import json
import os

BASE = os.path.dirname(__file__)

def handle(request):
    """
    request: dict with caller_id, role, args containing student_id, text
    Records feedback/complaint. Returns feedback object.
    """
    caller_id = request.get("caller_id")
    caller_role = request.get("role")
    args = request.get("args", {})
    student_id = args.get("student_id")
    text = args.get("text")

    if not student_id or not text:
        return {"ok": False, "error": {"code": "invalid_request", "message": "student_id and text required"}}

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
        return {"ok": False, "error": {"code": "forbidden", "message": "Not allowed to log feedback for this student"}}

    # Generate feedback_id
    feedback_id = f"FB-{hash((caller_id, student_id, text)) % 10000:04d}"

    feedback = {
        "feedback_id": feedback_id,
        "student_id": student_id,
        "text": text,
    }

    # Log action
    log_action("log_feedback", request, feedback)

    return {"ok": True, "data": {"feedback": feedback}}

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
