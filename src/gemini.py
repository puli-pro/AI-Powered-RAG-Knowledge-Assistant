"""One place for how Gemini is called: the key, the timeout, retries and readable errors."""
import importlib
import os
import time

RETRY_AFTER = (2, 8)             # seconds before the second and third try
TEMPORARY = {429, 500, 502, 503, 504}


class ServiceError(RuntimeError):
    """An outside service failed. This is never the same as "not in the documents"."""


def _network_errors() -> tuple[type[Exception], ...]:
    """Timeouts and dropped connections. The Gemini library has used both httpx and httpx2, whose
    errors are unrelated classes, so whichever is installed is included."""
    found = [OSError]
    for name in ("httpx", "httpx2"):
        try:
            found.append(importlib.import_module(name).HTTPError)
        except ImportError:
            pass
    return tuple(found)


def _daily(error) -> bool:
    """A daily limit, unlike a per-minute one, will not pass by waiting a few seconds."""
    return error.code == 429 and "perday" in str(error).lower().replace(" ", "")


class Gemini:
    service = "Gemini"

    def __init__(self):
        self._client = None

    def _connect(self):
        from google import genai
        from google.genai import types

        if self._client is None:
            key = os.getenv("GEMINI_API_KEY", "").strip()
            if not key:
                raise ServiceError("GEMINI_API_KEY is missing. Copy .env.example to .env and add your key.")
            self._client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=30_000))
        return self._client

    def _call(self, request):
        """Run request(client). Only failures that may pass on their own are tried again."""
        from google.genai import errors

        client, network_errors = self._connect(), _network_errors()
        for wait in (*RETRY_AFTER, None):
            try:
                return request(client)
            except errors.APIError as error:
                problem, cause = self._explain(error), error
                if error.code not in TEMPORARY or _daily(error):
                    raise ServiceError(problem) from error
            except network_errors as error:
                problem, cause = f"The {self.service} could not be reached.", error
            if wait is None:
                raise ServiceError(problem) from cause
            time.sleep(wait)

    def _explain(self, error) -> str:
        if _daily(error):
            return f"The {self.service} has used up its free requests for today."
        if error.code == 429:
            return f"The {self.service} has reached its request limit. Wait a minute and try again."
        hint = " Check GEMINI_API_KEY." if error.code in (401, 403) or "api key" in str(error).lower() else ""
        return f"The {self.service} refused the request ({error.code}).{hint}"
