from typing import Literal

from analytics.generated.api.default import add, multiply
from analytics.generated.client import Client
from analytics.generated.models import Operands, Result


class InvalidResponse(Exception):
    pass


type Operation = Literal["add", "multiply"]


def calculate(client: Client, op: Operation, a: int, b: int) -> int:
    endpoint = add if op == "add" else multiply
    try:
        result = endpoint.sync(client=client, body=Operands(a=a, b=b))
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        # The generated decoder assumes a JSON object with a value field.
        raise InvalidResponse from exc
    if not isinstance(result, Result) or type(result.value) is not int:
        raise InvalidResponse
    return result.value
