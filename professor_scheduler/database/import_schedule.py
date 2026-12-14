#!/usr/bin/env python3
"""Import the C scheduler's normalized CSV into a local Neo4j database."""
import csv
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD", "")
DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

CONSTRAINTS = [
    "CREATE CONSTRAINT course_id_unique IF NOT EXISTS FOR (c:Course) REQUIRE c.id IS UNIQUE",
    "CREATE CONSTRAINT professor_name_unique IF NOT EXISTS FOR (p:Professor) REQUIRE p.name IS UNIQUE",
    "CREATE CONSTRAINT session_course_unique IF NOT EXISTS FOR (s:ClassSession) REQUIRE s.course_id IS UNIQUE",
    "CREATE CONSTRAINT room_name_unique IF NOT EXISTS FOR (r:Classroom) REQUIRE r.name IS UNIQUE",
]

IMPORT_QUERY = """
UNWIND $rows AS row
MERGE (c:Course {id: row.id})
SET c.title = row.title,
    c.credit_hours = row.credit_hours,
    c.enroll = row.enroll,
    c.enrollment_count = row.enrollment_count
MERGE (s:ClassSession {course_id: row.id})
SET s.days = row.days,
    s.begin_time = row.begin_time,
    s.end_time = row.end_time,
    s.room_name = row.room
MERGE (c)-[:HAS_SESSION]->(s)
FOREACH (_ IN CASE WHEN row.instructor <> '' THEN [1] ELSE [] END |
    MERGE (p:Professor {name: row.instructor})
    MERGE (p)-[:TEACHES]->(c)
)
FOREACH (_ IN CASE WHEN row.room <> '' THEN [1] ELSE [] END |
    MERGE (r:Classroom {name: row.room})
    MERGE (s)-[:HELD_IN]->(r)
)
"""

def clean(value):
    return (value or "").strip()

def load_rows(csv_path):
    rows = []
    with open(csv_path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = ["ID", "Course Title", "CR", "Days", "Begin", "End",
                    "Room", "Instructor 2025", "Enroll", "Enroll #"]
        if not reader.fieldnames:
            raise ValueError("CSV file is empty or has no header row.")
        # DictReader preserves exact source header names, including possible trailing spaces.
        normalized = {name.strip().lower(): name for name in reader.fieldnames}
        missing = [name for name in required if name.strip().lower() not in normalized]
        if missing:
            raise ValueError("Missing CSV columns: " + ", ".join(missing))
        for raw in reader:
            row = {
                "id": clean(raw.get(normalized["id"])),
                "title": clean(raw.get(normalized["course title"])),
                "credit_hours": clean(raw.get(normalized["cr"])),
                "days": clean(raw.get(normalized["days"])),
                "begin_time": clean(raw.get(normalized["begin"])),
                "end_time": clean(raw.get(normalized["end"])),
                "room": clean(raw.get(normalized["room"])),
                "instructor": clean(raw.get(normalized["instructor 2025"])),
                "enroll": clean(raw.get(normalized["enroll"])),
                "enrollment_count": clean(raw.get(normalized["enroll #"])),
            }
            if row["id"]:
                rows.append(row)
    if not rows:
        raise ValueError("No course rows found.")
    return rows

def main():
    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "output/course_schedule.csv"
    if not csv_path.is_absolute():
        csv_path = ROOT / csv_path
    if not csv_path.exists():
        raise SystemExit(f"File not found: {csv_path}. Run 'make run' first.")
    if not PASSWORD:
        raise SystemExit("Set NEO4J_PASSWORD in your .env file before importing.")
    rows = load_rows(csv_path)
    with GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD)) as driver:
        driver.verify_connectivity()
        with driver.session(database=DATABASE) as session:
            for statement in CONSTRAINTS:
                session.run(statement).consume()
            session.run(IMPORT_QUERY, rows=rows).consume()
    print(f"Imported/updated {len(rows)} course sections in Neo4j at {URI}.")

if __name__ == "__main__":
    main()
