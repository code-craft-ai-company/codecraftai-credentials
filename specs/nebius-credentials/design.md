# Design

## Overview

`NebiusServiceAccountCredential` is a thin `BaseCredential` subclass wrapping the nebius venue's API
authentication material.  The nebius venue provisioner consumes it via the
`hpc-venue` category filter.

See Also:
- `codecraftai-provisioning/specs/venue-nebius/design.md`
- `codecraftai-credentials/source/packages/ccai/credentials/awsaccesskeycredential.py`

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│        codecraftai-provisioning venue-nebius                     │
│   resolves credential by identifier                      │
└────────────────────────────┬─────────────────────────────┘
                             ▼
                    CredentialManager
                             │
                             ▼
        ┌─────────────────────────────────────────┐
        │     NebiusServiceAccountCredential                               │
        │     identifier / categories / token     │
        └─────────────────────────────────────────┘
                             │
                             ▼
                       BaseCredential
```

---

## Data Model

```python
class NebiusServiceAccountCredential(BaseCredential):

    def __init__(
        self,
        *,
        identifier: str,
        categories: List[str],
        token: Optional[str] = None,
        role: Optional[str] = "priv",
        service_account_id: Optional[str] = None,
        public_key_id: Optional[str] = None,
        private_key: Optional[str] = None,
    ) -> None: ...

    @property
    def token(self) -> Optional[str]: ...        # static IAM access token form

    @property
    def service_account_id(self) -> Optional[str]: ...   # key form: JWT iss/sub

    @property
    def public_key_id(self) -> Optional[str]: ...        # key form: JWT kid

    @property
    def private_key(self) -> Optional[str]: ...          # key form: PEM, RS256 signing

    @property
    def has_service_account_key(self) -> bool: ...

    @classmethod
    def validate(cls, cred_info: Dict[str, Any]) -> Tuple[List[str], List[str]]: ...

    def as_dict(self) -> Dict[str, Any]: ...
```

Required category: `"hpc-venue"`.

---

## Module Layout

```
source/packages/ccai/credentials/
├── nebiusserviceaccountcredential.py
└── wellknown.py

source/testroots/testbase/ccai/tests/credentials/
├── test_nebiusserviceaccountcredential.py
└── test_nebius_credentials_properties.py
```

---

## Testing Strategy

Example-based tests cover: successful construction; `ConfigurationError` when
`categories` lacks `"hpc-venue"`; `ConfigurationError` on empty token; `validate()`
missing-field reporting; `as_dict()` completeness.

Property test (`hypothesis`):

- `test_nebius_token_roundtrip` — generates arbitrary non-empty token strings,
  constructs a credential, serialises via `as_dict()`, reconstructs, and asserts
  field-wise equality.
