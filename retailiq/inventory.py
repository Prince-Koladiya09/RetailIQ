from pydantic import BaseModel, Field
from scipy.optimize import Bounds, LinearConstraint, milp


class Inventory(BaseModel):
    demand: float = Field(default=60, ge=0)
    stock: int = Field(default=10, ge=0)
    inbound: int = Field(default=0, ge=0)
    pack: int = Field(default=6, gt=0)
    cost: float = Field(default=5, gt=0)
    holding: float = Field(default=1, gt=0)
    shortage: float = Field(default=12, gt=0)
    budget: float = Field(default=500, ge=0)
    capacity: int = Field(default=100, ge=0)
    minimum: int = Field(default=0, ge=0)

    def solve(self):
        supply = self.stock + self.inbound
        # Pack count + shortage - surplus must match net demand.
        target = self.demand - supply
        upper = min(self.capacity - supply, self.budget / self.cost) / self.pack
        if upper < self.minimum / self.pack:
            return dict(status="infeasible")
        result = milp(
            [self.cost * self.pack, self.shortage, self.holding],
            integrality=[1, 0, 0],
            bounds=Bounds([self.minimum / self.pack, 0, 0], [upper, float("inf"), float("inf")]),
            constraints=LinearConstraint([[self.pack, 1, -1]], target, target),
            options={"time_limit": 2},
        )
        if not result.success:
            return dict(status=result.message)
        return dict(
            status="optimal",
            proposed_units=round(result.x[0]) * self.pack,
            expected_cost=result.fun,
            shortage=result.x[1],
            surplus=result.x[2],
            no_order_cost=max(0, target) * self.shortage + max(0, -target) * self.holding,
            manual_review=True,
        )
