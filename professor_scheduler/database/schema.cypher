// Run once in the Neo4j Browser/Query tool. The importer also creates these constraints.
CREATE CONSTRAINT course_id_unique IF NOT EXISTS
FOR (c:Course) REQUIRE c.id IS UNIQUE;

CREATE CONSTRAINT professor_name_unique IF NOT EXISTS
FOR (p:Professor) REQUIRE p.name IS UNIQUE;

CREATE CONSTRAINT session_course_unique IF NOT EXISTS
FOR (s:ClassSession) REQUIRE s.course_id IS UNIQUE;

CREATE CONSTRAINT room_name_unique IF NOT EXISTS
FOR (r:Classroom) REQUIRE r.name IS UNIQUE;
