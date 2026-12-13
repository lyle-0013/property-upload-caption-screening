from src.property_moderation import PropertyUpload, screen_and_store


class MemoryStore:
    def __init__(self):
        self.calls = []

    def upload(self, image, filename):
        self.calls.append((image, filename))
        return "image-123"


def test_maintenance_request_is_published_but_private_document_is_held():
    store = MemoryStore()
    maintenance = PropertyUpload("tap.jpg", b"jpeg", "Kitchen tap is leaking", "maintenance")
    private_document = PropertyUpload("lease.jpg", b"jpeg", "Lease includes a bank account", "tenant_document")

    published = screen_and_store(maintenance, store)
    held = screen_and_store(private_document, store)

    assert published.state == "published"
    assert published.image_id == "image-123"
    assert held.state == "held"
    assert len(store.calls) == 1

