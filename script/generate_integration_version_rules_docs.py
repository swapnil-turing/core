#!/usr/bin/env python3
"""
Generate documentation for integration version pinning rules.

This script creates a comprehensive markdown document listing all
integration-specific version pinning rules that ensure compatibility
with Home Assistant's release cycle.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from homeassistant.integration_version_rules import (
    DEFAULT_INTEGRATION_VERSION_RULES,
    get_integration_rules_summary,
)


def generate_version_rules_report() -> str:
    """Generate a markdown report of all integration version rules."""
    report = []
    report.append("# Home Assistant Integration Version Pinning Rules")
    report.append("")
    report.append("This document lists all integration-specific version pinning rules ")
    report.append("that ensure compatibility with Home Assistant's release cycle.")
    report.append("")

    for config in sorted(DEFAULT_INTEGRATION_VERSION_RULES, key=lambda x: x["integration"]):
        integration = config["integration"]
        report.append(f"## {integration}")
        report.append("")

        for rule in sorted(config["rules"], key=lambda x: x["package"]):
            report.append(f"### {rule['package']}")
            report.append("")
            report.append(f"**Rule Type:** {rule['rule_type']}")

            if rule["version"]:
                report.append(f"**Version:** {rule['version']}")
            if rule["min_version"]:
                report.append(f"**Minimum Version:** {rule['min_version']}")
            if rule["max_version"]:
                report.append(f"**Maximum Version:** {rule['max_version']}")
            if rule["ha_version_compatibility"]:
                report.append(f"**HA Version Compatibility:** {rule['ha_version_compatibility']}")

            report.append(f"**Reason:** {rule['reason']}")
            report.append("")

    return "\n".join(report)


def main() -> int:
    """Generate integration version rules documentation."""
    parser = argparse.ArgumentParser(
        description="Generate documentation for integration version pinning rules"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="integration_version_rules.md",
        help="Output file path (default: integration_version_rules.md)"
    )
    parser.add_argument(
        "--summary", "-s",
        action="store_true",
        help="Also print a summary of the rules"
    )
    parser.add_argument(
        "--check", "-c",
        action="store_true",
        help="Check if the documentation is up to date"
    )
    
    args = parser.parse_args()
    
    try:
        # Generate the report
        report = generate_version_rules_report()
        
        if args.summary:
            # Print summary
            summary = get_integration_rules_summary()
            print("Integration Version Rules Summary:")
            print(f"- Total integrations with rules: {summary['total_integrations']}")
            print(f"- Total rules: {summary['total_rules']}")
            print("- Rule types:")
            for rule_type, count in summary['rule_types'].items():
                print(f"  - {rule_type}: {count}")
            print()
        
        output_path = Path(args.output)
        
        if args.check:
            # Check if the documentation is up to date
            if output_path.exists():
                existing_content = output_path.read_text(encoding="utf-8")
                if existing_content == report:
                    print(f"Documentation at {output_path} is up to date.")
                    return 0
                else:
                    print(f"Documentation at {output_path} is out of date.")
                    return 1
            else:
                print(f"Documentation file {output_path} does not exist.")
                return 1
        
        # Write the report to file
        output_path.write_text(report, encoding="utf-8")
        print(f"Integration version rules documentation generated at {output_path}")
        
        return 0
        
    except Exception as e:
        print(f"Error generating documentation: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
