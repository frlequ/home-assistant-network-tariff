from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

import pytest

from custom_components.elektro_network_tariff.sensor import (
    ElektroNetworkTariffSensor,
)
from custom_components.elektro_network_tariff.uro_api import (
    UroApiError,
)


@pytest.fixture
def api():
    client = MagicMock()
    client.async_get_tariff = AsyncMock(return_value={
        "current_tariff": 1,
        "next_different_tariff_block": 2,
        "block_start_hour": 7,
        "block_end_hour": 14,
        "is_high_season": True,
        "network_load": "High",
    })
    return client


@pytest.fixture
def sensor(api):
    entity = ElektroNetworkTariffSensor(
        "Test Tariff", "test_tariff", api
    )
    entity.async_write_ha_state = MagicMock()
    return entity


@pytest.fixture(autouse=True)
def fixed_time():
    now = datetime(
        2026, 12, 9, 10, 0,
        tzinfo=ZoneInfo("Europe/Ljubljana"),
    )

    with patch(
        "custom_components.elektro_network_tariff.sensor.dt_util.now",
        return_value=now,
    ):
        yield


@pytest.mark.asyncio
async def test_api_primary(sensor):
    await sensor.async_update()

    assert sensor.native_value == 1
    assert sensor.extra_state_attributes["source"] == "uro_api"
    assert sensor.extra_state_attributes["api_available"] is True
    assert sensor.extra_state_attributes["tariff_match"] is True


@pytest.mark.asyncio
async def test_local_fallback(sensor, api):
    api.async_get_tariff.side_effect = UroApiError("Offline")

    await sensor.async_update()

    assert sensor.native_value == 1
    assert sensor.extra_state_attributes["source"] == "local"
    assert sensor.extra_state_attributes["api_available"] is False
    assert sensor.extra_state_attributes["api_tariff"] is None
    assert sensor.extra_state_attributes["tariff_match"] is None


@pytest.mark.asyncio
async def test_api_wins_on_mismatch(sensor, api):
    api.async_get_tariff.return_value["current_tariff"] = 2

    await sensor.async_update()

    assert sensor.native_value == 2
    assert sensor.extra_state_attributes["api_tariff"] == 2
    assert sensor.extra_state_attributes["local_tariff"] == 1
    assert sensor.extra_state_attributes["tariff_match"] is False


@pytest.mark.asyncio
async def test_no_retry_when_api_available(sensor, api):
    await sensor.async_update()
    api.async_get_tariff.reset_mock()

    await sensor._handle_retry(None)

    api.async_get_tariff.assert_not_awaited()


@pytest.mark.asyncio
async def test_retry_when_api_unavailable(sensor, api):
    api.async_get_tariff.side_effect = UroApiError("Offline")

    await sensor.async_update()
    api.async_get_tariff.reset_mock()

    await sensor._handle_retry(None)

    api.async_get_tariff.assert_awaited_once()
    assert sensor.extra_state_attributes["source"] == "local"


@pytest.mark.asyncio
async def test_api_recovery(sensor, api):
    api.async_get_tariff.side_effect = UroApiError("Offline")

    await sensor.async_update()

    api.async_get_tariff.side_effect = None

    await sensor._handle_retry(None)

    assert sensor.extra_state_attributes["source"] == "uro_api"
    assert sensor.extra_state_attributes["api_available"] is True

    api.async_get_tariff.reset_mock()

    await sensor._handle_retry(None)

    api.async_get_tariff.assert_not_awaited()