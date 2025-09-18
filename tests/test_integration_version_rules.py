"""Tests for integration version rules."""

from __future__ import annotations

import pytest
from unittest.mock import patch

from homeassistant.requirements import (
    IntegrationVersionRule,
    IntegrationVersionRules,
    VersionRuleType,
    RequirementsManager,
)
from homeassistant.integration_version_rules import (
    DEFAULT_INTEGRATION_VERSION_RULES,
    load_integration_version_rules,
)


class TestIntegrationVersionRules:
    """Test the IntegrationVersionRules class."""

    def test_load_default_rules(self):
        """Test loading default rules."""
        rules_manager = IntegrationVersionRules()
        
        # Check that some expected rules are loaded
        homeassistant_rules = rules_manager.get_rules_for_integration("homeassistant")
        assert "aiohttp" in homeassistant_rules
        assert homeassistant_rules["aiohttp"].rule_type == VersionRuleType.COMPATIBLE
        
        mobile_app_rules = rules_manager.get_rules_for_integration("mobile_app")
        assert "PyNaCl" in mobile_app_rules
        assert mobile_app_rules["PyNaCl"].rule_type == VersionRuleType.EXACT
        assert mobile_app_rules["PyNaCl"].version == "1.6.0"

    def test_validate_requirement_exact_match(self):
        """Test exact version rule validation."""
        rules_manager = IntegrationVersionRules()
        
        # Valid exact match
        is_valid, error = rules_manager.validate_requirement(
            "mobile_app", "PyNaCl==1.6.0"
        )
        assert is_valid is True
        assert error is None
        
        # Invalid exact match
        is_valid, error = rules_manager.validate_requirement(
            "mobile_app", "PyNaCl==1.5.0"
        )
        assert is_valid is False
        assert "must be exactly version 1.6.0" in error

    def test_validate_requirement_minimum_version(self):
        """Test minimum version rule validation."""
        rules_manager = IntegrationVersionRules()
        
        # Valid minimum version
        is_valid, error = rules_manager.validate_requirement(
            "cloud", "hass-nabucasa==1.2.0"
        )
        assert is_valid is True
        assert error is None
        
        # Invalid minimum version
        is_valid, error = rules_manager.validate_requirement(
            "cloud", "hass-nabucasa==1.0.0"
        )
        assert is_valid is False
        assert "must be at least version 1.1.0" in error

    def test_validate_requirement_compatible_version(self):
        """Test compatible version rule validation."""
        rules_manager = IntegrationVersionRules()
        
        # Valid compatible version (should pass with current HA version)
        is_valid, error = rules_manager.validate_requirement(
            "homeassistant", "aiohttp==3.9.0"
        )
        assert is_valid is True
        assert error is None

    def test_validate_requirement_range(self):
        """Test range version rule validation."""
        rules_manager = IntegrationVersionRules()
        
        # Valid version within range
        is_valid, error = rules_manager.validate_requirement(
            "zha", "zigpy==0.65.0"
        )
        assert is_valid is True
        assert error is None
        
        # Invalid version below range
        is_valid, error = rules_manager.validate_requirement(
            "zha", "zigpy==0.50.0"
        )
        assert is_valid is False
        assert "must be between versions 0.60.0 and 1.0.0" in error

    def test_validate_integration_requirements(self):
        """Test validating all requirements for an integration."""
        rules_manager = IntegrationVersionRules()
        
        # Valid requirements
        requirements = ["PyNaCl==1.6.0"]
        is_valid, errors = rules_manager.validate_integration_requirements(
            "mobile_app", requirements
        )
        assert is_valid is True
        assert len(errors) == 0
        
        # Invalid requirements
        requirements = ["PyNaCl==1.5.0"]
        is_valid, errors = rules_manager.validate_integration_requirements(
            "mobile_app", requirements
        )
        assert is_valid is False
        assert len(errors) == 1

    def test_add_rule(self):
        """Test adding custom rules."""
        rules_manager = IntegrationVersionRules()
        
        # Add a custom rule
        custom_rule = IntegrationVersionRule(
            package="test-package",
            rule_type=VersionRuleType.EXACT,
            version="1.0.0",
            reason="Test rule"
        )
        rules_manager.add_rule("test_integration", custom_rule)
        
        # Verify the rule was added
        test_rules = rules_manager.get_rules_for_integration("test_integration")
        assert "test-package" in test_rules
        assert test_rules["test-package"].version == "1.0.0"

    def test_no_rule_for_package(self):
        """Test validation when no rule exists for a package."""
        rules_manager = IntegrationVersionRules()
        
        # Should pass validation when no rule exists
        is_valid, error = rules_manager.validate_requirement(
            "mobile_app", "some-random-package==1.0.0"
        )
        assert is_valid is True
        assert error is None

    def test_invalid_requirement_format(self):
        """Test validation with invalid requirement format."""
        rules_manager = IntegrationVersionRules()
        
        # Invalid requirement should return False with error
        is_valid, error = rules_manager.validate_requirement(
            "mobile_app", "invalid-requirement-format"
        )
        assert is_valid is False
        assert "Error validating requirement" in error


