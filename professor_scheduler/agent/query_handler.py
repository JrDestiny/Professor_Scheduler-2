"""Allowlisted, parameterized Cypher queries. User text is never executed as Cypher."""
import json
import os
import re
import requests
from .neo4j_connection import run_read

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

QUERIES = {
    "course_lookup": """
        MATCH (c:Course)
        WHERE replace(toLower(c.id), ' ', '') CONTAINS replace(toLower($term), ' ', '')
           OR toLower(c.title) CONTAINS toLower($term)
        OPTIONAL MATCH (p:Professor)-[:TEACHES]->(c)
        OPTIONAL MATCH (c)-[:HAS_SESSION]->(s:ClassSession)
        RETURN c.id AS id, c.title AS title, c.credit_hours AS credits,
               p.name AS instructor, s.days AS days, s.begin_time AS begin,
               s.end_time AS end, s.room_name AS room,
               c.enrollment_count AS enrollment
        ORDER BY c.id LIMIT 30
    """,
    "instructor_courses": """
        MATCH (p:Professor)
        WHERE toLower(p.name) CONTAINS toLower($name)
        MATCH (p)-[:TEACHES]->(c:Course)
        OPTIONAL MATCH (c)-[:HAS_SESSION]->(s:ClassSession)
        RETURN p.name AS instructor, c.id AS id, c.title AS title,
               s.days AS days, s.begin_time AS begin, s.end_time AS end,
               s.room_name AS room, c.enrollment_count AS enrollment
        ORDER BY c.id LIMIT 60
    """,
    "day_schedule": """
        MATCH (c:Course)-[:HAS_SESSION]->(s:ClassSession)
        WHERE toUpper(s.days) CONTAINS toUpper($day)
        OPTIONAL MATCH (p:Professor)-[:TEACHES]->(c)
        RETURN c.id AS id, c.title AS title, p.name AS instructor,
               s.days AS days, s.begin_time AS begin, s.end_time AS end,
               s.room_name AS room
        ORDER BY s.begin_time, c.id LIMIT 60
    """,
    "room_schedule": """
        MATCH (c:Course)-[:HAS_SESSION]->(s:ClassSession)
        WHERE toLower(s.room_name) CONTAINS toLower($room)
        OPTIONAL MATCH (p:Professor)-[:TEACHES]->(c)
        RETURN c.id AS id, c.title AS title, p.name AS instructor,
               s.days AS days, s.begin_time AS begin, s.end_time AS end,
               s.room_name AS room
        ORDER BY s.days, s.begin_time LIMIT 60
    """,
    "instructor_list": """
        MATCH (p:Professor)
        OPTIONAL MATCH (p)-[:TEACHES]->(c:Course)
        RETURN p.name AS instructor, count(c) AS course_sections
        ORDER BY p.name
    """,
    "course_list": """
        MATCH (c:Course)
        OPTIONAL MATCH (p:Professor)-[:TEACHES]->(c)
        RETURN c.id AS id, c.title AS title, p.name AS instructor
        ORDER BY c.id LIMIT 100
    """,
    "summary": """
        MATCH (c:Course)
        OPTIONAL MATCH (p:Professor)-[:TEACHES]->(c)
        RETURN count(DISTINCT c) AS course_sections,
               count(DISTINCT p) AS instructors,
               sum(toInteger(coalesce(c.enrollment_count, '0'))) AS total_enrollment
    """
}

DAY_CODES = {
    "monday": "M", "mon": "M", "tuesday": "T", "tue": "T",
    "wednesday": "W", "wed": "W", "thursday": "R", "thu": "R",
    "friday": "F", "fri": "F", "saturday": "S", "sat": "S",
    "sunday": "U", "sun": "U"
}

def _ollama_json(prompt):
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "stream": False,
                "format": "json",
                "messages": [
                    {"role": "system", "content":
                     "Classify the user's question about a college course schedule. "
                     "Return ONLY JSON with keys intent, term, instructor, day, room. "
                     "Allowed intents: course_lookup, instructor_courses, day_schedule, "
                     "room_schedule, instructor_list, course_list, summary, unsupported. "
                     "Never produce Cypher or SQL. Use empty strings for unknown values."},
                    {"role": "user", "content": prompt}
                ]
            },
            timeout=90
        )
        response.raise_for_status()
        return json.loads(response.json()["message"]["content"])
    except Exception:
        return None

