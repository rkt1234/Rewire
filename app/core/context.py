from contextvars import ContextVar

# Set by RequestIDMiddleware; read by logging and error handlers.
request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)
