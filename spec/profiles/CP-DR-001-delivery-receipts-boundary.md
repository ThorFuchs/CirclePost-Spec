# CP-DR-001 — V1 delivery receipts boundary

**Status:** Normative profile, frozen with this edition; it changes only through numbered errata. Independent review (OI-13) open. Not a qualification.  
**Version:** 1.0-draft.2  
**Date:** 2026-12-02

## 1. Scope

V1 has no endpoint delivery, processing, read, acceptance, acknowledgement or shared cursor extension. No new resource, API operation, capability marker, positive feature name, receipt schema, token, per-recipient state or subscription. Names delivery-receipts, delivery-receipt, read-receipts, read-receipt, endpoint-receipts, acknowledgements and cursors MUST NOT be advertised as Core/optional features. A client MUST NOT interpret such an advertisement as permission to use a V1 extension. A later extension requires a separately reviewed protocol/version decision.

Existing AppendReceipt and LeaveReceipt are unchanged: the former attests Delivery Service persistence at original commit; the latter attests committed departure/closure with narrow retry window. Provision/activation/rotation responses are scoped technical facts, not delivery receipts. HTTP Fetch means a response was selected and sent, not that any endpoint durably received, verified, decrypted, integrated or displayed it. APNs/FCM acceptance is not endpoint or human receipt. A local cursor tracks only that endpoint's durably verified MLS application/Commit integration or exact own echo (an unverified stale record blocks cursor progress under CP-MLS-001); never expose it as a peer acknowledgement. No inferred delivery/read/acceptance from any transport event.

## 2. Exclusion and state

The following unassigned path families are explicit negative witnesses within /v1/circles/{circleID}: path segments receipts, delivery-receipts, read-receipts, endpoint-receipts, acknowledgements, acks, cursors and read-markers, at any descendant level after the CircleID, with optional subpaths/trailing slash. Match literal complete segments; the ordinary messages, head, leave and rotation routes stay unchanged. These families return generic 404 circlepost.resource_not_found irrespective of method, authentication or Circle state, before body processing, storage/key lookup, nonce or budget admission, allocation, mutation, retention change or Push dispatch. Other unassigned aliases must likewise never provide receipt behavior. No per-recipient cursor/acknowledgement/receipt table, index, state or retention gate. Fetch remains non-destructive and independent; no per-reader delivery state on Delivery Service. No automatic purge or different TTL based on received/read flags.

## 3. Application-level semantics

An application may voluntarily send an acknowledgement as ordinary encrypted MLS application data through the existing Append/Pull contract. CirclePost specifies no acknowledgement payload, delivery assertion vocabulary, automatic acknowledgement, semantics, sender obligation, or acknowledgement-of-acknowledgement loop. Such data must obey all ordinary limits, retention and closure. The Delivery Service MUST remain opaque and cannot distinguish an acknowledgement from any other application message. A receiver must validate authenticated MLS data and decide what the assertion means locally; a peer's assertion is not independent proof of human action. Clients may show locally verified transport acceptance, own integration or authenticated app assertions with precise labels and provenance, never silently translate them into stronger claims. No new trust or server-side receipt semantics.

## 4. Qualification

CP-E001–E006 cover API, discovery, schema/negative routes, privacy and client semantics. Model/scaffold tests do not establish live Delivery Service or native client conformance. This profile adds no operation or schema; no real service or new data model is enabled.
