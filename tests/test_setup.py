"""Checks that the libraries are installed. Replace it with your own tests in this folder."""

from fastapi.testclient import TestClient
from main import app


def test_libraries_are_installed():
    import fastapi
    import pandas
    import sklearn

    assert fastapi and pandas and sklearn


def test_invalid_data_is_skipped():
    client = TestClient(app)

    for radius in [-5, 0, 26, "abc"]:
        response = client.get(f"/radius/{radius}")
        assert response.status_code == 422
