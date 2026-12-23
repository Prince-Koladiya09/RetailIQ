import numpy as np
from pydantic import BaseModel, Field


class Price(BaseModel):
    price: float = Field(default=20, gt=0)
    volume: int = Field(default=100, ge=1)
    cost: float = Field(gt=0)
    lower: float = Field(default=15, gt=0)
    upper: float = Field(default=28, gt=0)
    capacity: int = Field(default=150, ge=0)
    elasticity: float = Field(default=-2, ge=-6, le=0)

    def simulate(self):
        if self.lower >= self.upper:
            raise ValueError("invalid bounds")
        grid = np.linspace(self.lower, self.upper, 101)
        scenarios = []
        for e in (self.elasticity, self.elasticity - 0.5, min(0, self.elasticity + 0.5)):
            volume = np.minimum(self.capacity, self.volume * (grid / self.price) ** e)
            contribution = (grid - self.cost) * volume
            i = contribution.argmax()
            scenarios.append(
                dict(
                    assumed_elasticity=e,
                    price=grid[i],
                    units=volume[i],
                    contribution=contribution[i],
                )
            )
        return dict(scenarios=scenarios, warning="Assumptions only. No price changes.")
