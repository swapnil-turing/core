# Home Assistant Integration Version Pinning Rules

This document lists all integration-specific version pinning rules 
that ensure compatibility with Home Assistant's release cycle.

## bluetooth

### bleak

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** Bluetooth Low Energy stack must remain compatible with HA Bluetooth subsystem

### bluetooth-adapters

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** Bluetooth adapter management must sync with HA hardware abstraction

### habluetooth

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** Home Assistant Bluetooth integration requires coordinated releases

## cloud

### acme

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** ACME protocol library for SSL certificate management

### hass-nabucasa

**Rule Type:** minimum
**Minimum Version:** 1.1.0
**Reason:** Cloud service requires minimum version for security and feature compatibility

## conversation

### hassil

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** Intent parsing library must remain compatible with conversation features

### home-assistant-intents

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** Intents must be synchronized with HA release cycle for proper functionality

## frontend

### home-assistant-frontend

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** Frontend must be tightly coupled with HA core releases for feature parity

## homeassistant

### Jinja2

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** Template engine compatibility with HA frontend

### aiohttp

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** Core HTTP library must maintain compatibility with HA release cycle

### voluptuous

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** Configuration validation must remain stable across releases

## http

### aiohttp

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** HTTP server component requires stable aiohttp integration

### aiohttp_cors

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** CORS support must remain stable for API compatibility

## mobile_app

### PyNaCl

**Rule Type:** exact
**Version:** 1.6.0
**Reason:** Security library with specific API requirements for mobile app encryption

## recorder

### SQLAlchemy

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** Database ORM must remain compatible across HA releases for migration stability

## websocket_api

### aiohttp

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** WebSocket API relies on specific aiohttp features for connection handling

## zha

### bellows

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** EZSP (Silicon Labs) radio library must remain compatible with ZHA

### zigpy

**Rule Type:** range
**Minimum Version:** 0.60.0
**Maximum Version:** 1.0.0
**Reason:** Zigbee stack requires specific version range for protocol compatibility

## zwave_js

### zwave-js-server-python

**Rule Type:** compatible
**HA Version Compatibility:** 2024.x.x
**Reason:** Z-Wave JS server client must remain synchronized with HA Z-Wave features
