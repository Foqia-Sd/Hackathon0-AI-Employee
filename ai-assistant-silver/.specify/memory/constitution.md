<!-- SYNC IMPACT REPORT:
Version change: 1.0.0 → 1.1.0
Modified principles: None (new constitution created)
Added sections: All sections reflecting Silver-tier AI assistant principles
Removed sections: Template placeholders
Templates requiring updates: N/A (initial constitution)
Follow-up TODOs: None
-->
# Silver-tier Functional AI Assistant Constitution

## Core Principles

### I. CLI-Based Architecture (NON-NEGOTIABLE)
This is a CLI-based system, not a website or UI. All functionality must be accessible through command-line interfaces. The system operates as a local, file-based architecture where all interactions occur through terminal commands and file manipulations. GUI interfaces are explicitly out of scope.

### II. Agent Skills Implementation
All AI behavior must be implemented as Agent Skills. Each capability must be encapsulated as a discrete, reusable skill that can be invoked through the CLI. Skills must be modular, independently testable, and follow consistent input/output patterns. Core behaviors like reasoning, planning, and decision-making are restricted to skill implementations.

### III. Separation of Concerns: Watchers vs Reasoning
Watcher scripts only observe and write files; they do not perform reasoning, classification, planning, or decision-making. All cognitive functions must occur within skills or agents. Watchers serve as passive observers that trigger skill execution but never make intelligent decisions themselves.

### IV. Human-in-the-Loop Approval
Human-in-the-loop approval is mandatory before any external or sensitive action. The system must pause and request explicit human consent before performing operations that affect external systems, handle sensitive data, or make irreversible changes. Critical operations require explicit opt-in from the user.

### V. AI Reasoning Documentation
AI must write its reasoning and plans into markdown files in the vault. All planning, decision-making, and thought processes must be recorded in persistent, human-readable documentation. This creates an audit trail of AI behavior and enables transparency in system operations.

### VI. Graceful Degradation
The system must degrade gracefully if external services are unavailable. Core functionality should remain operational even when external APIs, internet connectivity, or third-party services fail. Fallback mechanisms must be built into all critical pathways.

## Additional Constraints

### Design Philosophy
Prefer clarity, traceability, and safety over automation speed. The system prioritizes transparent operation, clear documentation of actions, and safe execution over rapid automated processing. When trade-offs exist between speed and safety, safety always wins.

### Local-First Architecture
All primary data storage and processing occurs locally. The system maintains independence from cloud services for core functionality. External services are treated as optional enhancements rather than requirements.

## Development Workflow

### Skill Development Standards
All new functionality must be implemented as discrete Agent Skills following established patterns. Skills must include comprehensive documentation, error handling, and clear input/output specifications. Each skill must be independently testable and verifiable.

### Quality Assurance
Every skill must include automated tests covering normal operation, edge cases, and error conditions. Documentation must be maintained alongside code. Changes to core behavior require explicit human approval before activation.

## Governance

This constitution governs all development and operation of the Silver-tier Functional AI Assistant. All code contributions, architectural decisions, and system behavior must comply with these principles. Amendments to this constitution require explicit documentation of the change, its rationale, and a migration plan for existing functionality.

**Version**: 1.1.0 | **Ratified**: 2026-01-19 | **Last Amended**: 2026-01-19
