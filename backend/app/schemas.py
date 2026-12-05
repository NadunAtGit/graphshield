"""Response models. Field descriptions appear in the /docs page."""
from enum import Enum

from pydantic import BaseModel, Field


class RiskBand(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class KnownClass(str, Enum):
    illicit = "illicit"
    licit = "licit"
    unknown = "unknown"


class Transaction(BaseModel):
    txId: int
    timeStep: int
    knownClass: KnownClass = Field(description="CONFIRMED label from the dataset (ground truth)")
    riskScore: float = Field(ge=0, le=1, description="PREDICTED probability of being illicit")
    riskBand: RiskBand = Field(description="PREDICTED risk band")
    scorePeriod: str = Field(description="'training (in-sample)' scores are optimistic")
    inDegree: int
    outDegree: int


class TransactionPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[Transaction]


class GraphNode(BaseModel):
    txId: int
    knownClass: KnownClass
    riskScore: float
    riskBand: RiskBand
    distance: int = Field(description="Hops from the centre transaction (0 = centre)")


class GraphEdge(BaseModel):
    source: int
    target: int


class Neighbourhood(BaseModel):
    centre: int
    hops: int
    totalNeighbours: int
    truncated: bool
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class GroupContribution(BaseModel):
    group: str
    contribution: float


class FeatureContribution(BaseModel):
    feature: str
    group: str
    value: float
    contribution: float


class Explanation(BaseModel):
    txId: int
    riskScore: float
    riskBand: RiskBand
    baseValue: float
    groups: list[GroupContribution]
    topFeatures: list[FeatureContribution]
    note: str


class InvestigationContext(BaseModel):
    txId: int
    neighboursWithin2Hops: int
    highRiskWithin2Hops: int = Field(description="PREDICTED high-risk neighbours")
    upstreamHighRisk: int = Field(description="PREDICTED high-risk transactions money came from (≤2 hops)")
    downstreamHighRisk: int = Field(description="PREDICTED high-risk transactions money went to (≤2 hops)")
    confirmedIllicitWithin2Hops: int = Field(description="CONFIRMED illicit neighbours")
    hopsToNearestConfirmedIllicit: int | None
    pathToNearestConfirmedIllicit: list[int]


class Overview(BaseModel):
    totalTransactions: int
    byKnownClass: dict[str, int]
    byRiskBand: dict[str, int]
    crosstab: list[dict]
    model: dict