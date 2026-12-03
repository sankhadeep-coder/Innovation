import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database.session import SessionLocal, init_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    init_db()

def test_investigation_queue_prioritization_and_editing():
    # 1. Login as admin
    login_res = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "admin123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Create 3 investigations with different priorities
    inv1_res = client.post(
        "/api/investigations",
        json={
            "user_query": "Track lost backpack near lobby",
            "target_object_type": "backpack",
            "priority": "NORMAL"
        },
        headers=headers
    )
    assert inv1_res.status_code == 200
    inv1 = inv1_res.json()
    assert inv1["priority"] == "NORMAL"

    inv2_res = client.post(
        "/api/investigations",
        json={
            "user_query": "Track stolen laptop at gate",
            "target_object_type": "laptop",
            "priority": "HIGH"
        },
        headers=headers
    )
    assert inv2_res.status_code == 200
    inv2 = inv2_res.json()
    assert inv2["priority"] == "HIGH"

    inv3_res = client.post(
        "/api/investigations",
        json={
            "user_query": "Track lost cell phone in corridor",
            "target_object_type": "phone",
            "priority": "CRITICAL"
        },
        headers=headers
    )
    assert inv3_res.status_code == 200
    inv3 = inv3_res.json()
    assert inv3["priority"] == "CRITICAL"

    # 3. Edit investigation 1 via PATCH
    patch_res = client.patch(
        f"/api/investigations/{inv1['id']}",
        json={
            "target_object_type": "black travel bag",
            "last_known_location": "West Elevator",
            "priority": "CRITICAL"
        },
        headers=headers
    )
    assert patch_res.status_code == 200
    updated_inv1 = patch_res.json()
    assert updated_inv1["target_object_type"] == "black travel bag"
    assert updated_inv1["last_known_location"] == "West Elevator"
    assert updated_inv1["priority"] == "CRITICAL"

    # 4. Reorder queue: Place inv3 first, then inv1, then inv2
    new_order = [inv3["id"], inv1["id"], inv2["id"]]
    reorder_res = client.post(
        "/api/investigations/reorder-queue",
        json={"ordered_ids": new_order},
        headers=headers
    )
    assert reorder_res.status_code == 200
    reordered_list = reorder_res.json()

    # The top 3 should match new_order
    reordered_ids = [item["id"] for item in reordered_list[:3]]
    assert reordered_ids == new_order

    # 5. Fetch investigations list and assert persisted order
    list_res = client.get("/api/investigations", headers=headers)
    assert list_res.status_code == 200
    fetched_list = list_res.json()
    fetched_top_3_ids = [item["id"] for item in fetched_list[:3]]
    assert fetched_top_3_ids == new_order
