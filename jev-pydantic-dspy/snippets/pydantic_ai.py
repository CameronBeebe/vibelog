import json
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.typesafe import TypeSafeModel

class PassageCheck(BaseModel):
    """Judge a passage against a claim."""
    supports: float = Field(ge=0, le=1, description="Does the `passage` support the `claim`?")
    undercuts: float = Field(ge=0, le=1, description="Does the `passage` argue against the `claim`?")

agent = Agent(TypeSafeModel("jev-latest"), output_type=PassageCheck)
out = agent.run_sync(json.dumps(state)).output
