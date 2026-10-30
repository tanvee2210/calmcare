import os
import requests
from fastapi.testclient import TestClient

def get_test_client():
    """
    Returns an HTTP client configured for testing.
    Uses requests against the live running backend server (e.g. uvicorn on port 8000)
    to avoid Python 3.14 on Windows AnyIO BlockingPortal deadlocks in Starlette's TestClient,
    or falls back to TestClient.
    """
    base_url = os.environ.get("CALMCARE_TEST_URL", "http://127.0.0.1:8000")
    try:
        r = requests.get(f"{base_url}/api/auth/me", timeout=0.8)
        class RequestsClient:
            def __init__(self, base):
                self.base = base
                self.session = requests.Session()
            def post(self, path, *args, **kwargs):
                return self.session.post(f"{self.base}{path}", *args, **kwargs)
            def get(self, path, *args, **kwargs):
                return self.session.get(f"{self.base}{path}", *args, **kwargs)
            def put(self, path, *args, **kwargs):
                return self.session.put(f"{self.base}{path}", *args, **kwargs)
            def delete(self, path, *args, **kwargs):
                return self.session.delete(f"{self.base}{path}", *args, **kwargs)
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
        return RequestsClient(base_url)
    except Exception:
        from app.main import app
        return TestClient(app)
