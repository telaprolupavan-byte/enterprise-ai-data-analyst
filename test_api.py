import os

from unittest.mock import patch
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from api import app


def test_api():

    with patch.dict(os.environ, {
        "ANALYTICS_API_KEY": "test-api-key",
        "WALMART_DB_PASSWORD": "test-db-password"
    }):

        with patch("api.build_agent_graph") as mock_graph:

            mock_graph.return_value.invoke.return_value = {
                "messages": [
                    AIMessage(content="Test business answer")
                ]
            }

            client = TestClient(app)

            # Test 1: Health check

            response = client.get("/health")

            assert response.status_code == 200

            print("Health check: PASS")

            # Test 2: Missing API key

            response = client.post(
                "/analyze",
                json={"question": "Total sales?"}
            )

            assert response.status_code == 401

            print("Missing API key: PASS")

            # Test 3: Invalid API key

            response = client.post(
                "/analyze",
                headers={"X-API-Key": "wrong-key"},
                json={"question": "Total sales?"}
            )

            assert response.status_code == 401

            print("Invalid API key: PASS")

            # Test 4: Input validation

            response = client.post(
                "/analyze",
                headers={"X-API-Key": "test-api-key"},
                json={"question": ""}
            )

            assert response.status_code == 422

            print("Input validation: PASS")

            mock_graph.assert_not_called()

            # Test 5: Authorized request

            response = client.post(
                "/analyze",
                headers={"X-API-Key": "test-api-key"},
                json={"question": "Total sales?"}
            )

            assert response.status_code == 200

            assert response.json()["answer"] == "Test business answer"

            mock_graph.assert_called_once()

            print("Authorized request: PASS")


if __name__ == "__main__":

    test_api()