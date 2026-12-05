"""Single place to create the Neo4j driver from environment variables."""
import os

from dotenv import load_dotenv
from neo4j import GraphDatabase, Driver

load_dotenv()  # reads .env from the project root

URI = os.getenv("NEO4J_URI", "neo4j://127.0.0.1:7687")
USER = os.getenv("NEO4J_USER", "neo4j")
PASSWORD = os.getenv("NEO4J_PASSWORD")
DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")


def get_driver() -> Driver:
    if not PASSWORD:
        raise RuntimeError("NEO4J_PASSWORD is not set — check your .env file")
    return GraphDatabase.driver(URI, auth=(USER, PASSWORD))