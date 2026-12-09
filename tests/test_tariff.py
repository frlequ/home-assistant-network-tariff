"""Regression tests for local tariff calculation."""

from datetime import datetime, date

from custom_components.elektro_network_tariff.elektro_network_tariff import (
    calculate_tariff,
    get_blocks_for_day,
)


def test_high_season_2026():
    blocks = get_blocks_for_day(date(2026, 12, 9))

    assert len(blocks) == 24
    assert blocks[6] == 2
    assert blocks[7] == 1
    assert blocks[14] == 2


def test_high_season_2027():
    blocks = get_blocks_for_day(date(2027, 1, 4))

    assert len(blocks) == 24
    assert blocks[6] == 1
    assert blocks[12] == 2
    assert blocks[17] == 1


def test_low_season_2027():
    blocks = get_blocks_for_day(date(2027, 6, 7))

    assert len(blocks) == 24
    assert blocks[0] == 5
    assert blocks[6] == 3
    assert blocks[12] == 4


def test_midnight_transition():
    result = calculate_tariff(
        datetime(2026, 12, 31, 23, 0)
    )

    assert result["current_tariff"] == 3
    assert result["next_tariff_block"] == 4


def test_public_holiday():
    result = calculate_tariff(
        datetime(2027, 1, 1, 10, 0)
    )

    assert result["is_holiday"] is True
    assert result["current_tariff"] == 3


def test_next_hour_same_block():
    result = calculate_tariff(
        datetime(2026, 12, 9, 10, 0)
    )

    assert result["current_tariff"] == 1
    assert result["next_tariff_block"] == 1
    assert result["is_next_block_higher"] is False
