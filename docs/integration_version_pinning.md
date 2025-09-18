# Integration Version Pinning Rules

This document describes the integration version pinning rules system that ensures compatibility between Home Assistant integrations and the core Home Assistant release cycle.

## Overview

The version pinning rules system allows Home Assistant to enforce specific version requirements for packages used by integrations, ensuring:

- **Stability**: Critical packages maintain compatibility with Home Assistant releases
- **Security**: Security-sensitive packages use approved versions
- **Compatibility**: Integration packages work reliably with Home Assistant's release cycle
- **Predictability**: Clear rules prevent version conflicts during updates

## How It Works

### Core Components

1. **IntegrationVersionRules**: Manages version pinning rules for integrations
2. **IntegrationVersionRule**: Defines individual version rules for packages
3. **VersionRuleType**: Enumerates different types of version constraints
4. **Configuration System**: Loads rules from `integration_version_rules.py`

### Rule Types

The system supports five types of version rules:

#### 1. Exact Version (`exact`)
Requires a specific package version.

**Example:**
```python
IntegrationVersionRule(
    package="PyNaCl",
    rule_type=VersionRuleType.EXACT,
    version="1.6.0",
    reason="Security library with specific API requirements"
)
```

**Valid:** `PyNaCl==1.6.0`
**Invalid:** `PyNaCl==1.5.0`, `PyNaCl>=1.6.0`

#### 2. Minimum Version (`minimum`)
Requires at least a specific version.

**Example:**
```python
IntegrationVersionRule(
    package="hass-nabucasa",
    rule_type=VersionRuleType.MINIMUM,
    min_version="1.1.0",
    reason="Cloud service compatibility"
)
```

**Valid:** `hass-nabucasa==1.1.0`, `hass-nabucasa>=1.2.0`
**Invalid:** `hass-nabucasa==1.0.0`

#### 3. Maximum Version (`maximum`)
Requires staying below a specific version.

**Example:**
```python
IntegrationVersionRule(
    package="some-package",
    rule_type=VersionRuleType.MAXIMUM,
    max_version="2.0.0",
    reason="Avoid breaking changes in v2"
)
```

**Valid:** `some-package==1.9.0`, `some-package<2.0.0`
**Invalid:** `some-package==2.0.0`, `some-package>=2.0.0`

#### 4. Version Range (`range`)
Requires a version within a specific range.

**Example:**
```python
IntegrationVersionRule(
    package="zigpy",
    rule_type=VersionRuleType.RANGE,
    min_version="0.60.0",
    max_version="1.0.0",
    reason="Zigbee stack compatibility"
)
```

**Valid:** `zigpy==0.65.0`, `zigpy>=0.60.0,<1.0.0`
**Invalid:** `zigpy==0.50.0`, `zigpy==1.1.0`

#### 5. Home Assistant Compatible (`compatible`)
Requires versions compatible with the current Home Assistant release cycle.

**Example:**
```python
IntegrationVersionRule(
    package="aiohttp",
    rule_type=VersionRuleType.COMPATIBLE,
    ha_version_compatibility="2024.x.x",
    reason="Core HTTP library compatibility"
)
```

**Valid:** Versions that maintain compatibility with HA 2024.x.x releases
**Invalid:** Major version jumps that could break compatibility

## Integration with RequirementsManager

The version pinning rules are integrated into the `RequirementsManager` class:

### Automatic Validation

When an integration's requirements are processed, they are automatically validated against the version rules:

```python
async def async_process_requirements(self, name: str, requirements: list[str]) -> None:
    # Validate requirements against version rules first
    is_valid, errors = self.version_rules.validate_integration_requirements(name, requirements)
    if not is_valid:
        error_msg = f"Version rule violations for {name}: {'; '.join(errors)}"
        raise RequirementsNotFound(name, requirements)
```

### Preview Validation

You can preview validation without installing requirements:

```python
manager = RequirementsManager(hass)
is_valid, errors = manager.validate_integration_requirements_preview(
    "mobile_app", ["PyNaCl==1.6.0"]
)
```

## Configuration

Version rules are configured in `homeassistant/integration_version_rules.py`. The configuration follows this structure:

```python
DEFAULT_INTEGRATION_VERSION_RULES: list[IntegrationRulesConfig] = [
    {
        "integration": "integration_name",
        "rules": [
            {
                "package": "package_name",
                "rule_type": "exact|minimum|maximum|range|compatible",
                "version": "1.0.0",  # For exact rules
                "min_version": "1.0.0",  # For minimum and range rules
                "max_version": "2.0.0",  # For maximum and range rules
                "ha_version_compatibility": "2024.x.x",  # For compatible rules
                "reason": "Explanation of why this rule exists"
            }
        ]
    }
]
```

## Current Rules

The system currently includes version pinning rules for the following integrations:

- **homeassistant**: Core packages (aiohttp, voluptuous, Jinja2)
- **mobile_app**: Security libraries (PyNaCl)
- **conversation**: Intent processing libraries
- **cloud**: Cloud service integration
- **bluetooth**: Bluetooth stack components
- **zha**: Zigbee Home Automation
- **zwave_js**: Z-Wave JS integration
- **frontend**: Frontend components
- **websocket_api**: WebSocket API dependencies
- **http**: HTTP server components
- **recorder**: Database components

