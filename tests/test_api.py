# tests/test_api.py — REST API Integration Tests
import pytest
from fastapi.testclient import TestClient
from server import app

client = TestClient(app)

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "version" in data
    assert data["docs"] == "/docs"

def test_system_health():
    response = client.get("/api/v1/system/health")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["success"] is True
    assert json_data["data"]["components"]["database_sqlite"] == "connected"

def test_list_roles():
    response = client.get("/api/v1/roles")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["success"] is True
    assert "BSC_NURSING" in json_data["data"]
    assert "TECHNICAL_STAFF" in json_data["data"]

def test_list_candidates_paginated():
    response = client.get("/api/v1/candidates?page=1&limit=5")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["success"] is True
    assert "meta" in json_data
    assert json_data["meta"]["limit"] == 5
    assert len(json_data["data"]) <= 5

def test_analytics_kpis():
    response = client.get("/api/v1/analytics/kpis")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["success"] is True
    assert "total_applications" in json_data["data"]
    assert "overall_selection_rate" in json_data["data"]

def test_export_csv():
    response = client.get("/api/v1/export/csv")
    assert response.status_code == 200
    assert "text/csv" in response.headers.get("content-type", "")
    assert "Candidate UUID,Full Name,Email" in response.text

