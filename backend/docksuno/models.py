from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateReceipt(Input):
    po_id: str = Field(min_length=1, max_length=100)
    delivery_id: str = Field(min_length=1, max_length=100)

    @field_validator("po_id", "delivery_id")
    @classmethod
    def nonblank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Cannot be blank")
        return value


class Revision(Input):
    expected_revision: StrictInt = Field(ge=1)


class LinePatch(Input):
    line_id: str = Field(min_length=1, max_length=100)
    received: StrictInt = Field(ge=0)
    damaged: StrictInt = Field(ge=0)


class UpdateLines(Revision):
    lines: list[LinePatch] = Field(min_length=1, max_length=50)


class ReadbackToken(Revision):
    token: str = Field(min_length=1, max_length=200)


class Reason(Revision):
    reason: str = Field(min_length=1, max_length=500)

    @field_validator("reason")
    @classmethod
    def nonblank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("A reason is required")
        return value


class Commit(Revision):
    idempotency_key: str = Field(min_length=1, max_length=200)


class Reverse(Reason):
    idempotency_key: str = Field(min_length=1, max_length=200)
