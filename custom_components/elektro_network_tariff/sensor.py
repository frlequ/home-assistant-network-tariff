
"""Sensor for Slovenian electricity network tariff blocks."""

import asyncio
import logging
from datetime import timedelta
from zoneinfo import ZoneInfo

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import (
    async_track_time_change,
    async_track_time_interval,
)
from homeassistant.util import dt as dt_util

from .const import URO_UPDATE_INTERVAL, URO_TIMEZONE
from .elektro_network_tariff import calculate_tariff
from .uro_api import UroApi, UroApiError

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities,
):
    """Set up the Elektro Network Tariff sensor."""

    name = config_entry.data["name"]
    entity_id = config_entry.data["entity_id"]

    api = UroApi(async_get_clientsession(hass))

    async_add_entities([
        ElektroNetworkTariffSensor(name, entity_id, api)
    ])


class ElektroNetworkTariffSensor(SensorEntity):
    """Representation of an Elektro Network Tariff sensor."""

    _attr_should_poll = False
    _attr_icon = "mdi:transmission-tower"

    def __init__(self, name, entity_id, api):
        """Initialize the sensor."""

        self._attr_name = name
        self._attr_unique_id = entity_id

        self._api = api
        self._timezone = ZoneInfo(URO_TIMEZONE)
        self._update_lock = asyncio.Lock()

        self._state = None
        self._attributes = {}

        self._source = "local"
        self._api_available = None
        self._last_api_success = None

    @property
    def native_value(self):
        """Return the current tariff block."""
        return self._state

    @property
    def extra_state_attributes(self):
        """Return sensor attributes."""
        return self._attributes

    async def async_added_to_hass(self):
        """Register update callbacks."""

        await super().async_added_to_hass()

        # Refresh tariff data at the beginning of every hour.
        self.async_on_remove(
            async_track_time_change(
                self.hass,
                self._handle_update,
                minute=0,
                second=0,
            )
        )

        # Retry periodically only when the API is unavailable.
        self.async_on_remove(
            async_track_time_interval(
                self.hass,
                self._handle_retry,
                timedelta(minutes=URO_UPDATE_INTERVAL),
            )
        )

        # Retrieve initial tariff data at startup.
        await self.async_update()
        self.async_write_ha_state()

    async def _handle_update(self, now):
        """Handle scheduled hourly updates."""

        await self.async_update()
        self.async_write_ha_state()

    async def _handle_retry(self, now):
        """Retry the URO API only when unavailable."""

        if self._api_available is not False:
            return

        await self._handle_update(now)

    async def async_update(self):
        """Retrieve tariff data with local fallback."""

        async with self._update_lock:

            now = dt_util.now().astimezone(self._timezone)

            # Always calculate the local schedule.
            local_data = calculate_tariff(now)

            local_tariff = local_data["current_tariff"]
            current_tariff = local_tariff
            next_tariff = local_data["next_tariff_block"]

            api_tariff = None
            tariff_match = None

            attributes = {
                "state_class": "measurement",
                "blocks": ",".join(
                    map(str, local_data["blocks"])
                ),
                "blocks_source": "local",
                "holiday": local_data["is_holiday"],
                "high_season": local_data["is_high_season"],
                "next_tariff_block": next_tariff,
                "next_block_higher": (
                    next_tariff > current_tariff
                ),
            }

            try:
                api_data = await self._api.async_get_tariff(now)

                start_hour = api_data["block_start_hour"]
                end_hour = api_data["block_end_hour"]

                if end_hour > start_hour:
                    valid_period = (
                        start_hour <= now.hour < end_hour
                    )
                elif end_hour < start_hour:
                    valid_period = (
                        now.hour >= start_hour
                        or now.hour < end_hour
                    )
                else:
                    valid_period = False

                if not valid_period:
                    raise UroApiError(
                        "API returned an invalid current period"
                    )

                api_tariff = api_data["current_tariff"]
                tariff_match = api_tariff == local_tariff

                # Report differences without overriding official data.
                if not tariff_match:
                    _LOGGER.warning(
                        "Tariff mismatch: URO API=%s, local=%s. "
                        "Using official URO API data.",
                        api_tariff,
                        local_tariff,
                    )

                # Official API data takes precedence.
                current_tariff = api_tariff

                # Preserve the existing meaning:
                # next_tariff_block = tariff of the next hour.
                if (now.hour + 1) % 24 == end_hour % 24:
                    next_tariff = api_data[
                        "next_different_tariff_block"
                    ]
                else:
                    next_tariff = current_tariff

                attributes.update({
                    "high_season": api_data["is_high_season"],
                    "next_tariff_block": next_tariff,
                    "next_block_higher": (
                        next_tariff > current_tariff
                    ),
                    "block_start_hour": start_hour,
                    "block_end_hour": end_hour,
                    "next_different_tariff_block": api_data[
                        "next_different_tariff_block"
                    ],
                    "network_load": api_data["network_load"],
                })

                if self._api_available is False:
                    _LOGGER.info(
                        "URO API recovered; using official tariff data"
                    )

                self._source = "uro_api"
                self._api_available = True
                self._last_api_success = dt_util.utcnow()

            except UroApiError as err:

                if self._api_available is not False:
                    _LOGGER.warning(
                        "URO API unavailable; using local "
                        "tariff calculation: %s",
                        err,
                    )

                self._source = "local"
                self._api_available = False

            attributes.update({
                "source": self._source,
                "api_available": self._api_available,
                "api_tariff": api_tariff,
                "local_tariff": local_tariff,
                "tariff_match": tariff_match,
                "last_api_success": (
                    self._last_api_success.isoformat()
                    if self._last_api_success
                    else None
                ),
            })

            # Publish only the final tariff value.
            self._state = current_tariff
            self._attributes = attributes