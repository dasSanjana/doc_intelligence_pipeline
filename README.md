No, Pydantic's BaseModel does not accept positional arguments when initializing a model—all field values must be passed as keyword arguments.

In Pydantic, both Field(default_factory=list) and = [] safely create a fresh, independent empty list for every model instance. Unlike standard Python classes or dataclasses—where = [] causes all instances to share and mutate the exact same list—Pydantic internally deep-copies mutable default values during initialization.


In Python, @property is a built-in decorator that lets you access a method like a regular attribute (without parentheses ()), computing its value dynamically on the fly whenever you read it.

Including it in outputs (@computed_field): If you want is_valid included when converting your model to a dictionary or JSON (such as in a FastAPI response), stack Pydantic's @computed_field decorator right above @property.

 A standard @property is computed on the fly and will not appear when you call doc1.model_dump() or doc1.model_dump_json().

model_dump_json(indent=2) converts your Pydantic model into a formatted, human-readable JSON string with 2 spaces of indentation per nested level.