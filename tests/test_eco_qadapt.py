"""Tests for Eco-Adapt and Q-Adapt support."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import aiohttp
import pytest

from aioairzone_cloud.cloudapi import AirzoneCloudApi
from aioairzone_cloud.common import ConnectionOptions, EcoAdapt, QAdapt
from aioairzone_cloud.const import (
    API_DEVICE_ID,
    API_DEVICES,
    API_ECO_CONF,
    API_GROUPS,
    API_INSTALLATION_ID,
    API_PARAM,
    API_PARAMS,
    API_QADAPT_CONF,
    API_TYPE,
    API_V1,
    API_VALUE,
    API_WS_ID,
    AZD_ECO_CONF,
    AZD_ECO_VALUES,
    AZD_QADAPT_CONF,
    AZD_QADAPT_VALUES,
)
from aioairzone_cloud.entity import EntityUpdate, UpdateType
from aioairzone_cloud.group import Group
from aioairzone_cloud.installation import Installation
from aioairzone_cloud.system import System
from aioairzone_cloud.zone import Zone

DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"


def _load_doc_json(filename: str) -> dict[str, Any]:
    """Load JSON sample from docs directory."""
    return dict(json.loads((DOCS_DIR / filename).read_text(encoding="utf-8")))


def test_eco_adapt_and_qadapt_enums() -> None:
    """Test EcoAdapt and QAdapt enum values and fallback behavior."""
    assert EcoAdapt("off") is EcoAdapt.OFF
    assert EcoAdapt("manual") is EcoAdapt.MANUAL
    assert EcoAdapt("a") is EcoAdapt.A
    assert EcoAdapt("a_p") is EcoAdapt.A_PLUS
    assert EcoAdapt("a_pp") is EcoAdapt.A_PLUS_PLUS
    assert EcoAdapt("unexpected") is EcoAdapt.UNKNOWN

    assert QAdapt("standard") is QAdapt.STANDARD
    assert QAdapt("silence") is QAdapt.SILENCE
    assert QAdapt("min") is QAdapt.MINIMUM
    assert QAdapt("max") is QAdapt.MAXIMUM
    assert QAdapt("power") is QAdapt.POWER
    assert QAdapt("unexpected") is QAdapt.UNKNOWN


@pytest.mark.asyncio
async def test_parsing_and_aggregation_from_api_docs() -> None:
    """Test parsing of eco_conf, eco_values, qadapt_conf, and qadapt_values."""
    sys_config = _load_doc_json("airzone-cloud-api-device-system-config.json")
    sys_status = _load_doc_json("airzone-cloud-api-device-system-status.json")
    master_config = _load_doc_json("airzone-cloud-api-device-zone-master-config.json")
    master_status = _load_doc_json("airzone-cloud-api-device-zone-master-status.json")
    slave_config = _load_doc_json("airzone-cloud-api-device-zone-slave-config.json")
    slave_status = _load_doc_json("airzone-cloud-api-device-zone-slave-status.json")

    inst = Installation(
        {
            API_INSTALLATION_ID: "inst-1",
            "name": "Casa",
            "ws_ids": ["ws-1"],
        }
    )
    group = Group("inst-1", {"group_id": "grp-1", "name": "Casa"})

    system = System(
        "inst-1",
        "ws-1",
        {API_DEVICE_ID: "sys-1", "meta": {"system_number": 1}},
    )
    master_zone = Zone(
        "inst-1",
        "ws-1",
        {API_DEVICE_ID: "zone-1", "meta": {"system_number": 1, "zone_number": 1}},
    )
    slave_zone = Zone(
        "inst-1",
        "ws-1",
        {API_DEVICE_ID: "zone-2", "meta": {"system_number": 1, "zone_number": 2}},
    )

    await system.update(EntityUpdate(UpdateType.API_FULL, sys_config | sys_status))
    await master_zone.update(
        EntityUpdate(UpdateType.API_FULL, master_config | master_status)
    )
    await slave_zone.update(
        EntityUpdate(UpdateType.API_FULL, slave_config | slave_status)
    )

    system.add_zone(master_zone)
    system.add_zone(slave_zone)
    master_zone.set_system(system)
    slave_zone.set_system(system)

    for grp in (group, inst):
        grp.add_system(system)
        grp.add_zone(master_zone)
        grp.add_zone(slave_zone)

    sys_data = system.data()
    assert sys_data[AZD_QADAPT_CONF] is QAdapt.STANDARD
    assert sys_data[AZD_QADAPT_VALUES] == [
        QAdapt.STANDARD,
        QAdapt.SILENCE,
        QAdapt.MINIMUM,
        QAdapt.MAXIMUM,
        QAdapt.POWER,
    ]
    assert sys_data[AZD_ECO_VALUES] == [
        EcoAdapt.OFF,
        EcoAdapt.MANUAL,
        EcoAdapt.A,
        EcoAdapt.A_PLUS,
        EcoAdapt.A_PLUS_PLUS,
    ]

    master_data = master_zone.data()
    assert master_data[AZD_ECO_CONF] is EcoAdapt.OFF
    assert master_data[AZD_ECO_VALUES] == [
        EcoAdapt.OFF,
        EcoAdapt.MANUAL,
        EcoAdapt.A,
        EcoAdapt.A_PLUS,
        EcoAdapt.A_PLUS_PLUS,
    ]

    slave_data = slave_zone.data()
    assert slave_data[AZD_ECO_CONF] is EcoAdapt.OFF
    assert AZD_ECO_VALUES not in slave_data

    inst_data = inst.data()
    assert inst_data[AZD_ECO_CONF] is EcoAdapt.OFF
    assert inst_data[AZD_ECO_VALUES] == [
        EcoAdapt.OFF,
        EcoAdapt.MANUAL,
        EcoAdapt.A,
        EcoAdapt.A_PLUS,
        EcoAdapt.A_PLUS_PLUS,
    ]


@pytest.mark.asyncio
async def test_flexa_diagnostics_prefers_master_zone_eco_conf() -> None:
    """Test DeviceGroup Eco-Adapt prefers master zone when slave zones differ."""
    diag = _load_doc_json("diagnostics-airzone-flexa.json")
    inst_raw = diag["installations"]["installation1"]
    inst = Installation({**inst_raw, "ws_ids": ["webserver1"]})

    for group_raw in inst_raw[API_GROUPS]:
        group = Group(inst.get_id(), group_raw)
        inst.add_group(group)
        for dev in group_raw[API_DEVICES]:
            dev_id = dev[API_DEVICE_ID]
            status = diag["devices-status"][dev_id]
            if dev[API_TYPE] == "az_system":
                sys_dev = System(inst.get_id(), dev[API_WS_ID], dev)
                await sys_dev.update(EntityUpdate(UpdateType.API_FULL, status))
                group.add_system(sys_dev)
                inst.add_system(sys_dev)
            elif dev[API_TYPE] == "az_zone":
                zone_dev = Zone(inst.get_id(), dev[API_WS_ID], dev)
                await zone_dev.update(EntityUpdate(UpdateType.API_FULL, status))
                group.add_zone(zone_dev)
                inst.add_zone(zone_dev)

    # Master zone (device6) has eco_conf="off", whereas slave zones report "manual"
    assert inst.get_eco_conf() is EcoAdapt.OFF
    assert inst.get_eco_values() == [
        EcoAdapt.OFF,
        EcoAdapt.MANUAL,
        EcoAdapt.A,
        EcoAdapt.A_PLUS,
        EcoAdapt.A_PLUS_PLUS,
    ]


@pytest.mark.asyncio
async def test_api_control_qadapt_and_eco_conf() -> None:
    """Test setting qadapt_conf and eco_conf through AirzoneCloudApi."""
    async with aiohttp.ClientSession() as session:
        client = AirzoneCloudApi(
            session,
            ConnectionOptions(username="user@example.com", password="secret"),
        )
        mock_req = AsyncMock(return_value={})
        client.api_request = mock_req  # type: ignore[method-assign]

        inst = Installation(
            {
                API_INSTALLATION_ID: "inst-1",
                "name": "Casa",
                "ws_ids": ["ws-1"],
            }
        )
        group = Group("inst-1", {"group_id": "grp-1", "name": "Casa"})
        system = System(
            "inst-1",
            "ws-1",
            {API_DEVICE_ID: "sys-1", "meta": {"system_number": 1}},
        )
        zone = Zone(
            "inst-1",
            "ws-1",
            {API_DEVICE_ID: "zone-1", "meta": {"system_number": 1, "zone_number": 1}},
        )

        await system.update(
            EntityUpdate(
                UpdateType.API_FULL,
                {
                    "qadapt_conf": "standard",
                    "qadapt_values": ["standard", "silence", "min", "max", "power"],
                    "eco_values": ["off", "manual", "a", "a_p", "a_pp"],
                },
            )
        )
        await zone.update(
            EntityUpdate(
                UpdateType.API_FULL,
                {
                    "mode_available": [2, 3, 0],
                    "eco_conf": "off",
                    "eco_values": ["off", "manual", "a", "a_p", "a_pp"],
                },
            )
        )

        system.add_zone(zone)
        zone.set_system(system)
        group.add_system(system)
        group.add_zone(zone)
        inst.add_group(group)
        inst.add_system(system)
        inst.add_zone(zone)

        client.installations[inst.get_id()] = inst
        client.groups[group.get_id()] = group
        client.add_system(system)
        client.add_zone(zone)

        # 1. Control Q-Adapt via PATCH /api/v1/devices/{systemId}
        await client.api_set_system_id_params(
            "sys-1",
            {API_QADAPT_CONF: {API_VALUE: QAdapt.SILENCE}},
        )
        mock_req.assert_awaited_with(
            "PATCH",
            f"{API_V1}/{API_DEVICES}/sys-1",
            {
                API_PARAM: API_QADAPT_CONF,
                API_VALUE: QAdapt.SILENCE,
                API_INSTALLATION_ID: "inst-1",
            },
        )
        assert system.get_qadapt_conf() is QAdapt.SILENCE

        # 2. Control Eco-Adapt via PUT /api/v1/installations/{installationId}
        await client.api_set_installation_id_params(
            "inst-1",
            {API_PARAMS: {API_ECO_CONF: EcoAdapt.A_PLUS_PLUS}},
        )
        mock_req.assert_awaited_with(
            "PUT",
            f"{API_V1}/installations/inst-1",
            {API_PARAMS: {API_ECO_CONF: EcoAdapt.A_PLUS_PLUS}},
        )
        assert inst.get_eco_conf() is EcoAdapt.A_PLUS_PLUS
        assert zone.get_eco_conf() is EcoAdapt.A_PLUS_PLUS

        # 3. Control Eco-Adapt via Group PUT and Zone PATCH
        await client.api_set_group_id_params(
            "grp-1",
            {API_PARAMS: {API_ECO_CONF: EcoAdapt.A}},
        )
        assert group.get_eco_conf() is EcoAdapt.A
        assert zone.get_eco_conf() is EcoAdapt.A

        await client.api_set_zone_id_params(
            "zone-1",
            {API_ECO_CONF: {API_VALUE: EcoAdapt.MANUAL}},
        )
        assert zone.get_eco_conf() is EcoAdapt.MANUAL
