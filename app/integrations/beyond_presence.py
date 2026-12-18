import httpx
from app.core.config import settings


class BeyondPresenceAdapter:
    def create_session(self, interview_id: str) -> dict:
        if not settings.beyond_presence_api_key:
            return {"configured": False, "reason": "Beyond Presence is not configured"}
        if not settings.beyond_presence_api_url:
            return {"configured": False, "reason": "Beyond Presence API URL is not configured"}
        headers = {"Authorization": f"Bearer {settings.beyond_presence_api_key}"}
        response = httpx.post(
            settings.beyond_presence_api_url.rstrip("/") + "/sessions",
            headers=headers,
            json={"interview_id": interview_id},
            timeout=10,
        )
        response.raise_for_status()
        return {"configured": True, **response.json()}

    def end_session(self, session_id: str) -> dict:
        if not settings.beyond_presence_api_key or not settings.beyond_presence_api_url:
            return {"ended": True}
        headers = {"Authorization": f"Bearer {settings.beyond_presence_api_key}"}
        response = httpx.post(
            settings.beyond_presence_api_url.rstrip("/") + f"/sessions/{session_id}/end",
            headers=headers,
            timeout=10,
        )
        response.raise_for_status()
        return {"ended": True}
