"""Airzone Cloud API Device."""

from __future__ import annotations

from abc import abstractmethod
import logging
from typing import TYPE_CHECKING, Any

from .common import EcoAdapt, OperationMode, parse_bool, parse_int, parse_str
from .const import (
    API_AQ_ACTIVE,
    API_AQ_PM_1,
    API_AQ_PM_2P5,
    API_AQ_PM_10,
    API_AQ_PRESENT,
    API_AQ_QUALITY,
    API_AQ_STATUS,
    API_AUTO_MODE,
    API_CONFIG,
    API_DEVICE_ID,
    API_DOUBLE_SET_POINT,
    API_DUAL_SP_CONF,
    API_ECO_CONF,
    API_ECO_VALUES,
    API_ERRORS,
    API_IS_CONNECTED,
    API_META,
    API_MODE,
    API_MODE_AVAIL,
    API_OLD_ID,
    API_SIMULATOR_MODE,
    API_SYSTEM_NUMBER,
    API_WARNINGS,
    API_WARNINGS_IGNORE,
    API_WS_CONNECTED,
    AZD_AQ_ACTIVE,
    AZD_AQ_CO2,
    AZD_AQ_INDEX,
    AZD_AQ_PM_1,
    AZD_AQ_PM_2P5,
    AZD_AQ_PM_10,
    AZD_AQ_PRESENT,
    AZD_AQ_PRESSURE,
    AZD_AQ_SCORE,
    AZD_AQ_STATUS,
    AZD_AQ_TEMP,
    AZD_AQ_TVOC,
    AZD_AQ_VENT_ACTIVE,
    AZD_AVAILABLE,
    AZD_DOUBLE_SET_POINT,
    AZD_DUAL_SP_CONF,
    AZD_ECO_CONF,
    AZD_ECO_VALUES,
    AZD_ERRORS,
    AZD_HUMIDITY,
    AZD_ID,
    AZD_INSTALLATION,
    AZD_IS_CONNECTED,
    AZD_MODE,
    AZD_MODE_AUTO,
    AZD_MODES,
    AZD_NAME,
    AZD_PROBLEMS,
    AZD_SIMULATOR_MODE,
    AZD_WARNINGS,
    AZD_WEBSERVER,
    AZD_WS_CONNECTED,
)
from .entity import Entity, EntityUpdate

if TYPE_CHECKING:
    from .air_quality import AirQuality

_LOGGER = logging.getLogger(__name__)


