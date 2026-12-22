"""Small HTTP helper for the ingest commands. The only place in src/herd/ that touches the network.

Tests never call it: they pass a recorded response in place of `get_bytes`.
"""
import ssl
import time
import urllib.error
import urllib.request

USER_AGENT = "herd-portfolio-project"   # generic on purpose: no personal details go to any service
RETRY_STATUS = {429, 500, 502, 503, 504}   # data quality setting, not a model parameter


def _context():
    """Verify certificates, using certifi's bundle when it is installed (pip install -e '.[ingest]')."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


class HttpError(RuntimeError):
    def __init__(self, status, url, body=""):
        super().__init__(f"HTTP {status} for {url}: {body[:200]}")
        self.status = status


def get_bytes(url, headers=None, retries=4, backoff=2.0, timeout=60, sleep=time.sleep):
    """GET with retries and exponential backoff on timeouts and 5xx. Raises HttpError otherwise."""
    last = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=_context()) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            last = HttpError(e.code, url, e.read().decode("utf-8", "replace"))
            if e.code not in RETRY_STATUS:
                raise last
        except (urllib.error.URLError, TimeoutError) as e:
            last = HttpError(0, url, str(e))
        if attempt < retries:
            sleep(backoff * 2 ** attempt)
    raise last
