import logging
import os
import unittest

from unittest import mock

from ccai.credentials.credentialmanager import CredentialManager
from ccai.credentials.mutualtlscredential import MutualTlsCredential
from ccai.errors.exceptions import ConfigurationError


IDENTIFIER = "tasker-controller-tls"
CATEGORIES = ["mutual-tls"]
CERTFILE = "/etc/tasker/controller-cert.pem"
KEYFILE = "/etc/tasker/FAKE-controller-key-7e2a.pem"
CA_CERTS = "/etc/tasker/tasker-ca.pem"
KEYPASSWD = "FAKE-keypasswd-not-a-real-secret-41f0"


def _create_credential(**overrides) -> MutualTlsCredential:
    """
        Creates a :class:`MutualTlsCredential` with the module defaults, replaced by any overrides.
    """
    kwargs = {
        "identifier": IDENTIFIER,
        "categories": CATEGORIES,
        "certfile": CERTFILE,
        "keyfile": KEYFILE,
        "ca_certs": CA_CERTS,
    }
    kwargs.update(overrides)
    rtnval = MutualTlsCredential(**kwargs)
    return rtnval


def _credential_entry(**overrides) -> dict:
    """
        Returns a landscape credential entry for a mutual-TLS credential with any overrides applied.
        An override of ``None`` removes the field.
    """
    entry = {
        "identifier": IDENTIFIER,
        "category": "mutual-tls",
        "certfile": CERTFILE,
        "keyfile": KEYFILE,
        "ca_certs": CA_CERTS,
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


class TestMutualTlsCredentialConstruction(unittest.TestCase):

    def test_attributes_match_the_tasker_tls_material_names(self):
        """
            Verifies the credential exposes the 'certfile', 'keyfile' and 'ca_certs' attributes that
            TaskerTlsMaterial.from_credential reads.
        """
        cred = _create_credential()
        self.assertEqual((cred.certfile, cred.keyfile, cred.ca_certs), (CERTFILE, KEYFILE, CA_CERTS))

    def test_keypasswd_defaults_to_none(self):
        cred = _create_credential()
        self.assertIsNone(cred.keypasswd)

    def test_keypasswd_is_kept(self):
        cred = _create_credential(keypasswd=KEYPASSWD)
        self.assertEqual(cred.keypasswd, KEYPASSWD)

    def test_home_directory_in_a_path_is_expanded(self):
        cred = _create_credential(certfile=os.path.join("~", "controller-cert.pem"))
        self.assertEqual(cred.certfile, os.path.join(os.path.expanduser("~"), "controller-cert.pem"))

    def test_environment_variable_in_a_path_is_expanded(self):
        with mock.patch.dict(os.environ, {"CCAI_TEST_TLS_DIR": "/srv/tls"}):
            cred = _create_credential(ca_certs=os.path.join("$CCAI_TEST_TLS_DIR", "ca.pem"))
        self.assertEqual(cred.ca_certs, os.path.join("/srv/tls", "ca.pem"))

    def test_wrong_category_raises(self):
        with self.assertRaises(ConfigurationError):
            _create_credential(categories=["ssh"])

    def test_missing_certfile_raises(self):
        with self.assertRaises(ConfigurationError):
            _create_credential(certfile=None)

    def test_empty_keyfile_raises(self):
        with self.assertRaises(ConfigurationError):
            _create_credential(keyfile="")

    def test_non_string_ca_certs_raises(self):
        with self.assertRaises(ConfigurationError):
            _create_credential(ca_certs=42)

    def test_empty_keypasswd_raises(self):
        with self.assertRaises(ConfigurationError):
            _create_credential(keypasswd="")

    def test_constructor_error_omits_the_key_path(self):
        try:
            _create_credential(keyfile=[KEYFILE])
        except ConfigurationError as cerr:
            text = str(cerr)
        else:
            raise AssertionError("the constructor did not raise a ConfigurationError")
        self.assertIn("keyfile", text)
        self.assertNotIn(KEYFILE, text)


class TestMutualTlsCredentialRedaction(unittest.TestCase):

    def test_as_dict_contains_all_fields(self):
        cred = _create_credential(keypasswd=KEYPASSWD)
        expected = {
            "identifier": IDENTIFIER,
            "categories": CATEGORIES,
            "role": "priv",
            "certfile": CERTFILE,
            "keyfile": KEYFILE,
            "ca_certs": CA_CERTS,
            "keypasswd": KEYPASSWD,
        }
        self.assertEqual(cred.as_dict(), expected)

    def test_as_dict_omits_keypasswd_when_not_given(self):
        cred = _create_credential()
        self.assertNotIn("keypasswd", cred.as_dict())

    def test_as_dict_round_trips_through_the_constructor(self):
        cred = _create_credential(keypasswd=KEYPASSWD)
        self.assertEqual(MutualTlsCredential(**cred.as_dict()).as_dict(), cred.as_dict())

    def test_redacted_dict_masks_the_key_path(self):
        redacted = _create_credential().as_redacted_dict()
        self.assertNotEqual(redacted["keyfile"], KEYFILE)

    def test_redacted_dict_masks_the_keypasswd(self):
        redacted = _create_credential(keypasswd=KEYPASSWD).as_redacted_dict()
        self.assertNotEqual(redacted["keypasswd"], KEYPASSWD)

    def test_redacted_dict_keeps_the_public_paths(self):
        redacted = _create_credential().as_redacted_dict()
        self.assertEqual((redacted["certfile"], redacted["ca_certs"]), (CERTFILE, CA_CERTS))

    def test_repr_omits_the_key_path_and_keypasswd(self):
        text = repr(_create_credential(keypasswd=KEYPASSWD))
        self.assertNotIn(KEYFILE, text)
        self.assertNotIn(KEYPASSWD, text)

    def test_str_omits_the_key_path(self):
        self.assertNotIn(KEYFILE, str(_create_credential()))


class TestMutualTlsCredentialValidate(unittest.TestCase):

    def test_complete_entry_has_no_errors(self):
        errors, warnings = MutualTlsCredential.validate(_credential_entry(keypasswd=KEYPASSWD))
        self.assertEqual((errors, warnings), ([], []))

    def test_each_missing_path_is_reported(self):
        entry = _credential_entry(certfile=None, keyfile=None, ca_certs=None)
        errors, _ = MutualTlsCredential.validate(entry)
        for fname in ("certfile", "keyfile", "ca_certs"):
            self.assertTrue(any(f"missing '{fname}'" in err for err in errors), fname)

    def test_non_string_path_is_reported(self):
        errors, _ = MutualTlsCredential.validate(_credential_entry(keyfile=["a", "b"]))
        self.assertTrue(any("'keyfile'" in err for err in errors))

    def test_empty_keypasswd_is_reported(self):
        errors, _ = MutualTlsCredential.validate(_credential_entry(keypasswd=""))
        self.assertTrue(any("'keypasswd'" in err for err in errors))


class TestMutualTlsCredentialLoading(unittest.TestCase):
    """
        The 'mutual-tls' category declared in the landscape credential configuration.
    """

    def test_category_loads_a_mutual_tls_credential(self):
        cm = CredentialManager()
        cm.load_credentials({"credentials": [_credential_entry()]})
        self.assertIsInstance(cm.lookup_credential(IDENTIFIER), MutualTlsCredential)

    def test_loaded_credential_carries_the_paths(self):
        cm = CredentialManager()
        cm.load_credentials({"credentials": [_credential_entry()]})
        cred = cm.lookup_credential(IDENTIFIER)
        self.assertEqual((cred.certfile, cred.keyfile, cred.ca_certs), (CERTFILE, KEYFILE, CA_CERTS))

    def test_loaded_credential_is_found_by_category(self):
        cm = CredentialManager()
        cm.load_credentials({"credentials": [_credential_entry()]})
        found = [cred.identifier for cred in cm.get_credentials_by_categories(categories=["mutual-tls"])]
        self.assertEqual(found, [IDENTIFIER])

    def test_missing_keyfile_raises_at_load(self):
        text = _load_error_text(_credential_entry(keyfile=None))
        self.assertIn("missing 'keyfile'", text)

    def test_missing_ca_certs_raises_at_load(self):
        text = _load_error_text(_credential_entry(ca_certs=None))
        self.assertIn("missing 'ca_certs'", text)

    def test_numeric_keypasswd_raises_at_load(self):
        text = _load_error_text(_credential_entry(keypasswd=12345678))
        self.assertIn("keypasswd", text)

    def test_load_error_omits_the_key_path_and_keypasswd(self):
        text = _load_error_text(_credential_entry(certfile=None, keypasswd=KEYPASSWD))
        self.assertNotIn(KEYFILE, text)
        self.assertNotIn(KEYPASSWD, text)

    def test_mutual_tls_cannot_be_combined_with_other_categories(self):
        entry = _credential_entry(category=["mutual-tls", "basic"], username="u", password="p")
        with self.assertRaises(ConfigurationError):
            CredentialManager().load_credentials({"credentials": [entry]})

    def test_unknown_field_warning_omits_the_key_path(self):
        cm = CredentialManager()
        with self.assertLogs("ccai.credentials.credentialmanager", level=logging.WARNING) as logs:
            cm.load_credentials({"credentials": [_credential_entry(username="ignored")]})
        text = "\n".join(logs.output)
        self.assertIn("username", text)
        self.assertNotIn(KEYFILE, text)


if __name__ == "__main__":
    unittest.main()
