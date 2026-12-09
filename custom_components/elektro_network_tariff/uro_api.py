"""Client for the Slovenian Energy Agency tariff API."""

import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

import aiohttp

from .const import (
    URO_API_URL,
    URO_API_TIMEOUT,
    URO_TIMEZONE,
)


class UroApiError(Exception):
    """Raised when the URO API cannot provide valid data."""


class UroApi:
    """Asynchronous client for the URO tariff API."""

    def __init__(self, session):
        self._session = session
        self._timezone = ZoneInfo(URO_TIMEZONE)

    @staticmethod
    def _parse_block(data):
        """Validate and parse a tariff block."""

        block = data["casovniBlok"]

        block_id = block["casovniBlokId"]
        start_hour = block["uraOd"]
        end_hour = block["uraDo"]

        if type(block_id) is not int or not 1 <= block_id <= 5:
            raise ValueError("Invalid tariff block ID")

        if type(start_hour) is not int or not 0 <= start_hour <= 23:
            raise ValueError("Invalid start hour")

        if type(end_hour) is not int or not 0 <= end_hour <= 24:
            raise ValueError("Invalid end hour")

        return {
            "id": block_id,
            "start_hour": start_hour,
            "end_hour": end_hour,
        }

    async def async_get_tariff(self, timestamp=None):
        """Fetch current and next tariff blocks."""

        if timestamp is None:
            timestamp = datetime.now(self._timezone)
        elif timestamp.tzinfo is None:
            raise UroApiError("Timestamp must be timezone-aware")
        else:
            timestamp = timestamp.astimezone(self._timezone)

        params = {
            "timestamp": timestamp.strftime(
                "%d-%m-%Y %H:%M:%S"
            )
        }

        try:
            async with self._session.get(
                URO_API_URL,
                params=params,
                timeout=aiohttp.ClientTimeout(
                    total=URO_API_TIMEOUT
                ),
            ) as response:

                response.raise_for_status()
                data = await response.json()

            current_data = data["casovniBlokTrenutni"]
            next_data = data["casovniBlokNaslednji"]

            current = self._parse_block(current_data)
            next_block = self._parse_block(next_data)

            season_id = current_data[
                "sezonaCasovnegaBloka"
            ]["sezonaID"]

            if season_id not in (1, 2):
                raise ValueError("Invalid season ID")

            return {
                "current_tariff": current["id"],
                "next_different_tariff_block": next_block["id"],
                "block_start_hour": current["start_hour"],
                "block_end_hour": current["end_hour"],
                "is_high_season": season_id == 1,
                "network_load": current_data[
                    "obremenjenostOmrezja"
                ]["naziv"].strip(),
            }

        except (
            aiohttp.ClientError,
            asyncio.TimeoutError,
            KeyError,
            ValueError,
            TypeError,
            AttributeError,
        ) as err:
            raise UroApiError(
                f"Unable to retrieve URO tariff data: {err}"
            ) from err
