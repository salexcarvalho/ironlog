"""IronLog API — Response Envelope Middleware.

Wraps all responses in the standard format:
{
  "success": true,
  "data": { ... },
  "meta": {
    "requestId": "...",
    "timestamp": "..."
  }
}
"""

import uuid
import json
import time
from datetime import datetime, timezone
from fastapi import Request
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import BaseHTTPMiddleware


class ResponseEnvelopeMiddleware(BaseHTTPMiddleware):
    """Wrap responses in standard envelope + add request ID."""

    @staticmethod
    def _extract_set_cookie_headers(response: Response) -> list[bytes]:
        """Collect all raw Set-Cookie headers from original response."""
        cookies: list[bytes] = []
        for key, value in response.raw_headers:
            if key.lower() == b"set-cookie":
                cookies.append(value)
        return cookies

    @staticmethod
    def _apply_set_cookie_headers(response: Response, cookies: list[bytes]) -> None:
        """Attach Set-Cookie headers to wrapped response preserving duplicates."""
        for value in cookies:
            response.raw_headers.append((b"set-cookie", value))

    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        start_time = time.time()

        response = await call_next(request)
        process_time = time.time() - start_time

        excluded_paths = {
            request.app.openapi_url,
            request.app.docs_url,
            request.app.redoc_url,
        }
        if request.url.path in excluded_paths:
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = f"{process_time:.3f}"
            return response

        if response.status_code in (204, 304):
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = f"{process_time:.3f}"
            return response

        # Only wrap JSON responses
        content_type = response.headers.get("content-type", "")
        if "application/json" not in content_type:
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = f"{process_time:.3f}"
            return response

        # Extract body
        body_chunks = []
        async for chunk in response.body_iterator:
            body_chunks.append(chunk)
        body = b"".join(body_chunks)

        headers = dict(response.headers)
        # Set-Cookie can appear multiple times; preserve it via raw headers.
        headers.pop("set-cookie", None)
        headers.pop("Set-Cookie", None)
        headers["X-Request-ID"] = request_id
        headers["X-Process-Time"] = f"{process_time:.3f}"
        headers.pop("content-length", None)
        set_cookie_headers = self._extract_set_cookie_headers(response)

        if not body:
            return Response(
                content=body,
                status_code=response.status_code,
                headers=headers,
                media_type=content_type,
            )

        # Try to parse and wrap
        try:
            data = json.loads(body)
            # Skip if already wrapped (has 'success' key)
            if isinstance(data, dict) and "success" in data:
                passthrough = JSONResponse(
                    status_code=response.status_code,
                    content=data,
                    headers=headers,
                )
                self._apply_set_cookie_headers(passthrough, set_cookie_headers)
                return passthrough

            envelope = {
                "success": 200 <= response.status_code < 400,
                "data": data,
                "meta": {
                    "requestId": request_id,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "processTime": f"{process_time:.3f}s",
                },
            }
            wrapped = JSONResponse(
                status_code=response.status_code,
                content=envelope,
                headers=headers,
            )
            self._apply_set_cookie_headers(wrapped, set_cookie_headers)
            return wrapped
        except (json.JSONDecodeError, TypeError):
            return Response(
                content=body,
                status_code=response.status_code,
                headers=headers,
                media_type=content_type,
            )
