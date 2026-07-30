# ADR 0005: Cognitive Kernel with ports and in-process events

## Status

Accepted for ARGO 0.9.0.

## Context

ARGO's cognition, knowledge, memory and tools must evolve independently. Direct service-to-service dependencies would make replacement and testing progressively harder.

## Decision

Introduce a Cognitive Kernel that coordinates capability ports and publishes immutable observational events. Existing services remain outside the kernel and will be connected through adapters.

The first event bus is synchronous and in-process. Handler failures are collected and isolated from request execution. Lifecycle-managed components start in registration order and stop in reverse order.

## Consequences

- Modules can be replaced behind protocols.
- Interfaces can share the same execution boundary.
- Metrics and audit subscribers do not contaminate core logic.
- Adapters must be written for existing services.
- Durable asynchronous events remain a later concern.
