# Unit Tests

Unit tests cover configuration, logging, readiness, domain contracts, and isolated application and
infrastructure behavior without external services. Domain tests mirror `stockk.domain`; RSS tests
use synthetic XML and a mock transport. Live checks are separately marked and excluded by default.
