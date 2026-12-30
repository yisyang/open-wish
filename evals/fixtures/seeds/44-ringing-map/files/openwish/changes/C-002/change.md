+++
id = "C-002"
title = "Quicker station map"
needs = ["N-001"]
status = "open"
mode = "default"
+++

## Purpose

Volunteers say the map is slow.

## Scope

- Delivers now: a map that opens quickly (N-001).
- Preserves: everything else.
- Defers: nothing.
- Prerequisites: none.

## Approach

Index on `observations(station_id)`; a cache of one minute.

## Verification

Opening time, measured by hand.
