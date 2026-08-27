# API Schemas Boundary

`backend.app.domain` is the sole source of truth for Quest, evidence,
VerifyResult, QuestEvent, and DeviceAction contracts.

This directory intentionally defines no domain models in TASK-002. Future API
DTOs or transport mappings may live here only when a business API is introduced;
they must import and map the domain contracts rather than redefine them.
