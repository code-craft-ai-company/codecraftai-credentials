# Requirements

## Introduction

The `nebius-credentials` feature adds a `NebiusServiceAccountCredential` class to `codecraftai-credentials`.
The class wraps the authentication material used by the nebius venue provisioner
(`venues/nebius/`) against the Nebius REST API.

It inherits from `BaseCredential` and follows the patterns in
`awsaccesskeycredential.py`.

See Also:
[`venue-nebius`](../../../codecraftai-provisioning/specs/venue-nebius/requirements.md).

---

## Requirements

### Requirement 1: NebiusServiceAccountCredential Construction

**User Story:** As a provisioning author, I want a typed nebius credential so that
API tokens are never passed around as raw strings.

#### Acceptance Criteria

1. WHEN a caller constructs `NebiusServiceAccountCredential` with `identifier`, `categories`, and the token
   field THE SYSTEM SHALL initialise the instance with a read-only property
   exposing that token.
2. THE SYSTEM SHALL require all parameters to be passed by name.
3. IF `categories` does not contain `"hpc-venue"` THEN THE SYSTEM SHALL raise
   `ConfigurationError`.
4. IF the token is the empty string THEN THE SYSTEM SHALL raise
   `ConfigurationError`.

---

### Requirement 2: Validation Surface

#### Acceptance Criteria

1. WHEN `validate(cred_info)` is called with a dict missing the token field THE
   SYSTEM SHALL return an `errors` list naming the missing field.
2. WHEN the input is complete THE SYSTEM SHALL return two empty lists.

---

### Requirement 3: Round-Trip Serialisation

#### Acceptance Criteria

1. WHILE the credential carries any valid field combination THE SYSTEM SHALL ensure
   reconstructing an instance from `as_dict()` yields a value-equal credential.
2. THE SYSTEM SHALL verify this via a `hypothesis` property test.

---

### Requirement 5: Service-Account Key Form (D80)

**User Story:** As a provisioning author, I want to configure a Nebius service-account
authorized key so that the client can sign a fresh JWT for every token exchange
(nebius/api README, "Service Account Authentication";
https://docs.nebius.com/rest-api/authentication.md).

#### Acceptance Criteria

1. THE SYSTEM SHALL accept optional `service_account_id`, `public_key_id` and
   `private_key` (PEM) parameters; IF any is given THEN all three SHALL be given, or
   THE SYSTEM SHALL raise `ConfigurationError`.
2. IF the key form is given together with `token` THEN THE SYSTEM SHALL raise
   `ConfigurationError`.
3. A credential with only `token` SHALL keep working; the token is a static IAM access
   token used as the bearer token.
4. `validate(cred_info)` SHALL accept either `token` or the three key fields, and SHALL
   name fields only, never values.
5. THE SYSTEM SHALL mask `private_key` in `repr`; `as_dict()` SHALL carry it so the
   configuration round-trips, and `as_redacted_dict()` SHALL mask it.

---

### Requirement 4: Category Registration

#### Acceptance Criteria

1. THE SYSTEM SHALL register `NebiusServiceAccountCredential` in `wellknown.py` under categories
   `["hpc-venue", "nebius-service-account"]`.
