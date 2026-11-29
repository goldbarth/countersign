"""Data format of the suggestions, modelled on FHIR but not validated against it.

Values such as doses are kept as strings exactly as dictated. Converting them would mean
interpreting them ("1.000" or "1,000"), and the fact check could no longer compare them.
"""

from typing import Annotated, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Condition(Model):
    resource_type: Literal["Condition"] = "Condition"
    name: str = Field(min_length=1)
    verification_status: Literal["confirmed", "provisional", "refuted"]
    clinical_status: Literal["active", "resolved"] | None
    """None for refuted conditions, as in FHIR."""


class MedicationStatement(Model):
    resource_type: Literal["MedicationStatement"] = "MedicationStatement"
    name: str = Field(min_length=1)
    status: Literal["active", "intended", "stopped", "not-taken"]
    dose: str | None = None
    dose_unit: str | None = None
    frequency: str | None = None
    duration: str | None = None


class Observation(Model):
    resource_type: Literal["Observation"] = "Observation"
    name: str = Field(min_length=1)
    presence: Literal["present", "absent"]
    value: str | None = None
    unit: str | None = None


Entry = Annotated[
    Condition | MedicationStatement | Observation, Field(discriminator="resource_type")
]


class Draft(Model):
    """What an extractor returns, before the fact check."""

    entry: Entry
    evidence: str
    """The passage the entry comes from, copied from the dictation."""
    confidence: float = Field(ge=0, le=1)


class FactCheck(Model):
    status: Literal["supported", "unsupported"]
    problems: tuple[str, ...] = ()
    start: int | None = None
    """Position of the evidence in the dictation, in Unicode code points."""
    end: int | None = None


class Suggestion(Draft):
    fact_check: FactCheck


class ExtractionError(Exception):
    """The extractor produced no usable result. An empty result is not an error."""


class ModelUnavailableError(ExtractionError):
    """The model could not be asked at all, so trying again later can help."""


class Extractor(Protocol):
    @property
    def name(self) -> str: ...

    def extract(self, text: str) -> list[Draft]: ...