class TestIntegrationRulesConfig:
    """Test the integration rules configuration."""

    def test_load_integration_version_rules(self):
        """Test loading rules from configuration."""
        rules = load_integration_version_rules()
        
        # Check that rules are loaded
        assert "homeassistant" in rules
        assert "mobile_app" in rules
        assert "conversation" in rules
        
        # Check specific rule
        assert "aiohttp" in rules["homeassistant"]
        aiohttp_rule = rules["homeassistant"]["aiohttp"]
        assert aiohttp_rule.rule_type == VersionRuleType.COMPATIBLE
        assert aiohttp_rule.ha_version_compatibility == "2024.x.x"

    def test_default_config_structure(self):
        """Test the default configuration structure."""
        assert len(DEFAULT_INTEGRATION_VERSION_RULES) > 0
        
        for config in DEFAULT_INTEGRATION_VERSION_RULES:
            assert "integration" in config
            assert "rules" in config
            assert isinstance(config["rules"], list)
            
            for rule in config["rules"]:
                assert "package" in rule
                assert "rule_type" in rule
                assert "reason" in rule


class TestRequirementsManagerWithVersionRules:
    """Test RequirementsManager integration with version rules."""

    @pytest.fixture
    def mock_hass(self):
        """Mock Home Assistant instance."""
        from homeassistant.core import HomeAssistant
        from unittest.mock import Mock
        
        hass = Mock(spec=HomeAssistant)
        hass.config = Mock()
        hass.config.skip_pip = False
        hass.config.skip_pip_packages = None
        hass.config.config_dir = "/config"
        hass.async_add_executor_job = Mock(side_effect=lambda f, *args: f(*args))
        hass.loop = Mock()
        return hass

    def test_requirements_manager_initialization(self, mock_hass):
        """Test RequirementsManager initializes with version rules."""
        manager = RequirementsManager(mock_hass)
        
        # Should have version rules loaded
        homeassistant_rules = manager.get_version_rules("homeassistant")
        assert len(homeassistant_rules) > 0
        assert "aiohttp" in homeassistant_rules

    def test_validate_integration_requirements_preview(self, mock_hass):
        """Test preview validation of integration requirements."""
        manager = RequirementsManager(mock_hass)
        
        # Valid requirements
        is_valid, errors = manager.validate_integration_requirements_preview(
            "mobile_app", ["PyNaCl==1.6.0"]
        )
        assert is_valid is True
        assert len(errors) == 0
        
        # Invalid requirements
        is_valid, errors = manager.validate_integration_requirements_preview(
            "mobile_app", ["PyNaCl==1.5.0"]
        )
        assert is_valid is False
        assert len(errors) == 1

    def test_add_version_rule(self, mock_hass):
        """Test adding version rules through RequirementsManager."""
        manager = RequirementsManager(mock_hass)
        
        # Add a custom rule
        custom_rule = IntegrationVersionRule(
            package="custom-package",
            rule_type=VersionRuleType.EXACT,
            version="2.0.0",
            reason="Custom test rule"
        )
        manager.add_version_rule("custom_integration", custom_rule)
        
        # Verify the rule was added
        rules = manager.get_version_rules("custom_integration")
        assert "custom-package" in rules
        assert rules["custom-package"].version == "2.0.0"
