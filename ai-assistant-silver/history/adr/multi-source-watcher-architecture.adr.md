# Multi-source Watcher Architecture with Common Base Class

## Context
The Silver-tier Functional AI Assistant needs to monitor multiple external services (Gmail, LinkedIn, etc.) for new information. Each service has different authentication methods, API structures, and data formats, but they share common operational patterns like polling, error handling, and data processing.

## Decision
We chose to implement a multi-source watcher architecture with:

1. **Abstract Base Class** providing common functionality and interface
2. **Service-specific implementations** for each external service
3. **Configurable polling mechanisms** with daemon threads
4. **Standardized data output** converting external data to internal Item format
5. **Consistent error handling** across all watchers
6. **Modular authentication** supporting various OAuth flows

## Status
Accepted

## Rationale
- **Common base class** reduces code duplication and ensures consistent behavior
- **Service-specific implementations** handle unique API requirements
- **Configurable polling** allows for different service constraints and rate limits
- **Standardized output** ensures compatibility with downstream processing
- **Consistent error handling** simplifies debugging and monitoring
- **Modular authentication** supports different service requirements
- **Easy extensibility** for adding new services in the future

## Consequences

### Positive
- Reduced code duplication through shared base functionality
- Consistent behavior across different services
- Easy to add new watchers for additional services
- Standardized data processing pipeline
- Centralized error handling and logging
- Configurable behavior per service

### Negative
- Increased complexity with abstract class hierarchy
- Learning curve for implementing new watchers
- Potential for base class bloat as more features are added
- Dependency on abstract base class for all implementations

## Alternatives Considered
- **Monolithic approach**: Single class handling all services (too complex)
- **Completely separate implementations**: No code sharing (too much duplication)
- **Plugin architecture**: Runtime loading (overengineering for current needs)
- **Microservices approach**: Separate services per source (overkill for current scale)

## Assumptions
- The system will need to support additional external services in the future
- Different services will have varying polling frequency requirements
- Authentication methods will differ between services
- Data normalization to internal format is acceptable
- Daemon threads are appropriate for continuous monitoring