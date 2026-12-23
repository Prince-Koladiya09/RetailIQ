from math import ceil

from pydantic import BaseModel, Field
from scipy.stats import norm


class Plan(BaseModel):
    hypothesis: str = "Assignment changes mean spend"
    unit: str = "customer"
    metric: str = "spend"
    effect: float = Field(default=2, ge=-10, le=10)
    n: int = Field(default=2000, ge=50, le=10000)
    alpha: float = Field(default=0.05, gt=0, lt=0.5)
    power: float = Field(default=0.8, gt=0.5, lt=1)
    mde: float = Field(default=2, gt=0)

    def per_arm(self, sd=10):
        return ceil(
            2 * ((norm.ppf(1 - self.alpha / 2) + norm.ppf(self.power)) * sd / self.mde) ** 2
        )

    def binary(self, p=0.5, delta=0.05):
        return ceil(
            2 * p * (1 - p) * ((norm.ppf(1 - self.alpha / 2) + norm.ppf(self.power)) / delta) ** 2
        )
