from pydantic import BaseModel
from pydantic_extra_types.pendulum_dt import DateTime as PendulumDateTime
from whenever import TimeDelta, ZonedDateTime


class WheneverEvent(BaseModel):
    start: ZonedDateTime
    duration: TimeDelta


class PendulumEvent(BaseModel):
    dt: PendulumDateTime
