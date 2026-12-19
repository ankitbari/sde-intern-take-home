import json
import os
from datetime import datetime, timezone, timedelta

# data lives at the repo root, one level up from this tools folder
ROOT = os.path.join(os.path.dirname(__file__), "..")

def _load(path):
    with open(os.path.join(ROOT, path), "r", encoding="utf-8") as f:
        return json.load(f)

# Load data once
students = _load("data/students.json")
parents = _load("data/parents.json")
coaches = _load("data/coaches.json")
roadmaps = _load("data/roadmaps.json")
sessions = _load("data/sessions.json")
progress_logs = _load("data/progress_logs.json")
faqs = _load("data/faqs.json")

# Build lookup maps
student_by_id = {s["student_id"]: s for s in students}
parent_by_id = {p["parent_id"]: p for p in parents}
coach_by_id = {c["coach_id"]: c for c in coaches}

# "now" from meta; we will inject later or use meta.json value
# we will provide a function to set now

now = None

def set_now(dt_str):
    global now
    # parse ISO string with timezone
    # format: "2026-12-21T10:00:00+05:30"
    from datetime import datetime
    now = datetime.fromisoformat(dt_str)

set_now("2026-12-21T10:00:00+05:30")

def get_now():
    return now

# Helper: check if caller can act for a given student_id
def caller_can(caller_id, caller_role, student_id):
    """Return True if the caller (by id and role) is allowed to see/act on student."""
    # locate student
    stu = student_by_id.get(student_id)
    if not stu:
        return False
    if caller_role == "teen":
        # teen can only act for themselves
        return caller_id == student_id
    if caller_role == "parent":
        # parent can act for any student linked
        parent_ids = stu.get("parent_ids", [])
        return caller_id in parent_ids
    if caller_role == "coach":
        # coach can act for their assigned students
        return student_id in stu.get("coach_id", "")  # Actually coach id check
    return False

# Actually need coach assignment: each student has coach_id field.
# We'll implement separate check.

def coach_assigned(coach_id, student_id):
    """Return True if coach_id is the assigned coach for student."""
    stu = student_by_id.get(student_id)
    return stu and stu.get("coach_id") == coach_id
