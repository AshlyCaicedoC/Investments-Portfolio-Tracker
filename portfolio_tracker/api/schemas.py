# pydantic models: the check at the door. Every request body is checked here before it
# reaches the services. They only check the shape of the request (fields present, the
# right type, not too long). The business rules (amount > 0, enough cash...) stay in
# the services, which still enforce them.
import json
from decimal import Decimal, InvalidOperation

from flask import request
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class RequestValidationError(Exception):
    # raised when a body is not valid; the error handler turns it into a 400
    # with the list of every problem, by field
    def __init__(self, problems):
        super().__init__("The request body is not valid.")
        self.problems = problems


def to_decimal(value, field_name):
    # money and quantities travel as text, so a JSON number is refused
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be text, for example \"10.50\"")
    try:
        number = Decimal(value.strip())
    except InvalidOperation:
        raise ValueError(f"{field_name} must be a number written as text, for example \"10.50\"")
    if not number.is_finite():
        raise ValueError(f"{field_name} must be a finite number")
    return number


class RequestModel(BaseModel):
    # strips spaces from text, and refuses fields the API doesn't know
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class DepositRequest(RequestModel):
    amount: Decimal

    @field_validator("amount", mode="before")
    @classmethod
    def amount_is_text(cls, value):
        return to_decimal(value, "amount")


class AssetRequest(RequestModel):
    # lengths match the database columns
    ticker: str = Field(min_length=1, max_length=10)
    issuer: str = Field(min_length=1, max_length=100)


class PortfolioRequest(RequestModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=255)


class TradeRequest(RequestModel):
    ticker: str = Field(min_length=1, max_length=10)
    quantity: Decimal

    @field_validator("quantity", mode="before")
    @classmethod
    def quantity_is_text(cls, value):
        return to_decimal(value, "quantity")


def read_body(model):
    # reads the raw body ourselves so any JSON number becomes a Decimal straight
    # from its text, never a float; then the pydantic model checks every field
    raw = request.get_data(as_text=True)
    try:
        data = json.loads(raw, parse_float=Decimal)
    except ValueError:
        raise RequestValidationError(
            [{"field": "body", "problem": "The body must be valid JSON."}]
        )

    if not isinstance(data, dict):
        raise RequestValidationError(
            [{"field": "body", "problem": "The body must be a JSON object."}]
        )

    try:
        return model.model_validate(data)
    except ValidationError as error:
        problems = []
        for issue in error.errors():
            field = ".".join(str(part) for part in issue["loc"]) or "body"
            message = issue["msg"].removeprefix("Value error, ")
            problems.append({"field": field, "problem": message})
        raise RequestValidationError(problems)
