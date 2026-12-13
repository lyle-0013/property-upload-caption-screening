from __future__ import annotations

import json
import base64
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Protocol
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class PropertyUpload:
    filename: str
    image: bytes
    caption: str
    kind: str


@dataclass(frozen=True)
class Screening:
    state: str
    reason: str
    image_id: str | None = None


class ImageStore(Protocol):
    def upload(self, image: bytes, filename: str) -> str:
        pass


class InfraiError(RuntimeError):
    def __init__(self, detail: Any, status: int):
        super().__init__(str(detail))
        self.detail = detail
        self.status = status


class InfraiImageStore:
    def __init__(self, key: str | None = None, opener: Callable[..., Any] = urlopen):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.opener = opener

    def upload(self, image: bytes, filename: str) -> str:
        idempotency_key = uuid.uuid4().hex
        body = json.dumps({
            "file": base64.b64encode(image).decode("ascii"),
            "filename": filename,
            "idempotency_key": idempotency_key,
        }).encode("utf-8")
        request = Request(
            "https://api.infrai.cc/v1/image/upload",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
            },
        )
        for attempt in range(4):
            response = self.opener(request)
            envelope = json.loads(response.read().decode())
            if not envelope.get("ok"):
                raise InfraiError(envelope.get("error"), response.status)
            if response.status == 429:
                retry_after = response.headers.get("Retry-After")
                time.sleep(float(retry_after) if retry_after else 2**attempt)
                continue
            data = envelope.get("data") or {}
            return str(data["image_id"])
        raise InfraiError("upload retry limit reached", 429)


HELD_TERMS = ("password", "bank account", "phone number", "hate", "threat")


def screen_caption(caption: str) -> tuple[str, str]:
    lowered = caption.casefold()
    if any(term in lowered for term in HELD_TERMS):
        return "held", "caption needs review"
    if not caption.strip():
        return "held", "caption is required"
    return "approved", "caption accepted"


def screen_and_store(request: PropertyUpload, store: ImageStore) -> Screening:
    state, reason = screen_caption(request.caption)
    if state == "held":
        return Screening("held", reason)
    image_id = store.upload(request.image, request.filename)
    return Screening("published", reason, image_id)
