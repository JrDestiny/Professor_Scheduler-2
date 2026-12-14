import os
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD", "")
DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

_driver = None

def get_driver():
    global _driver
    if not PASSWORD:
        raise RuntimeError("NEO4J_PASSWORD is missing. Copy .env.example to .env and set it.")
    if _driver is None:
        _driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))
    return _driver

def run_read(query, parameters=None):
    driver = get_driver()
    with driver.session(database=DATABASE) as session:
        return [record.data() for record in session.run(query, parameters or {})]

def close_driver():
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None
