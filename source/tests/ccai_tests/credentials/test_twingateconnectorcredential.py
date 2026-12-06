import logging
import unittest

from ccai.credentials.credentialmanager import CredentialManager
from ccai.credentials.twingateconnectorcredential import TwingateConnectorCredential
from ccai.errors.exceptions import ConfigurationError


IDENTIFIER = "tg-connector-lab1"
CATEGORIES = ["twingate-connector"]
ACCESS_TOKEN = "FAKE-access-token-not-a-real-secret-9c1d"
REFRESH_TOKEN = "FAKE-refresh-token-not-a-real-secret-3b7e"
NETWORK = "acme"


def _create_credential(**overrides) -> TwingateConnectorCredential:
    """
        Creates a :class:`TwingateConnectorCredential` with the module defaults, replaced by any overrides.
    """
    kwargs = {
        "identifier": IDENTIFIER,
        "categories": CATEGORIES,
        "access_token": ACCESS_TOKEN,
        "refresh_token": REFRESH_TOKEN,
    }
    kwargs.update(overrides)
    rtnval = TwingateConnectorCredential(**kwargs)
    return rtnval


def _credential_entry(**overrides) -> dict:
    """
        Returns a landscape credential entry for a Twingate connector credential with any overrides
        applied.  An override of ``None`` removes the field.
    """
    entry = {
        "identifier": IDENTIFIER,
        "category": "twingate-connector",
        "access_token": ACCESS_TOKEN,
        "refresh_token": REFRESH_TOKEN,
    }
    for key, value in overrides.items():
        if value is None:
            entry.pop(key, None)
        else:
            entry[key] = value
    return entry


def _load_error_text(entry: dict) -> str:
    """
        Returns the text of the ConfigurationError raised when loading a single credential entry.  The
        error derives from BaseException; it is caught here only so the test can inspect the message.
    """
    try:
        CredentialManager().load_credentials({"credentials": [entry]})
    except ConfigurationError as cerr:
        rtnval = str(cerr)
        return rtnval
    raise AssertionError("load_credentials did not raise a ConfigurationError")


class TestTwingateConnectorCredentialConstruction(unittest.TestCase):

    def test_attributes_match_the_connector_settings_names(self):
        """
            Verifies the credential exposes the 'access_token' and 'refresh_token' attributes that
            provisioning's TwingateConnectorSettings takes.
        """
        cred = _create_credential()
        self.assertEqual((cred.access_token, cred.refresh_token), (ACCESS_TOKEN, REFRESH_TOKEN))

    def test_network_defaults_to_none(self):
        cred = _create_credential()
        self.assertIsNone(cred.network)

    def test_network_is_kept(self):
        cred = _create_credential(network=NETWORK)
        self.assertEqual(cred.network, NETWORK)

    def test_wrong_category_raises(self):
        with self.assertRaises(ConfigurationError):
            _create_credential(categories=["twingate-service-account"])

    def test_missing_access_token_raises(self):
        with self.assertRaises(ConfigurationError):
            _create_credential(access_token=None)

    def test_empty_refresh_token_raises(self):
        with self.assertRaises(ConfigurationError):
            _create_credential(refresh_token="")

    def test_non_string_access_token_raises(self):
        with self.assertRaises(ConfigurationError):
            _create_credential(access_token=42)

    def test_empty_network_raises(self):
        with self.assertRaises(ConfigurationError):
            _create_credential(network="")

    def test_network_with_whitespace_raises(self):
        with self.assertRaises(ConfigurationError):
            _create_credential(network="acme corp")

    def test_constructor_error_omits_the_tokens(self):
        try:
            _create_credential(refresh_token=[REFRESH_TOKEN])
        except ConfigurationError as cerr:
            text = str(cerr)
        else:
            raise AssertionError("the constructor did not raise a ConfigurationError")
        self.assertIn("refresh_token", text)
        self.assertNotIn(REFRESH_TOKEN, text)
        self.assertNotIn(ACCESS_TOKEN, text)


