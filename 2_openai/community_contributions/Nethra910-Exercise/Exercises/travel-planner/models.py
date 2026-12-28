from pydantic import BaseModel, Field, ConfigDict
from typing import List

class TravelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = Field(min_length=2)
    destination: str = Field(min_length=2)
    days: int = Field(gt=0, le=30)
    budget: float = Field(gt=0)
    interests: List[str] = Field(min_length=1)
    travelers: int = Field(gt=0, le=50)


class DailyPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day: int = Field(gt=0)
    location: str
    activities: List[str]
    food_recommendations: List[str]
    estimated_cost: float = Field(ge=0)


class TravelResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trip_summary: str
    destination: str
    total_days: int = Field(gt=0)
    daily_itinerary: List[DailyPlan]
    total_estimated_cost: float = Field(ge=0)
    travel_tips: List[str]


class input_review(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_valid: bool
    reasoning: str
    missing_information: List[str] = Field(default_factory=list)


class output_review(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_valid: bool
    reasoning: str
    issues: List[str] = Field(default_factory=list)


