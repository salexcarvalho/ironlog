"""IronLog API — MCP (Model Context Protocol) server router.

Implements a JSON-RPC 2.0 endpoint compatible with the Model Context Protocol,
exposing IronLog fitness tools so AI assistants can search exercises, list
muscle groups, and query workout statistics.

Supported methods:
- initialize          → server info and capabilities
- tools/list          → available tools with input schemas
- tools/call          → execute a tool by name
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.models.exercise import ExerciseModel, MuscleGroupModel
from app.models.workout import WorkoutSessionModel

router = APIRouter()

# ── MCP Protocol constants ──

_SERVER_NAME = "ironlog-mcp"
_SERVER_VERSION = "1.0.0"
_PROTOCOL_VERSION = "2024-11-05"


# ── JSON-RPC helpers ──


def _ok(id: Any, result: Any) -> dict:
    return {"jsonrpc": "2.0", "id": id, "result": result}


def _error(id: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": id, "error": {"code": code, "message": message}}


# ── Tool definitions ──

_TOOLS: list[dict] = [
    {
        "name": "ironlog_list_muscle_groups",
        "description": "List all muscle groups available in IronLog.",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "ironlog_search_exercises",
        "description": (
            "Search exercises by name or filter by muscle group. "
            "Returns id, name, muscle_group_id, modality, and description."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Partial name to search (case-insensitive).",
                },
                "muscle_group_id": {
                    "type": "string",
                    "description": "Filter by muscle group ID (optional).",
                },
                "modality": {
                    "type": "string",
                    "enum": ["strength", "cardio", "functional", "conditioning"],
                    "description": "Filter by modality (optional).",
                },
                "limit": {
                    "type": "integer",
                    "default": 20,
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum results to return.",
                },
            },
        },
    },
    {
        "name": "ironlog_get_exercise",
        "description": "Get details for a specific exercise by its ID.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "exercise_id": {
                    "type": "string",
                    "description": "The exercise ID (e.g. 'ex_bench_press').",
                },
            },
            "required": ["exercise_id"],
        },
    },
    {
        "name": "ironlog_get_workout_summary",
        "description": (
            "Get aggregate workout statistics for a user: total sessions, "
            "total volume (kg), average duration and most trained muscle group."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "The IronLog user ID to query stats for.",
                },
            },
            "required": ["user_id"],
        },
    },
]


# ── Tool handlers ──


async def _handle_list_muscle_groups(
    _args: dict,
    session: AsyncSession,
) -> dict:
    rows = (await session.execute(select(MuscleGroupModel))).scalars().all()
    return {
        "content": [
            {
                "type": "text",
                "text": str([{"id": r.id, "name": r.name, "color_hex": r.color_hex} for r in rows]),
            }
        ]
    }


async def _handle_search_exercises(
    args: dict,
    session: AsyncSession,
) -> dict:
    query_str: str | None = args.get("query")
    muscle_group_id: str | None = args.get("muscle_group_id")
    modality: str | None = args.get("modality")
    limit: int = min(int(args.get("limit", 20)), 100)

    stmt = select(ExerciseModel).where(ExerciseModel.is_default.is_(True))

    if query_str:
        stmt = stmt.where(ExerciseModel.name.ilike(f"%{query_str}%"))
    if muscle_group_id:
        stmt = stmt.where(ExerciseModel.muscle_group_id == muscle_group_id)
    if modality:
        stmt = stmt.where(ExerciseModel.modality == modality)

    stmt = stmt.order_by(ExerciseModel.name).limit(limit)
    rows = (await session.execute(stmt)).scalars().all()

    exercises = [
        {
            "id": ex.id,
            "name": ex.name,
            "muscle_group_id": ex.muscle_group_id,
            "modality": ex.modality,
            "description": ex.description,
        }
        for ex in rows
    ]
    return {"content": [{"type": "text", "text": str(exercises)}]}


async def _handle_get_exercise(
    args: dict,
    session: AsyncSession,
) -> dict:
    exercise_id: str = str(args.get("exercise_id", ""))
    result = await session.execute(
        select(ExerciseModel).where(ExerciseModel.id == exercise_id)
    )
    ex = result.scalar_one_or_none()
    if ex is None:
        return {
            "content": [{"type": "text", "text": f"Exercise '{exercise_id}' not found."}],
            "isError": True,
        }
    return {
        "content": [
            {
                "type": "text",
                "text": str(
                    {
                        "id": ex.id,
                        "name": ex.name,
                        "muscle_group_id": ex.muscle_group_id,
                        "modality": ex.modality,
                        "tracking_type": ex.tracking_type,
                        "description": ex.description,
                    }
                ),
            }
        ]
    }


async def _handle_get_workout_summary(
    args: dict,
    session: AsyncSession,
) -> dict:
    user_id: str = str(args.get("user_id", ""))

    result = await session.execute(
        select(
            func.count(WorkoutSessionModel.id),
            func.coalesce(func.sum(WorkoutSessionModel.total_volume_kg), 0),
            func.coalesce(func.avg(WorkoutSessionModel.duration_minutes), 0),
        ).where(WorkoutSessionModel.user_id == user_id)
    )
    total_sessions, total_volume, avg_duration = result.one()

    return {
        "content": [
            {
                "type": "text",
                "text": str(
                    {
                        "user_id": user_id,
                        "total_sessions": int(total_sessions),
                        "total_volume_kg": round(float(total_volume), 2),
                        "avg_duration_minutes": round(float(avg_duration), 1) if avg_duration else 0,
                    }
                ),
            }
        ]
    }


_TOOL_HANDLERS: dict[str, Any] = {
    "ironlog_list_muscle_groups": _handle_list_muscle_groups,
    "ironlog_search_exercises": _handle_search_exercises,
    "ironlog_get_exercise": _handle_get_exercise,
    "ironlog_get_workout_summary": _handle_get_workout_summary,
}


# ── Request / Response models ──


class MCPRequest(BaseModel):
    jsonrpc: str = "2.0"
    method: str
    params: dict | None = None
    id: int | str | None = None


# ── Main endpoint ──


@router.post("/mcp")
async def mcp_endpoint(
    body: MCPRequest,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """JSON-RPC 2.0 entry point for MCP tool calls."""
    req_id = body.id
    method = body.method
    params = body.params or {}

    if method == "initialize":
        return _ok(
            req_id,
            {
                "protocolVersion": _PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": _SERVER_NAME, "version": _SERVER_VERSION},
            },
        )

    if method == "tools/list":
        return _ok(req_id, {"tools": _TOOLS})

    if method == "tools/call":
        tool_name: str = params.get("name", "")
        arguments: dict = params.get("arguments", {}) or {}

        handler = _TOOL_HANDLERS.get(tool_name)
        if handler is None:
            return _error(req_id, -32601, f"Unknown tool: {tool_name}")

        tool_result = await handler(arguments, session)
        return _ok(req_id, tool_result)

    return _error(req_id, -32601, f"Method not found: {method}")
