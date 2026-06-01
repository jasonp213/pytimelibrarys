# compare the python datetime librarys

env: 
- python=3.13
- macos M4 pro

timehandle librarys:
- datetime: std py>=3.13
- Whenever: https://github.com/ariebovenberg/whenever
- Arrrow: https://github.com/arrow-py/arrow
- Pendulum: https://github.com/python-pendulum/pendulum

## comparement 

### benchmark 

> compare serilize and deserilize

### Whenver Pydantic integration

whenever guide notes: https://github.com/ariebovenberg/whenever/blob/dff2171d0ee61bae897d76d46070392838aade67/docs/guide/parsing.md?plain=1#L88

```{warning}
Pydantic support is still in beta and may change in the future.
Whenever's parsing is stricter then Pydantic's default `datetime` parsing
behavior. More flexible parsing may be added in the future.
```
```python
>>> from pydantic import BaseModel
>>> from whenever import ZonedDateTime, TimeDelta
...
>>> class Event(BaseModel):
...     start: ZonedDateTime
...     duration: TimeDelta
...
>>> event = Event(
...     start=ZonedDateTime(2023, 2, 23, hour=20, tz="Europe/Amsterdam"),
...     duration=TimeDelta(hours=2, minutes=30),
... )
>>> d = event.model_dump_json()
'{"start":"2023-02-23T20:00:00+01:00[Europe/Amsterdam]","duration":"PT2H30M"}'
```

pendulum office pydantic extra support
```python
from pydantic import BaseModel
from pydantic_extra_types.pendulum_dt import DateTime
class test_model(BaseModel):
    dt: DateTime
print(test_model(dt='2021-01-01T00:00:00+00:00'))
# > test_model(dt=DateTime(2021, 1, 1, 0, 0, 0, tzinfo=FixedTimezone(0, name="+00:00")))
```  

