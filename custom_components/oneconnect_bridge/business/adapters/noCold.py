"""华为 noCold 服务：零冷水（循环泵）开关，特征名 master。"""

from __future__ import annotations

from ..models import ServiceRef


class NoColdServiceAdapter:
    service_id = "noCold"
    aliases = ()
    _domains = {"switch", "input_boolean", "fan", "light"}

    def validate_service(self, service: ServiceRef) -> None:
        if service.service_type != "noCold":
            raise ValueError("noCold requires st: noCold")
        unknown = set(dict(service.contract)) - {"value_type"}
        if unknown:
            raise ValueError(
                f"noCold has unsupported contract keys: {', '.join(sorted(unknown))}"
            )
        if _value_type(service) not in {"int", "bool"}:
            raise ValueError("noCold contract value_type must be int or bool")

    def validate_entities(self, entity_ids: tuple[str, ...]) -> None:
        if len(entity_ids) != 1:
            raise ValueError("noCold requires exactly one HA entity")
        domain, separator, _object_id = entity_ids[0].partition(".")
        if not separator or domain not in self._domains:
            raise ValueError(
                "noCold requires a switch, input_boolean, fan, or light entity"
            )

    async def read_state(self, hass, service, entity_ids):
        self.validate_service(service)
        self.validate_entities(entity_ids)
        state = hass.states.get(entity_ids[0])
        if state is None or state.state not in {"on", "off"}:
            return {}
        is_on = state.state == "on"
        return {"master": is_on if _value_type(service) == "bool" else int(is_on)}

    async def apply_command(self, hass, service, entity_ids, payload):
        self.validate_service(service)
        self.validate_entities(entity_ids)
        enabled = _parse_master(_value_type(service), payload.get("master"))
        if enabled is None:
            return
        domain, _separator, _object_id = entity_ids[0].partition(".")
        await hass.services.async_call(
            domain,
            "turn_on" if enabled else "turn_off",
            {"entity_id": entity_ids[0]},
            blocking=True,
        )


ADAPTER = NoColdServiceAdapter()


def _value_type(service: ServiceRef) -> str:
    return service.contract_value("value_type", "int")


def _parse_master(value_type: str, value: object) -> bool | None:
    if value_type == "int":
        if isinstance(value, bool) or not isinstance(value, int) or value not in {0, 1}:
            return None
        return bool(value)
    return value if isinstance(value, bool) else None

