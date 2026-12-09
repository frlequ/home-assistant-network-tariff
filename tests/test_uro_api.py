"""Tests for the URO API client."""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from zoneinfo import ZoneInfo

import aiohttp
import pytest

from custom_components.elektro_network_tariff.uro_api import (
    UroApi,
    UroApiError,
)


def create_response():
    return {
        "casovniBlokTrenutni": {
            "casovniBlok": {
                "casovniBlokId": 1,
                "uraOd": 7,
                "uraDo": 14,
            },
            "sezonaCasovnegaBloka": {
                "sezonaID": 1,
            },
            "obremenjenostOmrezja": {
                "naziv": "Najvišja obremenitev omrežja",
            },
        },
        "casovniBlokNaslednji": {
            "casovniBlok": {
                "casovniBlokId": 2,
                "uraOd": 14,
                "uraDo": 16,
            },
        },
    }


def create_session(payload):
    response = MagicMock()
    response.json = AsyncMock(return_value=payload)

    session = MagicMock()
    session.get.return_value.__aenter__ = AsyncMock(
        return_value=response
    )
    session.get.return_value.__aexit__ = AsyncMock(
        return_value=False
    )

    return session


@pytest.mark.asyncio
async def test_valid_api_response():
    api = UroApi(create_session(create_response()))

    result = await api.async_get_tariff()

    assert result["current_tariff"] == 1
    assert result["next_different_tariff_block"] == 2
    assert result["block_start_hour"] == 7
    assert result["block_end_hour"] == 14
    assert result["is_high_season"] is True


@pytest.mark.asyncio
async def test_invalid_tariff_block():
    payload = create_response()
    payload["casovniBlokTrenutni"]["casovniBlok"][
        "casovniBlokId"
    ] = 99

    api = UroApi(create_session(payload))

    with pytest.raises(UroApiError):
        await api.async_get_tariff()


@pytest.mark.asyncio
async def test_missing_data():
    api = UroApi(create_session({}))

    with pytest.raises(UroApiError):
        await api.async_get_tariff()


@pytest.mark.asyncio
async def test_connection_error():
    session = MagicMock()
    session.get.side_effect = aiohttp.ClientConnectionError()

    api = UroApi(session)

    with pytest.raises(UroApiError):
        await api.async_get_tariff()


@pytest.mark.asyncio
async def test_timeout():
    session = MagicMock()
    session.get.side_effect = TimeoutError()

    api = UroApi(session)

    with pytest.raises(UroApiError):
        await api.async_get_tariff()


@pytest.mark.asyncio
async def test_timestamp_format():
    session = create_session(create_response())
    api = UroApi(session)

    timestamp = datetime(
        2026, 12, 9, 10, 30,
        tzinfo=ZoneInfo("Europe/Ljubljana"),
    )

    await api.async_get_tariff(timestamp)

    assert session.get.call_args.kwargs["params"] == {
        "timestamp": "09-12-2026 10:30:00"
    }
