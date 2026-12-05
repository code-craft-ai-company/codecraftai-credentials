import unittest

from ccai.errors.exceptions import ConfigurationError

from ccai.credentials.credentialmanager import CredentialManager
from ccai.credentials.basiccredential import BasicCredential
from ccai.credentials.sshcredential import SshCredential


class TestCredentialManager(unittest.TestCase):

    def setUp(self):
        self.cm = CredentialManager()

    def test_multi_category_is_basic_credential(self):
        """
            Verifies that a multi-category credential (including ssh) is instantiated as a
            :class:`BasicCredential` and ignores unsupported key-specific fields.
        """
        creds = {
            "credentials": [
                {
                    "identifier": "test-multi",
                    "categories": ["ssh", "basic"],
                    "username": "user",
                    "password": "password",
                    "keyfile": "/non/existent/file"
                }
            ]
        }

        # This should NOT raise ConfigurationError.
        self.cm.load_credentials(creds)

        # Verify the credential object
        cred = self.cm.lookup_credential("test-multi")
        self.assertIsInstance(cred, BasicCredential)
        self.assertNotIsInstance(cred, SshCredential)

        # Verify it has correct attributes
        self.assertEqual(cred.username, "user")
        self.assertEqual(cred.password, "password")
        self.assertEqual(cred.categories, ["ssh", "basic"])

        # Verify it does NOT have keyfile attribute (BasicCredential doesn't have it)
        self.assertFalse(hasattr(cred, "keyfile"))


FAKE_SECRET = "FAKE-SECRET-not-a-real-password-7d1c"


def _load_error_text(credential_info: dict) -> str:
    """
        Returns the text of the ConfigurationError raised by load_credentials.  The error
        derives from BaseException; it is caught here only so the test can inspect the message.
    """
    try:
        CredentialManager().load_credentials(credential_info, source_uris=["file:///fake/credentials.yaml"])
    except ConfigurationError as cerr:
        rtnval = str(cerr)
        return rtnval
    raise AssertionError("load_credentials did not raise a ConfigurationError")


class TestValidationErrorsDoNotLeakSecrets(unittest.TestCase):
    """
        MYT-211: validation errors name a credential by identifier and key names, never by value.
    """

    def test_unknown_category_error_omits_password(self):
        text = _load_error_text({"credentials": [
            {"identifier": "adm", "category": "basc", "username": "root", "password": FAKE_SECRET}
        ]})
        self.assertIn("adm", text)
        self.assertNotIn(FAKE_SECRET, text)

    def test_missing_identifier_error_omits_password(self):
        text = _load_error_text({"credentials": [
            {"category": "basic", "username": "root", "password": FAKE_SECRET}
        ]})
        self.assertIn("index 0", text)
        self.assertNotIn(FAKE_SECRET, text)

    def test_missing_category_error_omits_password(self):
        text = _load_error_text({"credentials": [
            {"identifier": "adm", "username": "root", "password": FAKE_SECRET}
        ]})
        self.assertNotIn(FAKE_SECRET, text)

    def test_venue_without_provider_error_omits_token(self):
        text = _load_error_text({"credentials": [
            {"identifier": "cloud", "category": "cloud-venue", "token": FAKE_SECRET}
        ]})
        self.assertNotIn(FAKE_SECRET, text)

    def test_unknown_venue_provider_error_omits_token(self):
        text = _load_error_text({"credentials": [
            {"identifier": "cloud", "category": "cloud-venue", "provider": "no-such-provider", "token": FAKE_SECRET}
        ]})
        self.assertNotIn(FAKE_SECRET, text)


class TestScalarCategoriesIsNormalised(unittest.TestCase):
    """
        MYT-336: a scalar 'categories' value is stored as a one-item list.
    """

    def setUp(self):
        self.cm = CredentialManager()
        self.cm.load_credentials({"credentials": [
            {"identifier": "node", "categories": "ssh", "username": "u", "password": FAKE_SECRET}
        ]})

    def test_scalar_categories_is_stored_as_a_list(self):
        self.assertEqual(self.cm.lookup_credential("node").categories, ["ssh"])

    def test_scalar_categories_is_found_by_category_lookup(self):
        found = [cred.identifier for cred in self.cm.get_credentials_by_categories(categories=["ssh"])]
        self.assertEqual(found, ["node"])


