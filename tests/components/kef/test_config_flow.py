"""Tests for the KEF config flow."""

from unittest.mock import AsyncMock

import pytest

from homeassistant.components.kef.const import DOMAIN
from homeassistant.components.kef.kef_client import KefConnectionError
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .conftest import HOST, MAC_ADDRESS, FakeKefClient

from tests.common import MockConfigEntry


@pytest.mark.usefixtures("mock_setup_entry")
async def test_user_flow_success(
    hass: HomeAssistant, mock_client: FakeKefClient
) -> None:
    """Test a successful user flow."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: HOST}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "XIO Test"
    assert result["data"] == {CONF_HOST: HOST, "model": "XIO"}
    assert result["result"].unique_id == MAC_ADDRESS
    mock_client.get_device_info.assert_awaited_once()


@pytest.mark.usefixtures("mock_setup_entry")
async def test_user_flow_cannot_connect(
    hass: HomeAssistant, mock_client: FakeKefClient
) -> None:
    """Test connection failure and recovery."""
    get_device_info: AsyncMock = mock_client.get_device_info
    get_device_info.side_effect = KefConnectionError

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data={CONF_HOST: HOST}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}

    get_device_info.side_effect = None
    get_device_info.return_value = mock_client.device_info
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: HOST}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.usefixtures("mock_setup_entry")
async def test_already_configured(
    hass: HomeAssistant,
    mock_client: FakeKefClient,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test duplicate speakers are rejected."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data={CONF_HOST: HOST}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
