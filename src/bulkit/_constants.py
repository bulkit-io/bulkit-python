from __future__ import annotations

DEFAULT_BASE_URL = "https://api.bulkit.io"
API_PREFIX = "/public/v1"

DEFAULT_TIMEOUT = 60.0
DEFAULT_MAX_RETRIES = 2

INITIAL_RETRY_DELAY = 0.5
MAX_RETRY_DELAY = 8.0
MAX_RETRY_AFTER = 60.0

MAX_IDEMPOTENCY_KEY_LENGTH = 255
# Leaves room for the ":start" / ":complete" suffixes used by media.upload_multipart.
MAX_MULTIPART_IDEMPOTENCY_KEY_LENGTH = 246
