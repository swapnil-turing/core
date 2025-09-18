# Home Assistant Requirements Dry-Run Mode Implementation

## Overview

This implementation adds a comprehensive dry-run mode to Home Assistant's requirement installation system. The dry-run mode simulates package installation without actually running pip, providing detailed reporting on what would be installed, what's already installed, and what would fail.

## Key Features

### 1. Command Line Interface
- Added `--dry-run-requirements` flag to the Home Assistant CLI
- Integrated with existing argument parsing in `homeassistant/__main__.py`

### 2. Configuration Integration
- Added `dry_run_requirements` parameter to `RuntimeConfig` class
- Added `dry_run_requirements` attribute to Home Assistant config
- Proper propagation from CLI arguments to runtime configuration

### 3. Core Functionality
- **Simulation Function**: `simulate_package_install()` in `homeassistant/util/package.py`
  - Checks if packages are already installed using existing `is_installed()` function
  - Validates package requirements using `packaging.requirements`
  - Returns categorized results: would_install, already_installed, would_fail

### 4. RequirementsManager Integration
- Modified `RequirementsManager.async_process_requirements()` to handle dry-run mode
- Enhanced `_async_process_requirements()` with dry-run logic
- Added comprehensive logging with `[DRY RUN]` prefixes
- Integrated with existing pip lock and caching mechanisms

### 5. Comprehensive Reporting
- **Statistics Tracking**: Tracks packages in categories (would_install, already_installed, would_fail, skipped)
- **Summary Generation**: `get_dry_run_summary()` provides detailed reports including:
  - Total packages processed
  - Installation breakdown with visual indicators (✓/➜/✗)
  - Detailed package lists for each category
  - Success rate calculation
  - Formatted output with clear sections

### 6. Error Handling
- Preserves existing error handling behavior
- Still raises `RequirementsNotFound` for packages that would fail
- Maintains compatibility with existing failure tracking

## Implementation Details

### Files Modified

1. **homeassistant/__main__.py**
   - Added `--dry-run-requirements` CLI argument
   - Updated RuntimeConfig creation to include dry_run_requirements

2. **homeassistant/runner.py**
   - Added `dry_run_requirements: bool = False` to RuntimeConfig class

3. **homeassistant/bootstrap.py**
   - Added dry_run_requirements propagation to Home Assistant config
   - Added info logging when dry-run mode is enabled

4. **homeassistant/core_config.py**
   - Added `dry_run_requirements: bool = False` to config attributes

5. **homeassistant/util/package.py**
   - Added `simulate_package_install()` function
   - Uses existing `is_installed()` for package checking
   - Handles invalid requirements with proper error categorization

6. **homeassistant/requirements.py**
   - Enhanced RequirementsManager with dry-run statistics tracking
   - Modified async_process_requirements for dry-run logging
   - Enhanced _async_process_requirements with simulation logic
   - Added get_dry_run_summary() method
   - Added get_dry_run_summary() function for external access

### Key Functions

#### `simulate_package_install(requirements: list[str]) -> tuple[set[str], set[str], set[str]]`
- Simulates package installation without actual pip calls
- Returns: (would_be_installed, already_installed, would_fail)

#### `RequirementsManager.get_dry_run_summary() -> str`
- Generates comprehensive summary of dry-run results
- Includes statistics, package lists, and success rate
- Returns formatted multi-line string

#### `get_dry_run_summary(hass: HomeAssistant) -> str`
- External function to access dry-run summary
- Convenience wrapper around RequirementsManager method

## Usage Examples

### Command Line
```bash
# Run Home Assistant in dry-run mode
python -m homeassistant --dry-run-requirements --config /path/to/config

# Combine with other options
python -m homeassistant --dry-run-requirements --skip-pip-packages package1,package2
```

### Programmatic
```python
# Enable dry-run mode programmatically
hass.config.dry_run_requirements = True

# Process requirements (will simulate installation)
await async_process_requirements(hass, "component_name", ["package1==1.0.0", "package2>=2.0.0"])

# Get summary of dry-run results
summary = get_dry_run_summary(hass)
print(summary)
```

## Sample Output

```
============================================================
DRY-RUN REQUIREMENTS SUMMARY
============================================================
Total packages processed: 15

INSTALLATION BREAKDOWN:
  ✓ Already installed: 8 packages
  ➜ Would be installed: 6 packages
  ✗ Would fail to install: 1 packages

ALREADY INSTALLED PACKAGES:
  requests==2.28.1, aiohttp==3.8.1, voluptuous==0.13, 
  pyyaml==6.0, cryptography==38.0.1, pip>=21.0, 
  setuptools>=62.0, wheel>=0.36

PACKAGES THAT WOULD BE INSTALLED:
  homeassistant==2023.1.0, zigpy==0.51.5, zha-quirks==0.0.92,
  aiohttp-cors==0.7.0, sqlalchemy==1.4.45, pillow==9.3.0

PACKAGES THAT WOULD FAIL TO INSTALL:
  invalid-package==

SUCCESS RATE: 93.3%
============================================================
```

## Testing

The implementation includes comprehensive tests covering:
- Dry-run simulation functionality
- Statistics tracking accuracy
- Summary generation
- Error handling
- Integration with skip_pip_packages
- Edge cases (empty stats, only failures, etc.)

Test files created:
- `test_dry_run_logic.py` - Core logic testing
- `test_dry_run_complete.py` - Complete flow testing
- `test_cli_args.py` - CLI argument testing
- `dry_run_demo.py` - Usage demonstration

## Benefits

1. **Safety**: Test requirement installation without system changes
2. **Debugging**: Identify missing or problematic packages before installation
3. **Planning**: Understand what will be installed before deployment
4. **CI/CD**: Validate requirements in automated pipelines
5. **Performance**: Fast simulation without network downloads
6. **Compatibility**: Works with existing Home Assistant features

## Backward Compatibility

- All existing functionality remains unchanged
- Dry-run mode is opt-in via CLI flag or config setting
- Existing error handling and logging behavior preserved
- No breaking changes to public APIs

## Performance Impact

- Minimal overhead when dry-run mode is disabled
- Fast simulation using existing package metadata when enabled
- No actual network requests or package downloads
- Leverages existing caching mechanisms

This implementation provides a robust, comprehensive dry-run mode that enhances Home Assistant's requirement management capabilities while maintaining full backward compatibility.
