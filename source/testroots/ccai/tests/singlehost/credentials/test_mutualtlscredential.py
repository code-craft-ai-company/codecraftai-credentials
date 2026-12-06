"""
    Testbase tests for :class:`MutualTlsCredential` and the 'mutual-tls' credential category.

    Kept in parallel with the legacy ``unittest`` module
    ``ccai_tests.credentials.test_mutualtlscredential`` during the Phase 7
    unittest->testbase shift.
"""

import os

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


def _construction_error_text(**overrides) -> str:
    """
        Returns the text of the ConfigurationError raised by the constructor.  The error derives from
        BaseException; it is caught here only so the test can inspect the message.
    """
    try:
        _create_credential(**overrides)
    except ConfigurationError as cerr:
        rtnval = str(cerr)
        return rtnval
    raise AssertionError("the constructor did not raise a ConfigurationError")


def _load_error_text(entry: dict) -> str:
    """
        Returns the text of the ConfigurationError raised when loading a single credential entry.
    """
    try:
        CredentialManager().load_credentials({"credentials": [entry]})
    except ConfigurationError as cerr:
        rtnval = str(cerr)
        return rtnval
    raise AssertionError("load_credentials did not raise a ConfigurationError")


def test_attributes_match_the_tasker_tls_material_names() -> None:
    """
        Verifies the credential exposes the 'certfile', 'keyfile' and 'ca_certs' attributes that
        TaskerTlsMaterial.from_credential reads.
    """
    cred = _create_credential()
    assert (cred.certfile, cred.keyfile, cred.ca_certs) == (CERTFILE, KEYFILE, CA_CERTS)
    return


def test_keypasswd_defaults_to_none() -> None:
    assert _create_credential().keypasswd is None
    return


def test_home_directory_in_a_path_is_expanded() -> None:
    cred = _create_credential(certfile=os.path.join("~", "controller-cert.pem"))
    assert cred.certfile == os.path.join(os.path.expanduser("~"), "controller-cert.pem")
    return


def test_environment_variable_in_a_path_is_expanded() -> None:
    with mock.patch.dict(os.environ, {"CCAI_TEST_TLS_DIR": "/srv/tls"}):
        cred = _create_credential(ca_certs=os.path.join("$CCAI_TEST_TLS_DIR", "ca.pem"))
    assert cred.ca_certs == os.path.join("/srv/tls", "ca.pem")
    return


def test_wrong_category_raises() -> None:
    assert len(_construction_error_text(categories=["ssh"])) > 0
    return


def test_missing_certfile_raises() -> None:
    assert "certfile" in _construction_error_text(certfile=None)
    return


def test_empty_keyfile_raises() -> None:
    assert "keyfile" in _construction_error_text(keyfile="")
    return


def test_non_string_ca_certs_raises() -> None:
    assert "ca_certs" in _construction_error_text(ca_certs=42)
    return


def test_empty_keypasswd_raises() -> None:
    assert "keypasswd" in _construction_error_text(keypasswd="")
    return


def test_constructor_error_omits_the_key_path() -> None:
    assert KEYFILE not in _construction_error_text(keyfile=[KEYFILE])
    return


def test_as_dict_round_trips_through_the_constructor() -> None:
    cred = _create_credential(keypasswd=KEYPASSWD)
    assert MutualTlsCredential(**cred.as_dict()).as_dict() == cred.as_dict()
    return


def test_redacted_dict_masks_the_key_path() -> None:
    assert _create_credential().as_redacted_dict()["keyfile"] != KEYFILE
    return


def test_redacted_dict_masks_the_keypasswd() -> None:
    assert _create_credential(keypasswd=KEYPASSWD).as_redacted_dict()["keypasswd"] != KEYPASSWD
    return


def test_redacted_dict_keeps_the_public_paths() -> None:
    redacted = _create_credential().as_redacted_dict()
    assert (redacted["certfile"], redacted["ca_certs"]) == (CERTFILE, CA_CERTS)
    return


def test_repr_omits_the_key_path_and_keypasswd() -> None:
    text = repr(_create_credential(keypasswd=KEYPASSWD))
    assert KEYFILE not in text
    assert KEYPASSWD not in text
    return


def test_validate_reports_each_missing_path() -> None:
    errors, _ = MutualTlsCredential.validate(_credential_entry(certfile=None, keyfile=None, ca_certs=None))
    for fname in ("certfile", "keyfile", "ca_certs"):
        assert any(f"missing '{fname}'" in err for err in errors), fname
    return


def test_category_loads_a_mutual_tls_credential() -> None:
    cm = CredentialManager()
    cm.load_credentials({"credentials": [_credential_entry()]})
    assert isinstance(cm.lookup_credential(IDENTIFIER), MutualTlsCredential)
    return


def test_loaded_credential_is_found_by_category() -> None:
    cm = CredentialManager()
    cm.load_credentials({"credentials": [_credential_entry()]})
    found = [cred.identifier for cred in cm.get_credentials_by_categories(categories=["mutual-tls"])]
    assert found == [IDENTIFIER]
    return


def test_missing_keyfile_raises_at_load() -> None:
    assert "missing 'keyfile'" in _load_error_text(_credential_entry(keyfile=None))
    return


def test_numeric_keypasswd_raises_at_load() -> None:
    assert "keypasswd" in _load_error_text(_credential_entry(keypasswd=12345678))
    return


def test_load_error_omits_the_key_path_and_keypasswd() -> None:
    text = _load_error_text(_credential_entry(certfile=None, keypasswd=KEYPASSWD))
    assert KEYFILE not in text
    assert KEYPASSWD not in text
    return


def test_mutual_tls_cannot_be_combined_with_other_categories() -> None:
    entry = _credential_entry(category=["mutual-tls", "basic"], username="u", password="p")
    assert len(_load_error_text(entry)) > 0
    return


def test_unknown_field_warning_omits_the_key_path() -> None:
    with mock.patch("ccai.credentials.credentialmanager.logger") as fake_logger:
        CredentialManager().load_credentials({"credentials": [_credential_entry(username="ignored")]})

    logged = " ".join(str(arg) for call in fake_logger.warning.call_args_list for arg in call.args)
    assert "username" in logged
    assert KEYFILE not in logged
    return