class Device(Entity):
    """Airzone Cloud Device."""

    def __init__(self, inst_id: str, ws_id: str, device_data: dict[str, Any]):
        """Airzone Cloud Device init."""
        super().__init__()

        self.air_quality: AirQuality | None = None
        self.auto_mode: OperationMode | None = None
        self.aq_active: bool | None = None
        self.aq_pm_1: int | None = None
        self.aq_pm_2p5: int | None = None
        self.aq_pm_10: int | None = None
        self.aq_present: bool | None = None
        self.aq_status: str | None = None
        self.double_set_point: bool | None = None
        self.dual_sp_conf: bool | None = None
        self.eco_conf: EcoAdapt | None = None
        self.eco_values: list[EcoAdapt] | None = None
        self.errors: list[dict[str, Any]] = []
        self.id = str(device_data[API_DEVICE_ID])
        self.installation_id = inst_id
        self.mode: OperationMode | None = None
        self.modes: list[OperationMode] = []
        self.name: str = "Device"
        self.simulator_mode: bool | None = None
        self.warnings: list[dict[str, Any]] = []
        self.webserver_id = ws_id
        self.ws_connected: bool = True

        is_connected = parse_bool(device_data.get(API_IS_CONNECTED))
        if is_connected is not None:
            self.is_connected = is_connected
        else:
            self.is_connected = True

    def sub_data(self, device_data: dict[str, Any]) -> dict[str, Any]:
        """Get Device sub data."""
        if API_META in device_data:
            meta: dict[str, Any] = device_data.get(API_META) or {}
            if API_SYSTEM_NUMBER in meta:
                return meta

        if API_CONFIG in device_data:
            config: dict[str, Any] = device_data.get(API_CONFIG) or {}
            if API_SYSTEM_NUMBER in config:
                return config

        return device_data

    def data(self) -> dict[str, Any]:
        """Return Device data."""
        data: dict[str, Any] = {
            AZD_AVAILABLE: self.get_available(),
            AZD_DOUBLE_SET_POINT: self.get_double_set_point(),
            AZD_ID: self.get_id(),
            AZD_INSTALLATION: self.get_installation(),
            AZD_IS_CONNECTED: self.get_is_connected(),
            AZD_NAME: self.get_name(),
            AZD_PROBLEMS: self.get_problems(),
            AZD_WEBSERVER: self.get_webserver(),
            AZD_WS_CONNECTED: self.get_ws_connected(),
        }

        aq_active = self.get_aq_active()
        if aq_active is not None:
            data[AZD_AQ_ACTIVE] = aq_active

        aq_index = self.get_aq_index()
        if aq_index is not None:
            data[AZD_AQ_INDEX] = aq_index

        aq_pm_1 = self.get_aq_pm_1()
        if aq_pm_1 is not None:
            data[AZD_AQ_PM_1] = aq_pm_1

        aq_pm_2p5 = self.get_aq_pm_2p5()
        if aq_pm_2p5 is not None:
            data[AZD_AQ_PM_2P5] = aq_pm_2p5

        aq_pm_10 = self.get_aq_pm_10()
        if aq_pm_10 is not None:
            data[AZD_AQ_PM_10] = aq_pm_10

        aq_present = self.get_aq_present()
        if aq_present is not None:
            data[AZD_AQ_PRESENT] = aq_present

        aq_status = self.get_aq_status()
        if aq_status is not None:
            data[AZD_AQ_STATUS] = aq_status

        aq_co2 = self.get_aq_co2()
        if aq_co2 is not None:
            data[AZD_AQ_CO2] = aq_co2

        aq_pressure = self.get_aq_pressure()
        if aq_pressure is not None:
            data[AZD_AQ_PRESSURE] = aq_pressure

        aq_score = self.get_aq_score()
        if aq_score is not None:
            data[AZD_AQ_SCORE] = aq_score

        aq_temp = self.get_aq_temp()
        if aq_temp is not None:
            data[AZD_AQ_TEMP] = aq_temp

        aq_tvoc = self.get_aq_tvoc()
        if aq_tvoc is not None:
            data[AZD_AQ_TVOC] = aq_tvoc

        aq_vent_active = self.get_aq_vent_active()
        if aq_vent_active is not None:
            data[AZD_AQ_VENT_ACTIVE] = aq_vent_active

        humidity = self.get_aq_humidity()
        if humidity is not None:
            data[AZD_HUMIDITY] = humidity

        dual_sp_conf = self.get_dual_sp_conf()
        if dual_sp_conf is not None:
            data[AZD_DUAL_SP_CONF] = dual_sp_conf

        eco_conf = self.get_eco_conf()
        if eco_conf is not None:
            data[AZD_ECO_CONF] = eco_conf

        eco_values = self.get_eco_values()
        if eco_values is not None:
            data[AZD_ECO_VALUES] = eco_values

        errors = self.get_errors()
        if len(errors) > 0:
            data[AZD_ERRORS] = errors

        mode = self.get_mode()
        if mode is not None:
            data[AZD_MODE] = mode

        mode_auto = self.get_mode_auto()
        if mode_auto is not None:
            data[AZD_MODE_AUTO] = mode_auto

        modes = self.get_modes()
        if modes is not None:
            data[AZD_MODES] = modes

        simulator_mode = self.get_simulator_mode()
        if simulator_mode is not None:
            data[AZD_SIMULATOR_MODE] = simulator_mode

        warnings = self.get_warnings()
        if len(warnings) > 0:
            data[AZD_WARNINGS] = warnings

        return data

    def get_aq_active(self) -> bool | None:
        """Return HVAC device Air Quality active status."""
        if self.air_quality is not None:
            return self.air_quality.aq_active
        return self.aq_active

    def get_aq_index(self) -> int | None:
        """Return HVAC device Air Quality index."""
        aq_status = self.get_aq_status()
        if aq_status is not None:
            for key, value in API_AQ_STATUS.items():
                if aq_status == key:
                    return value
        return None

    def get_aq_pm_1(self) -> int | None:
        """Return HVAC device Air Quality PM 1."""
        if self.air_quality is not None:
            return self.air_quality.aq_pm_1
        return self.aq_pm_1

    def get_aq_pm_2p5(self) -> int | None:
        """Return HVAC device Air Quality PM 2.5."""
        if self.air_quality is not None:
            return self.air_quality.aq_pm_2p5
        return self.aq_pm_2p5

    def get_aq_pm_10(self) -> int | None:
        """Return HVAC device Air Quality PM 10."""
        if self.air_quality is not None:
            return self.air_quality.aq_pm_10
        return self.aq_pm_10

    def get_aq_present(self) -> bool | None:
        """Return HVAC device Air Quality present."""
        if self.air_quality is not None:
            return self.air_quality.aq_present
        return self.aq_present

    def get_aq_status(self) -> str | None:
        """Return HVAC device Air Quality status."""
        if self.air_quality is not None:
            return self.air_quality.aq_status
        return self.aq_status

    def get_aq_co2(self) -> int | None:
        """Return Air Quality CO2 level (ppm)."""
        if self.air_quality is not None:
            return self.air_quality.aq_co2
        return None

    def get_aq_humidity(self) -> int | None:
        """Return Air Quality sensor humidity (%)."""
        if self.air_quality is not None:
            return self.air_quality.humidity
        return None

    def get_aq_pressure(self) -> float | None:
        """Return Air Quality atmospheric pressure (hPa)."""
        if self.air_quality is not None:
            return self.air_quality.aq_pressure
        return None

    def get_aq_score(self) -> int | None:
        """Return Air Quality overall score."""
        if self.air_quality is not None:
            return self.air_quality.aq_score
        return None

    def get_aq_temp(self) -> float | None:
        """Return Air Quality sensor temperature (°C)."""
        if self.air_quality is not None:
            return self.air_quality.aq_temp
        return None

    def get_aq_tvoc(self) -> int | None:
        """Return Air Quality TVOC level (ppb)."""
        if self.air_quality is not None:
            return self.air_quality.aq_tvoc
        return None

    def get_aq_vent_active(self) -> bool | None:
        """Return Air Quality ventilation active status."""
        if self.air_quality is not None:
            return self.air_quality.aq_vent_active
        return None

    def get_available(self) -> bool:
        """Return availability status."""
        return self.is_connected and self.ws_connected

    def get_double_set_point(self) -> bool:
        """Return Device double set point."""
        if self.double_set_point is not None:
            return self.double_set_point
        return False

    def get_dual_sp_conf(self) -> bool | None:
        """Return Device dual set point config."""
        return self.dual_sp_conf

    def get_eco_conf(self) -> EcoAdapt | None:
        """Return Device Eco-Adapt conf."""
        return self.eco_conf

    def get_eco_values(self) -> list[EcoAdapt] | None:
        """Return Device Eco-Adapt values."""
        if self.eco_values is not None and len(self.eco_values) > 0:
            return self.eco_values
        return None

    def get_errors(self) -> list[dict[str, Any]]:
        """Return Device errors."""
        return self.errors

    def get_id(self) -> str:
        """Return Device ID."""
        return self.id

    def get_installation(self) -> str:
        """Return Installation ID."""
        return self.installation_id

    def get_is_connected(self) -> bool:
        """Return Device connection status."""
        return self.is_connected

    def get_mode(self) -> OperationMode | None:
        """Return Device mode."""
        return self.mode

    def get_mode_auto(self) -> OperationMode | None:
        """Return current auto mode."""
        return self.auto_mode

    def get_modes(self) -> list[OperationMode] | None:
        """Return Device modes."""
        if len(self.modes) > 0:
            return self.modes
        return None

    def get_name(self) -> str:
        """Return Device name."""
        return self.name

    def get_problems(self) -> bool:
        """Return Device problems."""
        problems = bool(self.errors)
        if not problems:
            for warning in self.warnings:
                warning_id = warning.get(API_OLD_ID)
                if warning_id not in API_WARNINGS_IGNORE:
                    problems = True
                    break
        return problems

    def get_simulator_mode(self) -> bool | None:
        """Return Device simulator mode."""
        return self.simulator_mode

    def get_warnings(self) -> list[dict[str, Any]]:
        """Return Device warnings."""
        return self.warnings

    def get_webserver(self) -> str:
        """Return WebServer ID."""
        return self.webserver_id

    def get_ws_connected(self) -> bool:
        """Return WebServer connection status."""
        return self.ws_connected

    def set_air_quality(self, air_quality: AirQuality) -> None:
        """Set Air Quality."""
        self.air_quality = air_quality

    def set_eco_conf(self, eco_conf: str | EcoAdapt) -> None:
        """Set Device Eco-Adapt conf."""
        self.eco_conf = EcoAdapt(eco_conf)

    def set_mode(self, mode: int | OperationMode) -> None:
        """Set device operation mode."""
        _mode = OperationMode(mode)
        if _mode in self.modes:
            self.mode = _mode
        else:
            _LOGGER.error("%s: mode %s not in %s", self.id, _mode, self.modes)

    @abstractmethod
    def set_param(self, param: str, data: dict[str, Any]) -> None:
        """Update device parameter from API request."""

    def update_data(self, update: EntityUpdate) -> None:
        """Update Device data."""
        data = update.get_data()

        is_connected = parse_bool(data.get(API_IS_CONNECTED))
        if is_connected is not None:
            self.is_connected = is_connected
        ws_connected = parse_bool(data.get(API_WS_CONNECTED))
        if ws_connected is not None:
            self.ws_connected = ws_connected

        aq_active = parse_bool(data.get(API_AQ_ACTIVE))
        if aq_active is not None:
            self.aq_active = aq_active

        aq_pm_1 = parse_int(data.get(API_AQ_PM_1))
        if aq_pm_1 is not None:
            self.aq_pm_1 = aq_pm_1

        aq_pm_2p5 = parse_int(data.get(API_AQ_PM_2P5))
        if aq_pm_2p5 is not None:
            self.aq_pm_2p5 = aq_pm_2p5

        aq_pm_10 = parse_int(data.get(API_AQ_PM_10))
        if aq_pm_10 is not None:
            self.aq_pm_10 = aq_pm_10

        aq_present = parse_bool(data.get(API_AQ_PRESENT))
        if aq_present is not None:
            self.aq_present = aq_present

        aq_status = parse_str(data.get(API_AQ_QUALITY))
        if aq_status is not None:
            self.aq_status = aq_status

        auto_mode = data.get(API_AUTO_MODE)
        if auto_mode is not None:
            self.auto_mode = OperationMode(auto_mode)

        double_set_point = parse_bool(data.get(API_DOUBLE_SET_POINT))
        if double_set_point is not None:
            self.double_set_point = double_set_point

        dual_sp_conf = parse_bool(data.get(API_DUAL_SP_CONF))
        if dual_sp_conf is not None:
            self.dual_sp_conf = dual_sp_conf

        eco_conf = data.get(API_ECO_CONF)
        if eco_conf is not None:
            self.eco_conf = EcoAdapt(eco_conf)

        eco_values = data.get(API_ECO_VALUES)
        if eco_values is not None:
            self.eco_values = []
            for eco_value in eco_values:
                self.eco_values += [EcoAdapt(eco_value)]

        errors = data.get(API_ERRORS)
        if errors is not None:
            self.errors = []
            for error in errors:
                self.errors += [error]

        mode = data.get(API_MODE)
        if mode is not None:
            self.mode = OperationMode(mode)
        mode_avail = data.get(API_MODE_AVAIL)
        if mode_avail is not None and len(mode_avail) > 0:
            modes = []
            for mode in mode_avail:
                modes += [OperationMode(mode)]
            self.modes = modes

        simulator_mode = parse_bool(data.get(API_SIMULATOR_MODE))
        if simulator_mode is not None:
            self.simulator_mode = simulator_mode

        warnings = data.get(API_WARNINGS)
        if warnings is not None:
            self.warnings = []
            for warning in warnings:
                self.warnings += [warning]
