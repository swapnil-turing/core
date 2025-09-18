"""Integration-specific version pinning rules configuration."""

from __future__ import annotations

from typing import TypedDict, Any
from enum import Enum


class VersionRuleType(Enum):
    """Types of version pinning rules."""

    EXACT = "exact"  # Must use exact version
    MINIMUM = "minimum"  # Must use at least this version
    MAXIMUM = "maximum"  # Must not exceed this version
    RANGE = "range"  # Must be within version range
    COMPATIBLE = "compatible"  # Must be compatible with HA version


class VersionRuleConfig(TypedDict):
    """Configuration for a version rule."""

    package: str
    rule_type: str
    version: str | None
    min_version: str | None
    max_version: str | None
    ha_version_compatibility: str | None
    reason: str


class IntegrationRulesConfig(TypedDict):
    """Configuration for integration version rules."""

    integration: str
    rules: list[VersionRuleConfig]


class VersionRuleConfig(TypedDict):
    """Configuration for a version rule."""
    
    package: str
    rule_type: str
    version: str | None
    min_version: str | None
    max_version: str | None
    ha_version_compatibility: str | None
    reason: str


class IntegrationRulesConfig(TypedDict):
    """Configuration for integration version rules."""
    
    integration: str
    rules: list[VersionRuleConfig]


# Default integration version pinning rules
DEFAULT_INTEGRATION_VERSION_RULES: list[IntegrationRulesConfig] = [
    {
        "integration": "homeassistant",
        "rules": [
            {
                "package": "aiohttp",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "Core HTTP library must maintain compatibility with HA release cycle"
            },
            {
                "package": "voluptuous",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "Configuration validation must remain stable across releases"
            },
            {
                "package": "Jinja2",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "Template engine compatibility with HA frontend"
            }
        ]
    },
    {
        "integration": "mobile_app",
        "rules": [
            {
                "package": "PyNaCl",
                "rule_type": "exact",
                "version": "1.6.0",
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": None,
                "reason": "Security library with specific API requirements for mobile app encryption"
            }
        ]
    },
    {
        "integration": "conversation",
        "rules": [
            {
                "package": "home-assistant-intents",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "Intents must be synchronized with HA release cycle for proper functionality"
            },
            {
                "package": "hassil",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "Intent parsing library must remain compatible with conversation features"
            }
        ]
    },
    {
        "integration": "cloud",
        "rules": [
            {
                "package": "hass-nabucasa",
                "rule_type": "minimum",
                "version": None,
                "min_version": "1.1.0",
                "max_version": None,
                "ha_version_compatibility": None,
                "reason": "Cloud service requires minimum version for security and feature compatibility"
            },
            {
                "package": "acme",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "ACME protocol library for SSL certificate management"
            }
        ]
    },
    {
        "integration": "bluetooth",
        "rules": [
            {
                "package": "bleak",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "Bluetooth Low Energy stack must remain compatible with HA Bluetooth subsystem"
            },
            {
                "package": "habluetooth",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "Home Assistant Bluetooth integration requires coordinated releases"
            },
            {
                "package": "bluetooth-adapters",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "Bluetooth adapter management must sync with HA hardware abstraction"
            }
        ]
    },
    {
        "integration": "zha",
        "rules": [
            {
                "package": "zigpy",
                "rule_type": "range",
                "version": None,
                "min_version": "0.60.0",
                "max_version": "1.0.0",
                "ha_version_compatibility": None,
                "reason": "Zigbee stack requires specific version range for protocol compatibility"
            },
            {
                "package": "bellows",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "EZSP (Silicon Labs) radio library must remain compatible with ZHA"
            }
        ]
    },
    {
        "integration": "zwave_js",
        "rules": [
            {
                "package": "zwave-js-server-python",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "Z-Wave JS server client must remain synchronized with HA Z-Wave features"
            }
        ]
    },
    {
        "integration": "frontend",
        "rules": [
            {
                "package": "home-assistant-frontend",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "Frontend must be tightly coupled with HA core releases for feature parity"
            }
        ]
    },
    {
        "integration": "websocket_api",
        "rules": [
            {
                "package": "aiohttp",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "WebSocket API relies on specific aiohttp features for connection handling"
            }
        ]
    },
    {
        "integration": "http",
        "rules": [
            {
                "package": "aiohttp",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "HTTP server component requires stable aiohttp integration"
            },
            {
                "package": "aiohttp_cors",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "CORS support must remain stable for API compatibility"
            }
        ]
    },
    {
        "integration": "recorder",
        "rules": [
            {
                "package": "SQLAlchemy",
                "rule_type": "compatible",
                "version": None,
                "min_version": None,
                "max_version": None,
                "ha_version_compatibility": "2024.x.x",
                "reason": "Database ORM must remain compatible across HA releases for migration stability"
            }
        ]
    }
]


def load_integration_version_rules() -> dict[str, dict[str, Any]]:
    """Load integration version rules from configuration."""
    rules: dict[str, dict[str, Any]] = {}

    for config in DEFAULT_INTEGRATION_VERSION_RULES:
        integration = config["integration"]
        rules[integration] = {}

        for rule_config in config["rules"]:
            rules[integration][rule_config["package"]] = rule_config

    return rules


def generate_version_rules_report() -> str:
    """Generate a markdown report of all integration version rules."""
    rules = load_integration_version_rules()

    report = []
    report.append("# Home Assistant Integration Version Pinning Rules")
    report.append("")
    report.append("This document lists all integration-specific version pinning rules ")
    report.append("that ensure compatibility with Home Assistant's release cycle.")
    report.append("")

    for integration, package_rules in sorted(rules.items()):
        report.append(f"## {integration}")
        report.append("")

        for package, rule in sorted(package_rules.items()):
            report.append(f"### {package}")
            report.append("")
            report.append(f"**Rule Type:** {rule.rule_type.value}")

            if rule.version:
                report.append(f"**Version:** {rule.version}")
            if rule.min_version:
                report.append(f"**Minimum Version:** {rule.min_version}")
            if rule.max_version:
                report.append(f"**Maximum Version:** {rule.max_version}")
            if rule.ha_version_compatibility:
                report.append(f"**HA Version Compatibility:** {rule.ha_version_compatibility}")

            report.append(f"**Reason:** {rule.reason}")
            report.append("")

    return "\n".join(report)


def get_integration_rules_summary() -> dict[str, int]:
    """Get a summary of integration version rules."""
    summary = {
        "total_integrations": len(DEFAULT_INTEGRATION_VERSION_RULES),
        "total_rules": sum(len(config["rules"]) for config in DEFAULT_INTEGRATION_VERSION_RULES),
        "rule_types": {}
    }

    rule_type_counts = {}
    for config in DEFAULT_INTEGRATION_VERSION_RULES:
        for rule in config["rules"]:
            rule_type = rule["rule_type"]
            rule_type_counts[rule_type] = rule_type_counts.get(rule_type, 0) + 1

    summary["rule_types"] = rule_type_counts
    return summary
