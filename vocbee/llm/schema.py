"""Tiny JSON-schema subset validator (object/array/string/integer/number/boolean/null,
enum, required, additionalProperties=false, minItems/maxItems, minLength).

OpenAI enforces the schema server-side (strict structured output); DeepSeek only
offers JSON mode, so every response is validated locally as well."""

from __future__ import annotations

from typing import Any


class SchemaError(ValueError):
    pass


_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
    "null": type(None),
}


def _type_ok(value: Any, t: str) -> bool:
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, _TYPES[t])


def validate(value: Any, schema: dict, path: str = "$") -> None:
    types = schema.get("type")
    if types is not None:
        types = [types] if isinstance(types, str) else types
        if not any(_type_ok(value, t) for t in types):
            raise SchemaError(f"{path}: expected {types}, got {type(value).__name__}")
    if "enum" in schema and value not in schema["enum"]:
        raise SchemaError(f"{path}: {value!r} not in {schema['enum']}")
    if isinstance(value, str) and "minLength" in schema and len(value) < schema["minLength"]:
        raise SchemaError(f"{path}: string shorter than {schema['minLength']}")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                raise SchemaError(f"{path}: missing required key {key!r}")
        if schema.get("additionalProperties") is False:
            extra = set(value) - set(props)
            if extra:
                raise SchemaError(f"{path}: unexpected keys {sorted(extra)}")
        for key, sub in props.items():
            if key in value:
                validate(value[key], sub, f"{path}.{key}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            raise SchemaError(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise SchemaError(f"{path}: more than {schema['maxItems']} items")
        if "items" in schema:
            for i, item in enumerate(value):
                validate(item, schema["items"], f"{path}[{i}]")


def strict_for_openai(schema: dict) -> dict:
    """OpenAI strict mode rejects some keywords (minItems/maxItems/minLength are
    fine in recent versions, but we strip them to be safe) — local validation
    still enforces them."""
    drop = {"minItems", "maxItems", "minLength"}
    if isinstance(schema, dict):
        return {k: strict_for_openai(v) for k, v in schema.items() if k not in drop}
    if isinstance(schema, list):
        return [strict_for_openai(v) for v in schema]
    return schema
