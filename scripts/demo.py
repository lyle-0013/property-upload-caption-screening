import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.property_moderation import PropertyUpload, screen_and_store


class DemoStore:
    def upload(self, image: bytes, filename: str) -> str:
        return "demo-image-001"


request = PropertyUpload("inspection.jpg", b"demo image", "Inspection reminder: replace the hallway bulb", "inspection")
print(screen_and_store(request, DemoStore()))
