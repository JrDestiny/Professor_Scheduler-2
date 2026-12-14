# Professor_Scheduler-2
# Professor Schedule Assistant — Fall 2026

This project uses **one CSV input file** for the entire workflow. It retains the ten columns in the uploaded CTEC schedule:

`ID`, `Course Title`, `CR`, `Days`, `Begin`, `End`, `Room`, `Instructor 2025`, `Enroll`, `Enroll #`

The project includes:
- A modular C program that reads the CSV, validates the required columns, and creates a normalized CSV plus a text report.
- A Python importer that loads the generated CSV into a local Neo4j database.
- A local FastAPI web chat interface.
- An Ollama integration for classifying questions and phrasing answers.
- A fixed allowlist of parameterized Cypher queries. The language model does **not** execute generated Cypher.

## Important data limitation

The supplied CSV contains course, meeting, room, instructor, and enrollment fields. It does **not** contain faculty departments, office locations, or office hours. The project therefore does not create or invent those fields, and the chat assistant cannot answer questions about them.

The importer treats each `ID` (for example, `CTEC 350.170`) as a course section. Blank schedule fields remain blank.

## Folder layout

```text
professor_scheduler/
├── Makefile
├── README.md
├── .env.example
├── data/
│   └── course_schedule.csv
├── headers/
│   ├── model.h
│   ├── parser.h
│   ├── output.h
│   └── scheduler.h
├── src/
│   ├── main.c
│   ├── model.c
│   ├── parser.c
│   ├── output.c
│   └── scheduler.c
├── build/
├── output/
├── database/
│   ├── schema.cypher
│   └── import_schedule.py
└── agent/
    ├── app.py
    ├── neo4j_connection.py
    ├── query_handler.py
    ├── requirements.txt
    └── templates/index.html
```

## Requirements

- macOS or Linux
- GCC and `make`
- Python 3.10+
- Neo4j Desktop with a local DBMS
- Ollama (optional for database lookups; required for local-model wording/classification)

## 1. Build and run the C scheduler

Open Terminal and change to this project directory:

```bash
cd professor_scheduler
make clean
make
make run
```

`make run` reads `data/course_schedule.csv` and writes:

- `output/course_schedule.csv` — normalized CSV consumed by the Neo4j importer.
- `output/schedule_report.txt` — readable report and data-quality summary.

You can also run the program directly:

```bash
./build/scheduler data/course_schedule.csv output/course_schedule.csv output/schedule_report.txt
```

The C code is modular and builds `build/libschedule.a` as a static library.

## 2. Create a local Neo4j database

1. Install and open **Neo4j Desktop**.
2. Create a project and add a local DBMS.
3. Set a password and start the DBMS.
4. Confirm that its Bolt connection is `bolt://localhost:7687` (if you use another port, update `.env`).
5. Open the DBMS details and note the password you configured.

Create this project's environment file:

```bash
cp .env.example .env
```

Edit `.env` and replace `NEO4J_PASSWORD` with your actual local Neo4j password. Do not share or commit `.env`.

The importer creates the uniqueness constraints automatically. `database/schema.cypher` is also provided if you want to inspect or run the schema manually in Neo4j's Query tool.

## 3. Import the schedule into Neo4j

Run the C scheduler first, then create a Python virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r agent/requirements.txt
```

Import the generated CSV:

```bash
python database/import_schedule.py output/course_schedule.csv
```

Expected success message:

```text
Imported/updated 56 course sections in Neo4j at bolt://localhost:7687.
```

Running the importer again updates existing course sections rather than creating duplicates. If you later replace the CSV, run `make run` and then the importer again.

## 4. Install and start Ollama

1. Install Ollama from https://ollama.com/download.
2. Open the Ollama application.
3. In Terminal, download a small starter model:

```bash
ollama pull llama3.2:3b
```

4. Confirm that the model is available:

```bash
ollama list
```

If you use another model, change `OLLAMA_MODEL` in `.env` to the exact model name shown by `ollama list`.

Ollama is optional for the database connection itself. The application has a basic fallback response if Ollama is unavailable, but question classification and answer phrasing work best when the model is running.

## 5. Start the web chat

From the project root, with the virtual environment activated:

```bash
make agent
```

Open:

http://127.0.0.1:8000

Use the browser chat to ask questions about course sections, instructors, days, times, rooms, and enrollment.

## Example questions

- When does CTEC 350.170 meet?
- Which courses does Adedoyin, Anthony teach?
- Which courses meet on Monday?
- What courses are assigned to room 108?
- List all instructors.
- List all courses.
- Give me an enrollment summary.

The current query layer supports course lookup, instructor course lists, day schedules, room schedules, instructor lists, course lists, and an enrollment summary. It uses predefined, parameterized Cypher templates rather than executing arbitrary model-generated database commands.

## Troubleshooting

### `make: command not found` or `gcc: command not found`

Install the Xcode Command Line Tools on macOS:

```bash
xcode-select --install
```

### Python package import errors

Make sure the virtual environment is activated and install dependencies again:

```bash
source .venv/bin/activate
pip install -r agent/requirements.txt
```

### Neo4j connection refused

- Confirm the local DBMS is started in Neo4j Desktop.
- Confirm the Bolt URI and port in `.env`.
- Confirm the password and database name in `.env`.

### Import says password is missing

Copy `.env.example` to `.env` and set `NEO4J_PASSWORD`.

### Chat API cannot connect to Neo4j

Check `http://127.0.0.1:8000/api/health` and the Neo4j DBMS status. The browser page and API can start even if Neo4j is not yet connected, but schedule queries need the database.

### Ollama unavailable

Start the Ollama app and check:

```bash
ollama list
```

The API has a fallback formatter, but the local model is recommended for natural-language questions.

## Data handling

- `data/course_schedule.csv` is the sole source input.
- The C scheduler does not modify the source CSV.
- `output/course_schedule.csv` is generated and normalized.
- Neo4j is populated from the generated output, keeping the C scheduler in the data flow.
- The system does not fabricate missing days, times, instructor details, or faculty office information.