class TestTwingateConnectorCredentialRedaction(unittest.TestCase):

    def test_as_dict_contains_all_fields(self):
        cred = _create_credential(network=NETWORK)
        expected = {
            "identifier": IDENTIFIER,
            "categories": CATEGORIES,
            "role": "priv",
            "access_token": ACCESS_TOKEN,
            "refresh_token": REFRESH_TOKEN,
            "network": NETWORK,
        }
        self.assertEqual(cred.as_dict(), expected)

    def test_as_dict_omits_network_when_not_given(self):
        cred = _create_credential()
        self.assertNotIn("network", cred.as_dict())

    def test_as_dict_round_trips_through_the_constructor(self):
        cred = _create_credential(network=NETWORK)
        self.assertEqual(TwingateConnectorCredential(**cred.as_dict()).as_dict(), cred.as_dict())

    def test_redacted_dict_masks_the_access_token(self):
        redacted = _create_credential().as_redacted_dict()
        self.assertNotEqual(redacted["access_token"], ACCESS_TOKEN)

    def test_redacted_dict_masks_the_refresh_token(self):
        redacted = _create_credential().as_redacted_dict()
        self.assertNotEqual(redacted["refresh_token"], REFRESH_TOKEN)

    def test_redacted_dict_keeps_the_network(self):
        redacted = _create_credential(network=NETWORK).as_redacted_dict()
        self.assertEqual(redacted["network"], NETWORK)

    def test_tokens_are_declared_secret_fields(self):
        self.assertEqual(set(TwingateConnectorCredential.SECRET_FIELDS), {"access_token", "refresh_token"})

    def test_repr_omits_the_tokens(self):
        text = repr(_create_credential(network=NETWORK))
        self.assertNotIn(ACCESS_TOKEN, text)
        self.assertNotIn(REFRESH_TOKEN, text)
        self.assertIn(NETWORK, text)

    def test_str_omits_the_tokens(self):
        text = str(_create_credential())
        self.assertNotIn(ACCESS_TOKEN, text)
        self.assertNotIn(REFRESH_TOKEN, text)


class TestTwingateConnectorCredentialValidate(unittest.TestCase):

    def test_complete_entry_has_no_errors(self):
        errors, warnings = TwingateConnectorCredential.validate(_credential_entry(network=NETWORK))
        self.assertEqual((errors, warnings), ([], []))

    def test_each_missing_token_is_reported(self):
        entry = _credential_entry(access_token=None, refresh_token=None)
        errors, _ = TwingateConnectorCredential.validate(entry)
        for fname in ("access_token", "refresh_token"):
            self.assertTrue(any(f"missing '{fname}'" in err for err in errors), fname)

    def test_non_string_token_is_reported(self):
        errors, _ = TwingateConnectorCredential.validate(_credential_entry(refresh_token=["a", "b"]))
        self.assertTrue(any("'refresh_token'" in err for err in errors))

    def test_empty_network_is_reported(self):
        errors, _ = TwingateConnectorCredential.validate(_credential_entry(network=""))
        self.assertTrue(any("'network'" in err for err in errors))


class TestTwingateConnectorCredentialLoading(unittest.TestCase):
    """
        The 'twingate-connector' category declared in the landscape credential configuration.
    """

    def test_category_loads_a_twingate_connector_credential(self):
        cm = CredentialManager()
        cm.load_credentials({"credentials": [_credential_entry()]})
        self.assertIsInstance(cm.lookup_credential(IDENTIFIER), TwingateConnectorCredential)

    def test_loaded_credential_carries_the_tokens_and_network(self):
        cm = CredentialManager()
        cm.load_credentials({"credentials": [_credential_entry(network=NETWORK)]})
        cred = cm.lookup_credential(IDENTIFIER)
        self.assertEqual((cred.access_token, cred.refresh_token, cred.network),
                         (ACCESS_TOKEN, REFRESH_TOKEN, NETWORK))

    def test_loaded_credential_is_found_by_category(self):
        cm = CredentialManager()
        cm.load_credentials({"credentials": [_credential_entry()]})
        found = [cred.identifier for cred in cm.get_credentials_by_categories(categories=["twingate-connector"])]
        self.assertEqual(found, [IDENTIFIER])

    def test_missing_access_token_raises_at_load(self):
        text = _load_error_text(_credential_entry(access_token=None))
        self.assertIn("missing 'access_token'", text)

    def test_missing_refresh_token_raises_at_load(self):
        text = _load_error_text(_credential_entry(refresh_token=None))
        self.assertIn("missing 'refresh_token'", text)

    def test_numeric_refresh_token_raises_at_load(self):
        text = _load_error_text(_credential_entry(refresh_token=12345678))
        self.assertIn("refresh_token", text)

    def test_load_error_omits_the_tokens(self):
        text = _load_error_text(_credential_entry(refresh_token=None, network="bad network"))
        self.assertNotIn(ACCESS_TOKEN, text)
        self.assertNotIn(REFRESH_TOKEN, text)

    def test_twingate_connector_cannot_be_combined_with_other_categories(self):
        entry = _credential_entry(category=["twingate-connector", "basic"], username="u", password="p")
        with self.assertRaises(ConfigurationError):
            CredentialManager().load_credentials({"credentials": [entry]})

    def test_unknown_field_warning_omits_the_tokens(self):
        cm = CredentialManager()
        with self.assertLogs("ccai.credentials.credentialmanager", level=logging.WARNING) as logs:
            cm.load_credentials({"credentials": [_credential_entry(username="ignored")]})
        text = "\n".join(logs.output)
        self.assertIn("username", text)
        self.assertNotIn(ACCESS_TOKEN, text)
        self.assertNotIn(REFRESH_TOKEN, text)


if __name__ == "__main__":
    unittest.main()
