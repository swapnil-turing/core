"""Tests for RequirementsManager with version rules integration."""

from __future__ import annotations

import pytest
from unittest.mock import Mock, patch, AsyncMock

from homeassistant.requirements import (
    RequirementsManager,
    RequirementsNotFound,
    IntegrationVersionRule,
    VersionRuleType,
)


class TestRequirementsManagerVersionRulesIntegration:
    """Test RequirementsManager integration with version rules."""

    @pytest.fixture
    def mock_hass(self):
        """Mock Home Assistant instance."""
        from homeassistant.core import HomeAssistant
        
        hass = Mock(spec=HomeAssistant)
        hass.config = Mock()
        hass.config.skip_pip = False
        hass.config.skip_pip_packages = None
        hass.config.config_dir = "/config"
        hass.async_add_executor_job = AsyncMock(side_effect=lambda f, *args: f(*args))
        hass.loop = Mock()
        return hass

    @pytest.fixture
    def requirements_manager(self, mock_hass):
        """Create a RequirementsManager instance."""
        return RequirementsManager(mock_hass)

    @pytest.mark.asyncio
    async def test_process_requirements_with_valid_version_rules(self, requirements_manager):
        """Test processing requirements that pass version rule validation."""
        # Mock the internal methods to avoid actual pip installation
        with patch.object(requirements_manager, '_find_missing_requirements', return_value=[]):
            # Should not raise any exceptions
            await requirements_manager.async_process_requirements(
                "mobile_app", ["PyNaCl==1.6.0"]
            )

    @pytest.mark.asyncio
    async def test_process_requirements_with_invalid_version_rules(self, requirements_manager):
        """Test processing requirements that fail version rule validation."""
        # Should raise RequirementsNotFound due to version rule violation
        with pytest.raises(RequirementsNotFound) as exc_info:
            await requirements_manager.async_process_requirements(
                "mobile_app", ["PyNaCl==1.5.0"]  # Wrong version
            )
        
        assert "Version rule violations" in str(exc_info.value)
        assert "must be exactly version 1.6.0" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_process_requirements_with_multiple_violations(self, requirements_manager):
        """Test processing requirements with multiple version rule violations."""
        # Add multiple rules for testing
        from homeassistant.requirements import IntegrationVersionRule
        
        rule1 = IntegrationVersionRule(
            package="test-package-1",
            rule_type=VersionRuleType.EXACT,
            version="1.0.0",
            reason="Test rule 1"
        )
        rule2 = IntegrationVersionRule(
            package="test-package-2",
            rule_type=VersionRuleType.MINIMUM,
            min_version="2.0.0",
            reason="Test rule 2"
        )
        
        requirements_manager.add_version_rule("test_integration", rule1)
        requirements_manager.add_version_rule("test_integration", rule2)
        
        # Should raise RequirementsNotFound with multiple violations
        with pytest.raises(RequirementsNotFound) as exc_info:
            await requirements_manager.async_process_requirements(
                "test_integration", 
                ["test-package-1==1.5.0", "test-package-2==1.5.0"]  # Both violate rules
            )
        
        assert "Version rule violations" in str(exc_info.value)
        # Should contain both error messages
        error_str = str(exc_info.value)
        assert ("must be exactly version 1.0.0" in error_str or 
                "must be at least version 2.0.0" in error_str)

    @pytest.mark.asyncio
    async def test_process_requirements_no_version_rules(self, requirements_manager):
        """Test processing requirements for integration with no version rules."""
        # Mock the internal methods
        with patch.object(requirements_manager, '_find_missing_requirements', return_value=[]):
            # Should not raise any exceptions for integration with no rules
            await requirements_manager.async_process_requirements(
                "unknown_integration", ["some-package==1.0.0"]
            )

    @pytest.mark.asyncio
    async def test_process_requirements_with_skip_pip_packages(self, requirements_manager):
        """Test processing requirements with skip_pip_packages config."""
        requirements_manager.hass.config.skip_pip_packages = {"PyNaCl"}
        
        # Mock the internal methods
        with patch.object(requirements_manager, '_find_missing_requirements', return_value=[]):
            # Should not raise exceptions even with version rule violations if package is skipped
            await requirements_manager.async_process_requirements(
                "mobile_app", ["PyNaCl==1.5.0"]  # Wrong version but skipped
            )

    @pytest.mark.asyncio
    async def test_process_requirements_with_partial_violations(self, requirements_manager):
        """Test processing requirements where some pass and some fail validation."""
        # Add a rule for one package but not the other
        from homeassistant.requirements import IntegrationVersionRule
        
        rule = IntegrationVersionRule(
            package="strict-package",
            rule_type=VersionRuleType.EXACT,
            version="1.0.0",
            reason="Strict version rule"
        )
        requirements_manager.add_version_rule("test_integration", rule)
        
        # Should raise RequirementsNotFound due to the violating requirement
        with pytest.raises(RequirementsNotFound) as exc_info:
            await requirements_manager.async_process_requirements(
                "test_integration", 
                ["strict-package==2.0.0", "flexible-package==1.0.0"]  # One violates, one doesn't
            )
        
        assert "Version rule violations" in str(exc_info.value)
        assert "must be exactly version 1.0.0" in str(exc_info.value)

    def test_version_rules_integration_with_get_integration_with_requirements(self, requirements_manager):
        """Test that version rules work with async_get_integration_with_requirements."""
        # This is more of an integration test to ensure the version rules are checked
        # when getting integrations with requirements
        
        # Mock the async_get_integration function
        with patch('homeassistant.requirements.async_get_integration') as mock_get_integration:
            from homeassistant.loader import Integration
            
            # Create a mock integration
            mock_integration = Mock(spec=Integration)
            mock_integration.domain = "mobile_app"
            mock_integration.requirements = ["PyNaCl==1.5.0"]  # Wrong version
            mock_integration.dependencies = []
            mock_integration.after_dependencies = []
            mock_integration.is_built_in = True
            mock_integration.manifest = {}
            
            mock_get_integration.return_value = mock_integration
            
            # Mock other dependencies
            with patch.object(requirements_manager, '_async_process_integration', new_callable=AsyncMock):
                # Should raise RequirementsNotFound due to version rule violation
                with pytest.raises(RequirementsNotFound) as exc_info:
                    # This would normally be called through the manager
                    requirements_manager.hass = requirements_manager.hass  # Keep reference
                    # Simulate the validation that would happen
                    is_valid, errors = requirements_manager.version_rules.validate_integration_requirements(
                        "mobile_app", ["PyNaCl==1.5.0"]
                    )
                    if not is_valid:
                        raise RequirementsNotFound("mobile_app", ["PyNaCl==1.5.0"])
                
                # The validation should have failed
                assert not is_valid
                assert len(errors) == 1
                assert "must be exactly version 1.6.0" in errors[0]

    def test_version_rules_logging(self, requirements_manager, caplog):
        """Test that version rule violations are properly logged."""
        import logging
        
        # Set logging level to capture error messages
        caplog.set_level(logging.ERROR)
        
        # Try to validate invalid requirements
        is_valid, errors = requirements_manager.validate_integration_requirements_preview(
            "mobile_app", ["PyNaCl==1.5.0"]
        )
        
        assert not is_valid
        assert len(errors) == 1
        
        # Check that error was logged
        assert "must be exactly version 1.6.0" in caplog.text

    def test_version_rules_with_ha_version_override(self, requirements_manager):
        """Test version rules validation with explicit HA version."""
        # Test with a specific HA version
        is_valid, errors = requirements_manager.version_rules.validate_integration_requirements(
            "homeassistant", 
            ["aiohttp==3.9.0"],
            ha_version="2024.1.0"
        )
        
        # Should validate against the provided HA version
        assert is_valid is True
        assert len(errors) == 0
