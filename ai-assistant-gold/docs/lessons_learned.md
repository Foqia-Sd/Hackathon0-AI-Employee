# Lessons Learned — Gold-tier AI Assistant

> **Project**: AI Assistant Hackathon — Gold Tier  
> **Date**: 2026-02-18

---

## What Worked Well

### 1. Vault-First Architecture
Using the filesystem (Obsidian vault) as the central data store was the right call. It provides:
- **Transparency**: Every item, plan, and decision is a readable file
- **Debuggability**: You can inspect the full state of the system at any time
- **Portability**: No database setup required — just a folder
- **Human-in-the-loop**: Humans can read and edit vault files directly

**Lesson**: For AI systems that need to be auditable and explainable, file-based state is far more practical than a database for early-stage projects.

### 2. Mock Mode as a First-Class Feature
Building mock mode into every connector from the start (not as an afterthought) meant:
- The system is fully demonstrable without any real API credentials
- Development and testing don't require live services
- Demos never fail due to API rate limits or credential issues

**Lesson**: Always build mock mode first. Real API integration is a configuration concern, not an architectural one.

### 3. Agent Skills Pattern
Separating AI capabilities into discrete `Skill` classes (one per file) made the codebase:
- Easy to test in isolation
- Easy to compose (skills call other skills)
- Easy to document (each skill has a corresponding `.claude/skills/SKILL.md`)

**Lesson**: The Agent Skills pattern is a natural fit for AI assistant projects. It mirrors how humans think about capabilities.

### 4. Error Recovery as a Wrapper
Implementing `ErrorRecoverySkill` as a wrapper (not baked into each skill) kept individual skills clean while providing system-wide resilience. The exponential backoff pattern prevented API rate limit cascades.

**Lesson**: Cross-cutting concerns like error handling, logging, and retry logic belong in wrapper classes, not in business logic.

---

## What Was Harder Than Expected

### 1. Social Media API Complexity
Each social media platform has a completely different authentication model:
- **Facebook/Instagram**: Requires a Facebook Business account, a linked Instagram Professional account, and a Page Access Token with specific scopes
- **Twitter/X**: Requires OAuth 1.0a for write operations (tweets) but Bearer token for reads — two different auth flows
- **LinkedIn**: Has strict rate limits and requires company page admin access for posting

**Lesson**: Budget significant time for social media API setup. The APIs themselves are straightforward, but the credential setup is complex and platform-specific.

### 2. Odoo JSON-RPC Authentication
Odoo's JSON-RPC API requires a two-step authentication (session authenticate → get UID → use UID for all subsequent calls). The session cookie handling is non-trivial without a dedicated library.

**Lesson**: For Odoo integration, consider using the `odoorpc` Python library in production rather than raw JSON-RPC calls.

### 3. Ralph Wiggum Loop Planning
The hardest part of the autonomous loop was the planning phase — decomposing a natural language goal into concrete, executable steps. The current implementation uses keyword matching, which works for known patterns but fails for novel goals.

**Lesson**: For production use, the planning phase should call an LLM (e.g., Claude) to decompose goals dynamically. The current keyword-based planner is a placeholder.

---

## What Would Be Done Differently

### 1. Use a Proper Task Queue
The current scheduler uses in-memory state and file-based persistence. For production, a proper task queue (Celery + Redis, or even SQLite with APScheduler) would provide:
- Better reliability across restarts
- Distributed execution
- Built-in retry semantics

### 2. Structured Logging from Day One
The audit logger was added as a separate component. In retrospect, it should have been the first thing built — every skill should log to the audit trail automatically, not optionally.

### 3. Configuration Management
Credentials are currently scattered across multiple JSON files in `config/`. A unified configuration system (e.g., using `pydantic-settings` with `.env` files) would be cleaner and more secure.

### 4. Type Safety Throughout
The codebase uses `Dict[str, Any]` in many places where typed dataclasses or Pydantic models would provide better safety and IDE support. This became a source of subtle bugs during development.

---

## Key Design Decisions

### ADR-001: File-based vault over database
**Decision**: Use Obsidian-compatible Markdown files as the primary data store.  
**Rationale**: Transparency, debuggability, and human-in-the-loop compatibility.  
**Trade-off**: Performance at scale (thousands of items) would require migration to a database.

### ADR-002: Mock mode in every connector
**Decision**: Every MCP connector supports mock mode via a config flag.  
**Rationale**: Enables development and demos without live credentials.  
**Trade-off**: Mock data may not reflect real API edge cases.

### ADR-003: Polling over webhooks
**Decision**: Watchers use polling rather than webhooks.  
**Rationale**: Simpler setup — no public URL required, no webhook registration.  
**Trade-off**: Higher API usage, potential for missed events between polls.

### ADR-004: Human approval for all external actions
**Decision**: Any action that modifies external state (posting, invoicing) requires an approval file.  
**Rationale**: Safety — prevents the AI from taking unintended real-world actions.  
**Trade-off**: Slower execution; requires human availability.

### ADR-005: Ralph Wiggum loop with keyword-based planning
**Decision**: Use keyword matching for goal decomposition in the autonomous loop.  
**Rationale**: Avoids LLM dependency for the core loop; works for known patterns.  
**Trade-off**: Cannot handle novel goals; requires LLM integration for production use.

---

## Performance Observations

- **Vault read/write**: Fast for <1000 files; degrades above 10,000 files
- **Watcher polling**: 5-minute intervals are sufficient for social media; Gmail benefits from push notifications
- **Audit log**: JSONL append is fast; loading all entries at startup is O(n) — consider indexing for large logs
- **Ralph Wiggum loop**: 10 iterations complete in <5 seconds for mock mode; real API calls add 1-3s per step

---

## Future Enhancements

1. **LLM-powered planning**: Replace keyword matching in `ralph_wiggum_loop.py` with Claude API calls
2. **Webhook support**: Add webhook receivers for real-time event processing
3. **Web dashboard**: Build a simple Flask/FastAPI UI for vault visualization
4. **Multi-agent coordination**: Allow multiple Ralph Wiggum loops to run in parallel
5. **Vector search**: Add embeddings to vault items for semantic search
6. **Slack/Teams integration**: Add notification connectors for team alerts
