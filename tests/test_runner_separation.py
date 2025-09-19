"""Test the separation of concerns in runner.py."""

import asyncio
from unittest.mock import Mock, patch
import pytest

from homeassistant.runner import (
    RuntimeConfig,
    RuntimeConfigurationParser,
    ExecutionOrchestrator,
)


class TestRuntimeConfigurationParser:
    """Test RuntimeConfigurationParser class."""

    def test_parse_and_validate_valid_config(self, tmp_path):
        """Test parsing valid configuration."""
        config_dir = str(tmp_path)
        runtime_config = RuntimeConfig(config_dir=config_dir)
        
        parser = RuntimeConfigurationParser(runtime_config)
        validated_config = parser.parse_and_validate()
        
        assert validated_config == runtime_config
        assert parser._validated_config == runtime_config

    def test_parse_and_validate_nonexistent_config_dir(self):
        """Test parsing with non-existent config directory."""
        config_dir = "/nonexistent/path"
        runtime_config = RuntimeConfig(config_dir=config_dir)
        
        parser = RuntimeConfigurationParser(runtime_config)
        
        with pytest.raises(ValueError, match="Configuration directory does not exist"):
            parser.parse_and_validate()

    def test_parse_and_validate_invalid_log_rotate_days(self, tmp_path):
        """Test parsing with invalid log_rotate_days."""
        config_dir = str(tmp_path)
        runtime_config = RuntimeConfig(
            config_dir=config_dir,
            log_rotate_days=-1
        )
        
        parser = RuntimeConfigurationParser(runtime_config)
        
        with pytest.raises(ValueError, match="log_rotate_days must be positive"):
            parser.parse_and_validate()

    def test_setup_system_configuration(self, tmp_path):
        """Test system configuration setup."""
        config_dir = str(tmp_path)
        runtime_config = RuntimeConfig(config_dir=config_dir)
        
        parser = RuntimeConfigurationParser(runtime_config)
        
        with patch('homeassistant.runner._enable_posix_spawn') as mock_posix, \
             patch('homeassistant.runner.set_open_file_descriptor_limit') as mock_fd:
            parser.setup_system_configuration()
            
            mock_posix.assert_called_once()
            mock_fd.assert_called_once()

    def test_get_event_loop_policy(self, tmp_path):
        """Test getting event loop policy."""
        config_dir = str(tmp_path)
        runtime_config = RuntimeConfig(config_dir=config_dir, debug=True)
        
        parser = RuntimeConfigurationParser(runtime_config)
        policy = parser.get_event_loop_policy()
        
        assert policy.debug is True


class TestExecutionOrchestrator:
    """Test ExecutionOrchestrator class."""

    def test_init(self, tmp_path):
        """Test initialization."""
        config_dir = str(tmp_path)
        runtime_config = RuntimeConfig(config_dir=config_dir)
        
        orchestrator = ExecutionOrchestrator(runtime_config)
        
        assert orchestrator.runtime_config == runtime_config
        assert orchestrator._loop is None

    def test_create_event_loop(self, tmp_path):
        """Test event loop creation."""
        config_dir = str(tmp_path)
        runtime_config = RuntimeConfig(config_dir=config_dir)
        
        orchestrator = ExecutionOrchestrator(runtime_config)
        loop = orchestrator.create_event_loop()
        
        assert isinstance(loop, asyncio.AbstractEventLoop)
        assert orchestrator._loop is loop

    async def test_cleanup_event_loop(self, tmp_path):
        """Test event loop cleanup."""
        config_dir = str(tmp_path)
        runtime_config = RuntimeConfig(config_dir=config_dir)
        
        orchestrator = ExecutionOrchestrator(runtime_config)
        loop = orchestrator.create_event_loop()
        
        # Set up some state to verify cleanup
        asyncio.set_event_loop(loop)
        
        await orchestrator.cleanup_event_loop(loop)
        
        # Verify cleanup
        assert asyncio.get_event_loop() != loop

    @patch('homeassistant.runner.bootstrap.async_setup_hass')
    async def test_setup_and_run_hass_success(self, mock_setup, tmp_path):
        """Test successful Home Assistant setup and run."""
        config_dir = str(tmp_path)
        runtime_config = RuntimeConfig(config_dir=config_dir)
        
        # Mock successful setup
        mock_hass = Mock()
        mock_hass.async_run = asyncio.coroutine(lambda: 0)
        mock_setup.return_value = mock_hass
        
        orchestrator = ExecutionOrchestrator(runtime_config)
        result = await orchestrator.setup_and_run_hass()
        
        assert result == 0
        mock_setup.assert_called_once_with(runtime_config)
        mock_hass.async_run.assert_called_once()

    @patch('homeassistant.runner.bootstrap.async_setup_hass')
    async def test_setup_and_run_hass_failure(self, mock_setup, tmp_path):
        """Test Home Assistant setup failure."""
        config_dir = str(tmp_path)
        runtime_config = RuntimeConfig(config_dir=config_dir)
        
        # Mock failed setup
        mock_setup.return_value = None
        
        orchestrator = ExecutionOrchestrator(runtime_config)
        result = await orchestrator.setup_and_run_hass()
        
        assert result == 1
        mock_setup.assert_called_once_with(runtime_config)
