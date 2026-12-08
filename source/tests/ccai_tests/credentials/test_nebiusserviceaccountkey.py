"""
    Unit tests for the service-account key form of
    :class:`NebiusServiceAccountCredential` (D80): the service account ID, the
    authorized key ID and the PEM private key the Nebius client signs a JWT with
    (nebius/api README, "Service Account Authentication";
    https://docs.nebius.com/rest-api/authentication.md).
"""

import unittest

from ccai.errors.exceptions import ConfigurationError

from ccai.credentials.basecredential import REDACTED_PLACEHOLDER
from ccai.credentials.credentialmanager import CredentialManager
from ccai.credentials.nebiusserviceaccountcredential import NebiusServiceAccountCredential


IDENTIFIER = "nebius-svc"
CATEGORIES = ["hpc-venue"]
SA_ID = "serviceaccount-e00test"
KEY_ID = "publickey-e00test"
PEM = "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASC-test-only\n-----END PRIVATE KEY-----\n"


def make_key_credential(**overrides) -> NebiusServiceAccountCredential:
    fields = {"identifier": IDENTIFIER, "categories": CATEGORIES, "service_account_id": SA_ID,
              "public_key_id": KEY_ID, "private_key": PEM}
    fields.update(overrides)
    rtnval = NebiusServiceAccountCredential(**fields)
    return rtnval


class TestNebiusServiceAccountKey(unittest.TestCase):

    def test_key_form_constructs(self) -> None:
        cred = make_key_credential()
        self.assertEqual(cred.service_account_id, SA_ID)
        self.assertEqual(cred.public_key_id, KEY_ID)
        self.assertEqual(cred.private_key, PEM)
        self.assertIsNone(cred.token)
        self.assertTrue(cred.has_service_account_key)
        return

    def test_token_form_is_not_a_key(self) -> None:
        cred = NebiusServiceAccountCredential(identifier=IDENTIFIER, categories=CATEGORIES, token="ne1_tok")
        self.assertFalse(cred.has_service_account_key)
        self.assertIsNone(cred.private_key)
        self.assertEqual(cred.token, "ne1_tok")
        return

    def test_partial_key_raises(self) -> None:
        for missing in ("service_account_id", "public_key_id", "private_key"):
            with self.subTest(missing=missing):
                with self.assertRaises(ConfigurationError) as caught:
                    make_key_credential(**{missing: None})
                self.assertIn(missing, str(caught.exception))
                self.assertNotIn("MIIEvQ", str(caught.exception))
        return

    def test_key_and_token_together_raise(self) -> None:
        with self.assertRaises(ConfigurationError):
            make_key_credential(token="ne1_tok")
        return

    def test_non_pem_private_key_raises_without_echoing_it(self) -> None:
        with self.assertRaises(ConfigurationError) as caught:
            make_key_credential(private_key="not-a-pem-secret-value")
        self.assertNotIn("not-a-pem-secret-value", str(caught.exception))
        return

    def test_neither_form_raises(self) -> None:
        with self.assertRaises(ConfigurationError):
            NebiusServiceAccountCredential(identifier=IDENTIFIER, categories=CATEGORIES)
        return

    def test_repr_masks_private_key(self) -> None:
        rendered = repr(make_key_credential())
        self.assertNotIn("MIIEvQ", rendered)
        self.assertNotIn("PRIVATE KEY", rendered)
        self.assertIn("private_key='***'", rendered)
        self.assertIn(SA_ID, rendered)
        return

    def test_redacted_dict_masks_private_key(self) -> None:
        data = make_key_credential().as_redacted_dict()
        self.assertEqual(data["private_key"], REDACTED_PLACEHOLDER)
        self.assertEqual(data["public_key_id"], KEY_ID)
        return

    def test_as_dict_round_trips(self) -> None:
        cred = make_key_credential()
        data = cred.as_dict()
        self.assertNotIn("token", data)
        rebuilt = NebiusServiceAccountCredential(**data)
        self.assertEqual(rebuilt.as_dict(), data)
        return

    def test_validate_accepts_either_form(self) -> None:
        key_info = {"identifier": IDENTIFIER, "categories": CATEGORIES, "service_account_id": SA_ID,
                    "public_key_id": KEY_ID, "private_key": PEM}
        errors, _ = NebiusServiceAccountCredential.validate(key_info)
        self.assertEqual(errors, [])
        errors, _ = NebiusServiceAccountCredential.validate(
            {"identifier": IDENTIFIER, "categories": CATEGORIES, "token": "t"})
        self.assertEqual(errors, [])
        return

    def test_validate_reports_partial_key_and_both_forms(self) -> None:
        errors, _ = NebiusServiceAccountCredential.validate(
            {"identifier": IDENTIFIER, "categories": CATEGORIES, "service_account_id": SA_ID})
        self.assertTrue(any("missing 'public_key_id'" in err for err in errors))
        self.assertTrue(any("missing 'private_key'" in err for err in errors))

        errors, _ = NebiusServiceAccountCredential.validate(
            {"identifier": IDENTIFIER, "categories": CATEGORIES, "service_account_id": SA_ID,
             "public_key_id": KEY_ID, "private_key": "secret-not-pem", "token": "t"})
        self.assertTrue(any("PEM" in err for err in errors))
        self.assertTrue(any("not both" in err for err in errors))
        self.assertFalse(any("secret-not-pem" in err for err in errors))
        return

    def test_manager_loads_key_form(self) -> None:
        cm = CredentialManager()
        cm.load_credentials({"credentials": [
            {"identifier": "neb1", "category": "hpc-venue", "provider": "nebius",
             "service_account_id": SA_ID, "public_key_id": KEY_ID, "private_key": PEM}
        ]})
        cred = cm.credentials["neb1"]
        self.assertIsInstance(cred, NebiusServiceAccountCredential)
        self.assertTrue(cred.has_service_account_key)
        self.assertEqual(cred.public_key_id, KEY_ID)
        return


if __name__ == "__main__":
    unittest.main()
