from datetime import date
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator

class ExtractionResult(BaseModel):
    employer: str | None = None
    date: date
    hours_worked: float | None = Field(default=None, gt=0)
    amount: int | None = Field(default=None, gt=0)
    transaction_type: Literal["work", "payment"] | None = None
    transaction_subtype: Literal["wage", "payment", "advance"] | None = None
    description: str = ""
    needs_clarification: list[str] = Field(default_factory=list)

class TransactionCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    employer: str = Field(min_length=2, max_length=120)
    date: date
    kind: Literal["work", "payment"]
    subtype: Literal["wage", "payment", "advance"]
    amount: int = Field(gt=0, le=10_000_000)
    hours_worked: float | None = Field(default=None, gt=0, le=24)
    description: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def payments_have_no_hours(self):
        if self.kind == "payment" and self.hours_worked is not None:
            raise ValueError("Payments cannot have hours worked. Hours are only for work entries.")
        return self

class TransactionOut(BaseModel):
    id: int
    employer: str
    date: date
    kind: str
    subtype: str
    amount: int
    hours_worked: float | None
    description: str
    model_config = ConfigDict(from_attributes=True)

class EmployerSummary(BaseModel):
    id: int
    name: str
    total_earned: int
    total_received: int
    outstanding: int
    transaction_count: int

class WeeklySummary(BaseModel):
    start_date: date
    end_date: date
    total_earned: int
    total_received: int
    outstanding_for_period: int
    work_days: int
