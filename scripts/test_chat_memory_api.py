
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.api.dependencies import get_current_user


client = TestClient(app)


def make_user(user_id, department_id, role_name="employee"):
    return SimpleNamespace(
        id=user_id,
        department_id=department_id,
        is_active=True,
        role=SimpleNamespace(
            name=role_name,
            permissions=[
                SimpleNamespace(name="chat:use")
            ],
        ),
    )


def fake_graph(**kwargs):
    return {
        "route": "general_query",
        "message": "General query completed.",
        "question": kwargs["question"],
        "standalone_question": kwargs["question"],
        "conversation_history": [],
    }


try:
    print("\nTEST 1: Unauthenticated request")

    app.dependency_overrides.clear()

    response = client.post(
        "/api/v1/chat/ask",
        json={"question": "Explain Python."},
    )

    print("HTTP:", response.status_code)
    assert response.status_code == 401

    print("PASS: Unauthenticated request rejected.")


    print("\nTEST 2: Assigned employee")

    employee = make_user(1, 2)

    app.dependency_overrides[get_current_user] = lambda: employee

    with patch(
        "app.api.chat.run_routing_graph",
        side_effect=fake_graph,
    ) as mocked_graph:

        response = client.post(
            "/api/v1/chat/ask",
            json={
                "question": "Explain Python variables.",
                "limit": 7,
                "thread_id": "api-security-test-001",
            },
        )

        print("HTTP:", response.status_code)
        assert response.status_code == 200

        args = mocked_graph.call_args.kwargs

        assert args["user_id"] == 1
        assert args["department_id"] == 2
        assert args["is_admin"] is False
        assert args["limit"] == 7
        assert args["thread_id"] == "api-security-test-001"

        print("PASS: Authenticated identity and department forwarded.")
        print("PASS: Retrieval limit and thread ID forwarded.")


    print("\nTEST 3: Unassigned employee")

    unassigned_employee = make_user(2, None)

    app.dependency_overrides[get_current_user] = (
        lambda: unassigned_employee
    )

    with patch(
        "app.api.chat.run_routing_graph",
        side_effect=fake_graph,
    ) as mocked_graph:

        response = client.post(
            "/api/v1/chat/ask",
            json={"question": "Explain Python."},
        )

        print("HTTP:", response.status_code)

        assert response.status_code == 403
        mocked_graph.assert_not_called()

        print("PASS: Unassigned employee rejected.")


    print("\nTEST 4: Admin access")

    admin = make_user(99, None, "admin")

    app.dependency_overrides[get_current_user] = lambda: admin

    with patch(
        "app.api.chat.run_routing_graph",
        side_effect=fake_graph,
    ) as mocked_graph:

        response = client.post(
            "/api/v1/chat/ask",
            json={"question": "Explain Python."},
        )

        print("HTTP:", response.status_code)
        assert response.status_code == 200

        args = mocked_graph.call_args.kwargs

        assert args["user_id"] == 99
        assert args["is_admin"] is True
        assert args["department_id"] is None

        print("PASS: Admin access derived from authenticated role.")


    print("\nTEST 5: Invalid retrieval limit")

    response = client.post(
        "/api/v1/chat/ask",
        json={
            "question": "Explain Python.",
            "limit": 20,
        },
    )

    print("HTTP:", response.status_code)
    assert response.status_code == 422

    print("PASS: Invalid retrieval limit rejected.")

    print("\nALL CHAT API SECURITY TESTS PASSED")

finally:
    app.dependency_overrides.clear()