## Adding New Rules

To add new version pinning rules:

1. **Edit the configuration**: Add rules to `homeassistant/integration_version_rules.py`
2. **Choose the appropriate rule type**: Select based on compatibility needs
3. **Provide clear reasoning**: Explain why the rule is necessary
4. **Test the rule**: Use the preview validation to test
5. **Update documentation**: Run the documentation generator

### Example: Adding a New Rule

```python
{
    "integration": "my_integration",
    "rules": [
        {
            "package": "critical-package",
            "rule_type": "exact",
            "version": "1.2.3",
            "reason": "This specific version is required for API compatibility"
        }
    ]
}
```

## Runtime Rule Management

You can add rules at runtime:

```python
from homeassistant.requirements import IntegrationVersionRule, VersionRuleType

rule = IntegrationVersionRule(
    package="dynamic-package",
    rule_type=VersionRuleType.MINIMUM,
    min_version="2.0.0",
    reason="Runtime compatibility requirement"
)

manager.add_version_rule("my_integration", rule)
```

## Validation Process

The validation process follows these steps:

1. **Parse the requirement**: Extract package name and version specifier
2. **Find matching rule**: Look up rules for the integration and package
3. **Apply rule logic**: Check if the requirement satisfies the rule
4. **Return result**: Provide validation status and error messages

### Error Messages

Clear error messages are provided for rule violations:

- **Exact version**: "Package PyNaCl must be exactly version 1.6.0"
- **Minimum version**: "Package hass-nabucasa must be at least version 1.1.0"
- **Maximum version**: "Package some-package must not exceed version 2.0.0"
- **Range**: "Package zigpy must be between versions 0.60.0 and 1.0.0"
- **Compatible**: "Package aiohttp version 4.0.0 may not be compatible with HA 2024.1.0"

## Integration with Development Tools

### hassfest Integration

The version rules are integrated into the `hassfest` development tool:

```python
# Check integration-specific version rules
from homeassistant.requirements import IntegrationVersionRules
version_rules = IntegrationVersionRules()
is_valid, errors = version_rules.validate_integration_requirements(
    integration.domain, list(integration_requirements)
)

if not is_valid:
    for error in errors:
        integration.add_error("requirements", error)
```

### Documentation Generation

Generate documentation for all version rules:

```bash
python3 script/generate_integration_version_rules_docs.py
```

This creates a comprehensive markdown document listing all rules.

## Best Practices

### When to Use Version Pinning

Use version pinning rules when:

1. **Security is critical**: Cryptographic or security libraries
2. **API stability is required**: Libraries with breaking changes
3. **Integration testing is limited**: Hard-to-test integrations
4. **External dependencies exist**: Cloud services, hardware interfaces
5. **Performance is critical**: Performance-sensitive libraries

### Rule Type Selection

Choose rule types based on maintenance needs:

- **Exact**: Use sparingly, only when absolutely necessary
- **Minimum**: Good for security updates and bug fixes
- **Maximum**: Use to prevent breaking changes
- **Range**: Balanced approach for stable APIs
- **Compatible**: Best for HA-tied packages

### Documentation

Always include clear reasoning:

```python
reason="Security library with specific API requirements for mobile app encryption"
reason="Intents must be synchronized with HA release cycle for proper functionality"
reason="Bluetooth stack must remain compatible with HA Bluetooth subsystem"
```

## Troubleshooting

### Common Issues

1. **Rule not being applied**: Check integration name and package name spelling
2. **Validation failing unexpectedly**: Verify rule configuration and version specifiers
3. **Performance impact**: Rules are cached, but complex validation may slow startup

### Debugging

Enable debug logging to see validation details:

```python
import logging
logging.getLogger("homeassistant.requirements").setLevel(logging.DEBUG)
```

### Testing Rules

Use the preview validation for testing:

```python
manager = RequirementsManager(hass)
is_valid, errors = manager.validate_integration_requirements_preview(
    "my_integration", ["package==1.0.0"]
)
print(f"Validation result: {is_valid}")
if errors:
    print(f"Errors: {errors}")
```

## Future Enhancements

Planned improvements to the version pinning system:

1. **Dynamic rule updates**: Allow rules to be updated without restarts
2. **Integration-specific overrides**: Allow users to override rules for specific integrations
3. **Automated rule suggestions**: Analyze integration failures to suggest rules
4. **Version compatibility matrix**: Track compatibility across HA versions
5. **Integration testing integration**: Use test results to inform rule creation

## Contributing

To contribute to the version pinning rules system:

1. **Add rules for your integration**: Submit PRs with well-reasoned rules
2. **Improve validation logic**: Enhance the validation algorithms
3. **Add rule types**: Propose new rule types for specific use cases
4. **Documentation**: Improve documentation and examples
5. **Testing**: Add comprehensive tests for edge cases

When adding new rules, consider:

- **Impact on users**: Will this break existing installations?
- **Maintenance burden**: How often will the rule need updates?
- **Justification**: Is the rule absolutely necessary?
- **Alternatives**: Are there better approaches to achieve the goal?
