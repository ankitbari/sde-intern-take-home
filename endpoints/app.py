import copy
import json
import os
import traceback
from flask import Flask, request, jsonify

app = Flask(__name__)

BASE = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------------
# Load data and original snapshots
# ----------------------------------------------------------------------
import sys
sys.path.insert(0, os.path.join(BASE, "tools"))

from tools.data import (
    students,
    parents,
    coaches,
    roadmaps,
    sessions,
    progress_logs,
    faqs,
    get_now,
    set_now,
    caller_can,
    coach_assigned,
)

# Set the "now" from meta.json (already loaded in data.py)
set_now("2026-12-21T10:00:00+05:30")

# Original snapshots for reset
original_students = copy.deepcopy(students)
original_parents = copy.deepcopy(parents)
original_coaches = copy.deepcopy(coaches)
original_roadmaps = copy.deepcopy(roadmaps)
original_sessions = copy.deepcopy(sessions)
original_progress_logs = copy.deepcopy(progress_logs)
original_faqs = copy.deepcopy(faqs)

# ----------------------------------------------------------------------
# Tools registry
# ----------------------------------------------------------------------
from tools.list_students import handle as list_students_handle
from tools.get_roadmap import handle as get_roadmap_handle
from tools.list_sessions import handle as list_sessions_handle
from tools.get_progress import handle as get_progress_handle
from tools.search_faqs import handle as search_faqs_handle
from tools.reschedule_session import handle as reschedule_session_handle
from tools.escalate_to_coach import handle as escalate_to_coach_handle
from tools.log_feedback import handle as log_feedback_handle

TOOL_HANDLERS = {
    "list_students": list_students_handle,
    "get_roadmap": get_roadmap_handle,
    "list_sessions": list_sessions_handle,
    "get_progress": get_progress_handle,
    "search_faqs": search_faqs_handle,
    "reschedule_session": reschedule_session_handle,
    "escalate_to_coach": escalate_to_coach_handle,
    "log_feedback": log_feedback_handle,
}

# ----------------------------------------------------------------------
# Reset helper
# ----------------------------------------------------------------------
def full_reset():
    global students, parents, coaches, roadmaps, sessions, progress_logs, faqs
    students[:] = copy.deepcopy(original_students)
    parents[:] = copy.deepcopy(original_parents)
    coaches[:] = copy.deepcopy(original_coaches)
    roadmaps[:] = copy.deepcopy(original_roadmaps)
    sessions[:] = copy.deepcopy(original_sessions)
    progress_logs[:] = copy.deepcopy(original_progress_logs)
    faqs[:] = copy.deepcopy(original_faqs)
    # clear action log
    log_path = os.path.join(BASE, "actions_log.jsonl")
    with open(log_path, "w", encoding="utf-8") as f:
        pass  # truncate

# ----------------------------------------------------------------------
# Routes
# ----------------------------------------------------------------------


@app.route("/tools/<tool_name>", methods=["POST"])
def tool_endpoint(tool_name):
    if tool_name not in TOOL_HANDLERS:
        return jsonify({"ok": False, "error": {"code": "invalid_request", "message": f"Unknown tool: {tool_name}"}}), 400

    try:
        req = request.get_json(force=True)
    except Exception:
        return jsonify({"ok": False, "error": {"code": "invalid_request", "message": "Invalid JSON"}}), 400

    # All requests must have caller_id, role, args
    caller_id = req.get("caller_id")
    role = req.get("role")
    args = req.get("args", {})

    if not caller_id or not role:
        return jsonify({"ok": False, "error": {"code": "invalid_request", "message": "missing caller_id or role"}}), 400

    handler = TOOL_HANDLERS[tool_name]
    # Add caller_id and role to the request dict so tool can use if needed
    req["caller_id"] = caller_id
    req["role"] = role

    try:
        response = handler(req)
        # Ensure response shape ok/data/error
        return jsonify(response)
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({"ok": False, "error": {"code": "internal", "message": str(e)}}), 500


@app.route("/tools", methods=["GET"])
def list_tools_endpoint():
    """
    Return JSON describing each tool: name, description, args schema.
    """
    descriptions = {
        "list_students": {
            "description": "List students the caller can act for, optionally filtered by name.",
            "args_schema": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Optional name filter (case‑insensitive)"}
                },
                "required": [],
            },
        },
        "get_roadmap": {
            "description": "Get goals and milestones for a student.",
            "args_schema": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "Student identifier"}
                },
                "required": ["student_id"],
            },
        },
        "list_sessions": {
            "description": "Get a student's sessions, filtered by status if desired.",
            "args_schema": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "Student identifier"},
                    "status": {
                        "type": "string",
                        "enum": ["upcoming", "past"],
                        "description": "Filter sessions: upcoming, past, or omit for all",
                    },
                },
                "required": ["student_id"],
            },
        },
        "get_progress": {
            "description": "Get progress entries for a student within a date range.",
            "args_schema": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "Student identifier"},
                    "from": {"type": "string", "description": "Start date inclusive (YYYY‑MM‑DD)"},
                    "to": {"type": "string", "description": "End date inclusive (YYYY‑MM‑DD)"},
                },
                "required": ["student_id"],
            },
        },
        "search_faqs": {
            "description": "Search the FAQ database for entries matching a query.",
            "args_schema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query string"}
                },
                "required": ["query"],
            },
        },
        "reschedule_session": {
            "description": "Move a session to a new datetime. Only parents, coaches, or the teen themselves may call.",
            "args_schema": {
                "type": "object",
                "properties": {
                    "session_id": {"type": "string", "description": "Session identifier"},
                    "new_datetime": {
                        "type": "string",
                        "description": "New start time in ISO 8601 format with timezone",
                    },
                },
                "required": ["session_id", "new_datetime"],
            },
        },
        "escalate_to_coach": {
            "description": "Create a task for the student's coach. Usually a parent or the coach themselves.",
            "args_schema": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "Student identifier"},
                    "reason": {"type": "string", "description": "Reason for escalation"},
                    "summary": {"type": "string", "description": "Brief summary"},
                },
                "required": ["student_id", "reason"],
            },
        },
        "log_feedback": {
            "description": "Record feedback or a complaint from a student (or parent/coach on their behalf).",
            "args_schema": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "Student identifier"},
                    "text": {"type": "string", "description": "Feedback text"},
                },
                "required": ["student_id", "text"],
            },
        },
    }
    return jsonify({"tools": descriptions})


@app.route("/reset", methods=["POST"])
def reset_endpoint():
    """
    Restore original dataset and clear the action log.
    """
    full_reset()
    return jsonify({"ok": True, "message": "Data reset to original state"})


# ----------------------------------------------------------------------
# Run the app
# ----------------------------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
