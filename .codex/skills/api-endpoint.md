# Skill: API Endpoint (Codex)

## Purpose
Create a new FastAPI endpoint for IronLog following project patterns.

## Required Context
- Target router: `api/app/routers/[domain].py`
- Related models: `api/app/models/[domain].py`
- Auth requirement: which RBAC role(s) need access

## Pattern to Follow

```python
# Router endpoint pattern
@router.get("/{resource_id}", response_model=ResourceResponse)
async def get_resource(
    resource_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ResourceResponse:
    """Get resource by ID."""
    statement = select(Resource).where(
        Resource.id == resource_id,
        Resource.gym_id == current_user.gym_id,  # ALWAYS include gym_id
    )
    result = await session.exec(statement)
    resource = result.first()
    if not resource:
        raise HTTPException(status_code=404, detail="Resource not found")
    return resource
```

## Checklist
- [ ] `gym_id` in WHERE clause
- [ ] `Depends(get_current_user)` present
- [ ] Pydantic schema for request/response
- [ ] Correct HTTP status codes
- [ ] Rate limiting if sensitive endpoint
- [ ] CSRF handled (FastAPI middleware covers this)
