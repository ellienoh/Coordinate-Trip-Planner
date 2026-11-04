"""Unit tests for utils/geocoding.py."""

from unittest.mock import MagicMock

import pytest
import requests as req

from utils.geocoding import geocode, parse_coordinates, search_locations


class TestSearchLocations:
    def _mock_get(self, monkeypatch, payload):
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        resp.json.return_value = payload
        monkeypatch.setattr("utils.geocoding.requests.get", lambda *a, **kw: resp)
        return resp

    def test_maps_lat_lon_strings_to_float_fields(self, monkeypatch):
        """Nominatim lat/lon strings are converted to float latitude/longitude."""
        self._mock_get(
            monkeypatch,
            [
                {
                    "display_name": "Purdue Memorial Union",
                    "lat": "40.4248",
                    "lon": "-86.9109",
                },
            ],
        )
        results = search_locations("purdue")
        assert len(results) == 1
        assert results[0]["display_name"] == "Purdue Memorial Union"
        assert results[0]["latitude"] == pytest.approx(40.4248)
        assert results[0]["longitude"] == pytest.approx(-86.9109)

    def test_returns_multiple_results(self, monkeypatch):
        """Multiple Nominatim results are all mapped and returned."""
        payload = [
            {"display_name": f"Place {i}", "lat": str(float(i)), "lon": str(float(i))}
            for i in range(5)
        ]
        self._mock_get(monkeypatch, payload)
        assert len(search_locations("test", limit=5)) == 5

    def test_no_results_returns_empty_list(self, monkeypatch):
        """An empty Nominatim response yields []."""
        self._mock_get(monkeypatch, [])
        assert search_locations("zzzzz") == []

    def test_network_error_returns_empty_list(self, monkeypatch):
        """RequestException (timeout, DNS failure, etc.) is caught and yields []."""
        monkeypatch.setattr(
            "utils.geocoding.requests.get",
            MagicMock(side_effect=req.RequestException("connection refused")),
        )
        assert search_locations("purdue") == []

    def test_invalid_json_returns_empty_list(self, monkeypatch):
        """ValueError from .json() is caught and yields []."""
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        resp.json.side_effect = ValueError("not valid json")
        monkeypatch.setattr("utils.geocoding.requests.get", lambda *a, **kw: resp)
        assert search_locations("purdue") == []

    def test_empty_query_returns_empty_list(self):
        """Blank query short-circuits without making a network call."""
        assert search_locations("") == []

    def test_whitespace_query_returns_empty_list(self):
        """Whitespace-only query short-circuits without making a network call."""
        assert search_locations("   ") == []

    def test_limit_forwarded_to_nominatim(self, monkeypatch):
        """The limit kwarg is passed through in the Nominatim request params."""
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        resp.json.return_value = []
        captured: dict = {}

        def fake_get(url, params, **kw):
            captured["params"] = params
            return resp

        monkeypatch.setattr("utils.geocoding.requests.get", fake_get)
        search_locations("test", limit=3)
        assert captured["params"]["limit"] == 3

    def test_format_json_param_always_sent(self, monkeypatch):
        """format=json is always included in the Nominatim request."""
        resp = MagicMock()
        resp.raise_for_status = MagicMock()
        resp.json.return_value = []
        captured: dict = {}

        def fake_get(url, params, **kw):
            captured["params"] = params
            return resp

        monkeypatch.setattr("utils.geocoding.requests.get", fake_get)
        search_locations("test")
        assert captured["params"]["format"] == "json"


class TestGeocode:
    def test_returns_lat_lon_tuple(self, monkeypatch):
        """geocode() returns a (latitude, longitude) float tuple for the best match."""
        monkeypatch.setattr(
            "utils.geocoding.search_locations",
            lambda q, limit=1: [
                {"display_name": "...", "latitude": 40.4248, "longitude": -86.9109}
            ],
        )
        result = geocode("purdue")
        assert result == pytest.approx((40.4248, -86.9109))

    def test_no_results_returns_none(self, monkeypatch):
        """geocode() returns None when no location matches."""
        monkeypatch.setattr("utils.geocoding.search_locations", lambda q, limit=1: [])
        assert geocode("zzzzz") is None


class TestParseCoordinates:
    def test_valid_pair_returned_as_floats(self):
        lat, lon = parse_coordinates({"latitude": 40.4248, "longitude": -86.9109})
        assert lat == pytest.approx(40.4248)
        assert lon == pytest.approx(-86.9109)

    def test_both_absent_returns_none_tuple(self):
        assert parse_coordinates({}) == (None, None)

    def test_only_latitude_raises(self):
        with pytest.raises(ValueError, match="together"):
            parse_coordinates({"latitude": 40.4})

    def test_only_longitude_raises(self):
        with pytest.raises(ValueError, match="together"):
            parse_coordinates({"longitude": -86.9})

    def test_string_values_raise(self):
        with pytest.raises(ValueError, match="numbers"):
            parse_coordinates({"latitude": "40.4", "longitude": "-86.9"})

    def test_boolean_values_raise(self):
        with pytest.raises(ValueError, match="numbers"):
            parse_coordinates({"latitude": True, "longitude": False})

    @pytest.mark.parametrize(
        "lat,lon",
        [
            (91, 0),
            (-91, 0),
            (0, 181),
            (0, -181),
        ],
    )
    def test_out_of_range_raises(self, lat, lon):
        with pytest.raises(ValueError, match="out of range"):
            parse_coordinates({"latitude": lat, "longitude": lon})
