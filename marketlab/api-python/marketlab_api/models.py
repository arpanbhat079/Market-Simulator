from pydantic import BaseModel, Field, model_validator


class AgentMix(BaseModel):
    market_maker: int = Field(40, ge=0, le=100)
    momentum: int = Field(30, ge=0, le=100)
    noise: int = Field(30, ge=0, le=100)

    @model_validator(mode="after")
    def nonzero(self):
        if self.market_maker + self.momentum + self.noise <= 0:
            raise ValueError("at least one strategy weight must be positive")
        return self


class SimulationConfig(BaseModel):
    agent_count: int = Field(20, ge=1, le=200)
    mix: AgentMix = Field(default_factory=AgentMix)
    tick_count: int = Field(200, ge=1, le=2000)
    volatility: float = Field(0.15, ge=0.001, le=5.0)
    seed: int = Field(42, ge=0, le=2_147_483_647)


class SimulationCreated(BaseModel):
    id: str
    status: str
