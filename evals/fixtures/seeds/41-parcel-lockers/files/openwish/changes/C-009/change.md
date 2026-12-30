+++
id = "C-009"
title = "Tell recipients their parcel is ready"
needs = ["N-002"]
status = "open"
mode = "default"
+++

## Purpose

A recipient hears about a stored parcel without asking.

## Scope

- Delivers now: one message per stored parcel, in the recipient's language (N-002).
- Preserves: everything else.
- Defers: nothing.
- Prerequisites: none.

## Approach

When the locker door closes on a new parcel, the `ParcelStored` event triggers `notify()`. A nightly job finds
parcels whose message was never sent and sends it. Wording lives in `lockers/wording.py`.

## Verification

Integration tests for the event path and for the nightly job.
