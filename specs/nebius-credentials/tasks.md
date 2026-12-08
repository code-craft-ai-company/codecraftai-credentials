# Implementation Plan — nebius-credentials

- [x] 1. Create `nebiusserviceaccountcredential.py` with `NebiusServiceAccountCredential(BaseCredential)`, keyword-only
      constructor.
- [x] 2. Enforce `hpc-venue` category and non-empty token in `__init__`.
- [x] 3. Expose `token` as a read-only property.
- [x] 4. Implement `validate(cred_info)` classmethod returning
      `(errors, warnings)`.
- [x] 5. Implement `as_dict()` extending the base mapping with `token`.
- [x] 6. Register the class in `wellknown.py` under categories
      `["hpc-venue", "nebius-service-account"]`.
- [x] 7. Add example-based unit tests for construction, category enforcement,
      empty-token rejection, `validate()` behaviour, and `as_dict()` content.
- [x] 8. Add a `hypothesis` property test `test_nebius_token_roundtrip` asserting
      serialise → reconstruct equality over arbitrary valid tokens.
- [x] 9. Cross-link this spec from
      `codecraftai-provisioning/specs/venue-nebius/design.md`.

## D80

- [x] Service-account key form (`service_account_id`, `public_key_id`, `private_key`), additive to the token form.