class TestMultiCategoryCredential(unittest.TestCase):
    """
        MYT-713: a multi-category credential keeps its declared role and warns about the
        SSH key fields it ignores.
    """

    def setUp(self):
        self.cm = CredentialManager()

    def test_multi_category_credential_keeps_declared_role(self):
        self.cm.load_credentials({"credentials": [
            {"identifier": "node", "categories": ["basic", "ssh"], "username": "u",
             "password": FAKE_SECRET, "role": "user"}
        ]})
        self.assertEqual(self.cm.lookup_credential("node").role, "user")

    def test_multi_category_credential_warns_about_ignored_ssh_key_fields(self):
        with self.assertLogs("ccai.credentials.credentialmanager", level="WARNING") as logs:
            self.cm.load_credentials({"credentials": [
                {"identifier": "node", "categories": ["basic", "ssh"], "username": "u",
                 "password": FAKE_SECRET, "keyfile": "/fake/keyfile", "keypasswd": FAKE_SECRET}
            ]})
        text = "\n".join(logs.output)
        self.assertIn("keyfile", text)
        self.assertIn("keypasswd", text)
        self.assertNotIn(FAKE_SECRET, text)


class TestMalformedDefinitionsRaiseConfigurationError(unittest.TestCase):
    """
        MYT-714: malformed definitions surface as one ConfigurationError, not as a bare
        IndexError or TypeError, and the message carries no secret.
    """

    def test_empty_categories_list(self):
        text = _load_error_text({"credentials": [
            {"identifier": "x", "categories": [], "username": "u", "password": FAKE_SECRET}
        ]})
        self.assertIn("categories", text)
        self.assertNotIn(FAKE_SECRET, text)

    def test_credentials_key_with_no_entries(self):
        text = _load_error_text({"credentials": None})
        self.assertIn("must be a list", text)

    def test_credential_entry_that_is_not_a_mapping(self):
        text = _load_error_text({"credentials": ["adm"]})
        self.assertIn("index 0", text)

    def test_numeric_password(self):
        text = _load_error_text({"credentials": [
            {"identifier": "x", "category": "basic", "username": "u", "password": 12345678}
        ]})
        self.assertIn("'password' field", text)
        self.assertNotIn("12345678", text)


class TestUnknownCredentialFieldsWarn(unittest.TestCase):
    """
        MYT-714: a field the credential class does not accept is ignored with a warning
        that names the field, never its value.
    """

    def setUp(self):
        self.cm = CredentialManager()

    def test_unknown_field_does_not_fail_the_load(self):
        with self.assertLogs("ccai.credentials.credentialmanager", level="WARNING"):
            self.cm.load_credentials({"credentials": [
                {"identifier": "x", "category": "basic", "username": "u", "password": FAKE_SECRET,
                 "description": "lab admin"}
            ]})
        self.assertIsInstance(self.cm.lookup_credential("x"), BasicCredential)

    def test_unknown_field_warning_names_the_field_without_values(self):
        with self.assertLogs("ccai.credentials.credentialmanager", level="WARNING") as logs:
            self.cm.load_credentials({"credentials": [
                {"identifier": "x", "category": "basic", "username": "u", "password": FAKE_SECRET,
                 "secret_note": FAKE_SECRET}
            ]})
        text = "\n".join(logs.output)
        self.assertIn("secret_note", text)
        self.assertNotIn(FAKE_SECRET, text)

    def test_venue_provider_field_is_not_reported_as_unknown(self):
        with self.assertNoLogs("ccai.credentials.credentialmanager", level="WARNING"):
            self.cm.load_credentials({"credentials": [
                {"identifier": "do1", "category": "cloud-venue", "provider": "digitalocean", "token": FAKE_SECRET}
            ]})