def classify_question(question):
    # The local model classifies intent only. Its output is checked against a fixed allowlist.
    result = _ollama_json(question)
    if isinstance(result, dict) and result.get("intent") in QUERIES:
        intent = result["intent"]
        if intent == "course_lookup" and result.get("term"):
            return intent, {"term": str(result["term"])[:120]}
        if intent == "instructor_courses" and result.get("instructor"):
            return intent, {"name": str(result["instructor"])[:120]}
        if intent == "day_schedule" and result.get("day"):
            day = str(result["day"]).strip().lower()
            return intent, {"day": DAY_CODES.get(day, day[:1].upper())}
        if intent == "room_schedule" and result.get("room"):
            return intent, {"room": str(result["room"])[:80]}
        if intent in ("instructor_list", "course_list", "summary"):
            return intent, {}

    q = question.strip()
    code = re.search(r"\b[A-Za-z]{2,}\s*\d{2,4}(?:\.\d{1,4})?\b", q)
    if code:
        return "course_lookup", {"term": code.group(0)}
    day_match = re.search(r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Mon|Tue|Wed|Thu|Fri)\b", q, re.I)
    if day_match and any(x in q.lower() for x in ("schedule", "classes", "courses", "meet", "meeting", "on ")):
        day = day_match.group(0).lower()
        return "day_schedule", {"day": DAY_CODES[day]}
    room_match = re.search(r"\broom\s+([A-Za-z0-9/-]+)", q, re.I)
    if room_match:
        return "room_schedule", {"room": room_match.group(1)}
    instructor_match = re.search(
        r"(?:which|what)\s+courses?\s+(?:does|do)\s+(.+?)\s+(?:teach|instruct)(?:\?|$)|"
        r"courses?\s+taught\s+by\s+(.+?)(?:\?|$)|"
        r"(?:schedule|classes)\s+for\s+(.+?)(?:\?|$)", q, re.I
    )
    if instructor_match:
        name = next((part.strip() for part in instructor_match.groups() if part), "")
        if name:
            return "instructor_courses", {"name": name}
    low = q.lower()
    if "list" in low and "instructor" in low:
        return "instructor_list", {}
    if "list" in low and ("course" in low or "class" in low):
        return "course_list", {}
    if any(x in low for x in ("how many", "total enrollment", "overall summary", "overview")):
        return "summary", {}
    return None, {}

def answer_question(question):
    intent, params = classify_question(question)
    if intent is None:
        return {
            "answer": ("I couldn't confidently identify that schedule question. Try asking about a course ID "
                       "(for example, 'When does CTEC 350.170 meet?'), an instructor, a weekday, a room, "
                       "or ask for the course/instructor list."),
            "records": []
        }
    records = run_read(QUERIES[intent], params)
    if not records:
        return {"answer": "I couldn't find matching information in the imported schedule.", "records": []}
    answer = format_with_ollama(question, records)
    return {"answer": answer, "records": records}

def format_with_ollama(question, records):
    prompt = (
        "Answer the user's question using ONLY the schedule records below. "
        "Do not infer office hours, departments, or facts absent from the records. "
        "If a field is blank, say it was not listed. Be concise and readable.\n\n"
        f"Question: {question}\nSchedule records: {json.dumps(records, ensure_ascii=False)}"
    )
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={"model": OLLAMA_MODEL, "stream": False,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=120
        )
        response.raise_for_status()
        return response.json()["message"]["content"].strip()
    except Exception:
        return fallback_format(records)

def fallback_format(records):
    if len(records) == 1 and "course_sections" in records[0]:
        r = records[0]
        return (f"The schedule contains {r.get('course_sections', 0)} course sections, "
                f"{r.get('instructors', 0)} instructors, and "
                f"{r.get('total_enrollment') or 0} total enrolled students.")
    lines = []
    for r in records:
        if "id" in r:
            lines.append(
                f"{r.get('id', '')} — {r.get('title', '')}; "
                f"Instructor: {r.get('instructor') or 'not listed'}; "
                f"Days/time: {r.get('days') or 'not listed'} "
                f"{r.get('begin') or ''}-{r.get('end') or ''}; "
                f"Room: {r.get('room') or 'not listed'}"
            )
        else:
            lines.append(f"{r.get('instructor', '')}: {r.get('course_sections', '')} course sections")
    return "\n".join(lines)
