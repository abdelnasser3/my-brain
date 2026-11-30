"""Tiny tool framework: pydantic args model + handler -> OpenAI/Groq tool schema."""
import copy
from dataclasses import dataclass, field
from typing import Any, Callable

from pydantic import BaseModel
from sqlalchemy.orm import Session


@dataclass
class ToolResult:
    data: Any
    summary: str = ""
    entity_type: str = ""
    entity_ids: list[int] = field(default_factory=list)
    undoable: bool = False


@dataclass
class Tool:
    name: str
    description: str
    args: type[BaseModel]
    handler: Callable[[Session, Any], ToolResult]
    mutates: bool = False


REGISTRY: dict[str, Tool] = {}


def tool(name: str, description: str, args: type[BaseModel], mutates: bool = False):
    def deco(fn):
        REGISTRY[name] = Tool(name, description, args, fn, mutates)
        return fn

    return deco


def _clean(node: Any, defs: dict) -> Any:
    if isinstance(node, dict):
        if "$ref" in node:
            ref = node["$ref"].split("/")[-1]
            merged = copy.deepcopy(defs[ref])
            extra = {k: v for k, v in node.items() if k != "$ref"}
            merged.update(extra)
            return _clean(merged, defs)
        if "anyOf" in node:
            options = [o for o in node["anyOf"] if o.get("type") != "null"]
            if len(options) == 1:
                rest = {k: v for k, v in node.items() if k not in ("anyOf",)}
                merged = {**options[0], **rest}
                return _clean(merged, defs)
        out = {}
        for k, v in node.items():
            if k in ("title", "$defs"):
                continue
            if k == "default" and v is None:
                continue
            if k == "properties":
                out[k] = {pk: _clean(pv, defs) for pk, pv in v.items()}
                continue
            out[k] = _clean(v, defs)
        return out
    if isinstance(node, list):
        return [_clean(x, defs) for x in node]
    return node


def tool_schema(t: Tool) -> dict:
    raw = t.args.model_json_schema()
    params = _clean(raw, raw.get("$defs", {}))
    params.setdefault("properties", {})
    params["type"] = "object"
    return {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": params}}


def all_schemas() -> list[dict]:
    return [tool_schema(t) for t in REGISTRY.values()]
