
# Home Assistant Custom Component: Slovenian Energy Tariff Calculator (Omrežnina)

This custom component for Home Assistant provides the current electricity network tariff block in Slovenia using the official Slovenian Energy Agency (Agencija za energijo) REST API.

If the API is unavailable or returns invalid data, the integration automatically falls back to local tariff calculation based on the date, time, season, weekends, and Slovenian public holidays.

## Features

- Uses the official Energy Agency API as the primary data source.
- Automatically falls back to local tariff calculation when the API is unavailable.
- Automatically switches back to the official API when connectivity is restored.
- Refreshes tariff data at the beginning of each hour and retries every five minutes when the API is unavailable.
- Automatically identifies weekends and Slovenian public holidays.
- Supports high and low tariff seasons.
- Automatically switches the local tariff schedule to the new 2027 time blocks on 1 January 2027.
- Uses the Europe/Ljubljana time zone.
- Maintains backward compatibility with existing sensor attributes and automations.
- No additional runtime dependencies.

## Data Source and Fallback

The integration uses the following data sources:

1. **Official API (primary):** Retrieves the current and upcoming tariff blocks directly from Agencija za energijo.
2. **Local calculation (fallback):** Calculates tariff blocks locally when the official API is unavailable.

API requests have a five-second timeout. The integration automatically retries during subsequent refreshes.

An internet connection is required to retrieve official API data, but the integration continues to operate offline using the local tariff schedule.

## Sensor Attributes

### Existing attributes

| Attribute | Description |
|---|---|
| `blocks` | Comma-separated list of tariff blocks for all 24 hours of the current day. |
| `holiday` | Indicates whether the current day is a weekend or public holiday. |
| `high_season` | Indicates whether the high tariff season is active. |
| `next_tariff_block` | Tariff block of the next hour. |
| `next_block_higher` | Indicates whether the next hour has a numerically higher tariff block. |

### Additional attributes

| Attribute | Description |
|---|---|
| `source` | Active data source: `uro_api` or `local`. |
| `api_available` | Indicates whether the latest API request succeeded. |
| `last_api_success` | Timestamp of the last successful API request. |
| `blocks_source` | Data source of the daily tariff schedule. |
| `block_start_hour` | Start hour of the current tariff block. |
| `block_end_hour` | End hour of the current tariff block. |
| `next_different_tariff_block` | Upcoming tariff block reported by the official API. |
| `network_load` | Official network load description. |

The API-specific attributes are available when official API data is successfully retrieved.

> [!NOTE]
> The existing `next_tariff_block` attribute retains its original meaning: the tariff block of the next hour, not necessarily the next different tariff block.
>
> The daily `blocks` attribute currently uses the local tariff schedule.

## Installation

**Method 1 _(easiest)_:**

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=frlequ&repository=home-assistant-network-tariff&category=integration)

**Method 2:**

1. **Download the Custom Component**
   - Download the files from the repository.

2. **Copy to Your Custom Components Directory**
   - Copy the downloaded folder `elektro_network_tariff` into the `custom_components/elektro_network_tariff` directory in your Home Assistant configuration directory.

3. **Restart Home Assistant**
   - Restart your Home Assistant instance to load the new component.

## Configuration

After installation, go to Settings -> Add Integration and search for `Elektro Network Tariff`.

No API key or additional API configuration is required.

## Upgrading

> [!IMPORTANT]
> If you are upgrading from an older version, please **remove** the platform sensor from `configuration.yaml`, as it is no longer required.
>
> ```yaml
> sensor:
>   - platform: elektro_network_tariff
> ```

## Custom Card

> [!TIP]
> You can use the **[Network Tariff Card](https://github.com/frlequ/network-tariff-card)**. The card is designed to work with this component.
>
> ![Network Tariff Card](https://github.com/frlequ/network-tariff-card/blob/main/assets/network-tariff-card.jpg)

## Official Data Source

Official tariff data is provided by the REST API of Agencija za energijo, Republic of Slovenia.

- [Agencija za energijo](https://www.uro.si/)
- [Official tariff traffic light (Tarifni semafor)](https://www.uro.si/aktivni-odjem/tarifni-semafor)
- [Official REST API endpoint](https://www.uro.si/o/api/tarifnisemafor/v1/casovniblok)

This is an independent Home Assistant integration and is not affiliated with Agencija za energijo.

## Report any issues

Thanks and consider giving me a 🌟 star

<a href="https://www.buymeacoffee.com/frlequ" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height: 60px !important;width: 217px !important;" ></a>
