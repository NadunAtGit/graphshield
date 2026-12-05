"""Neo4j access helpers. The driver is created once at startup (see main.py)."""
from fastapi import Request
from neo4j import RoutingControl

from src.utils.neo4j_conn import DATABASE


def read(request: Request, query: str, **params) -> list[dict]:
    records, _, _ = request.app.state.driver.execute_query(
        query, parameters_=params, database_=DATABASE, routing_=RoutingControl.READ,
    )
    return [r.data() for r in records]