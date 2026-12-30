+++
id = "C-011"
title = "Cheaper weekly report"
needs = ["N-004"]
status = "open"
mode = "default"
+++

## Purpose

The weekly report reads all pickups since the start on every opening. It should cost the same however long the laundry has run.

## Scope

- Delivers now: the weekly report reads stored summaries (N-004).
- Preserves: everything else.
- Defers: nothing.
- Prerequisites: none.

## Approach

`record_pickup` updates `weekly_summary`; `weekly()` reads it. The old sum stays for weeks without a summary.

## Verification

Same totals as before; a late pickup is counted.
