"""
    Testbase tests for :class:`TwingateConnectorCredential` and the 'twingate-connector' credential category.

    Kept in parallel with the legacy ``unittest`` module
    ``ccai_tests.credentials.test_twingateconnectorcredential`` during the Phase 7
    unittest->testbase shift.
"""

from unittest import mock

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


def test_attributes_match_the_connector_settings_names() -> None:
    """
        Verifies the credential exposes the 'access_token' and 'refresh_token' attributes that
        provisioning's TwingateConnectorSettings takes.
    """
    cred = _create_credential()
    assert (cred.access_token, cred.refresh_token) == (ACCESS_TOKEN, REFRESH_TOKEN)
    return


def test_network_defaults_to_none() -> None:
    assert _create_credential().network is None
    return


def test_network_is_kept() -> None:
    assert _create_credential(network=NETWORK).network == NETWORK
    return


def test_wrong_category_raises() -> None:
    assert len(_construction_error_text(categories=["twingate-service-account"])) > 0
    return


def test_missing_access_token_raises() -> None:
    assert "access_token" in _construction_error_text(access_token=None)
    return


def test_empty_refresh_token_raises() -> None:
    assert "refresh_token" in _construction_error_text(refresh_token="")
    return


def test_non_string_access_token_raises() -> None:
    assert "access_token" in _construction_error_text(access_token=42)
    return


def test_network_with_whitespace_raises() -> None:
    assert "network" in _construction_error_text(network="acme corp")
    return


def test_constructor_error_omits_the_tokens() -> None:
    text = _construction_error_text(refresh_token=[REFRESH_TOKEN])
    assert REFRESH_TOKEN not in text
    assert ACCESS_TOKEN not in text
    return


def test_as_dict_round_trips_through_the_constructor() -> None:
    cred = _create_credential(network=NETWORK)
    assert TwingateConnectorCredential(**cred.as_dict()).as_dict() == cred.as_dict()
    return


def test_redacted_dict_masks_the_access_token() -> None:
    assert _create_credential().as_redacted_dict()["access_token"] != ACCESS_TOKEN
    return


def test_redacted_dict_masks_the_refresh_token() -> None:
    assert _create_credential().as_redacted_dict()["refresh_token"] != REFRESH_TOKEN
    return


def test_redacted_dict_keeps_the_network() -> None:
    assert _create_credential(network=NETWORK).as_redacted_dict()["network"] == NETWORK
    return


def test_repr_omits_the_tokens() -> None:
    text = repr(_create_credential(network=NETWORK))
    assert ACCESS_TOKEN not in text
    assert REFRESH_TOKEN not in text
    return


def test_str_omits_the_tokens() -> None:
    text = str(_create_credential())
    assert ACCESS_TOKEN not in text
    assert REFRESH_TOKEN not in text
    return


def test_validate_reports_each_missing_token() -> None:
    errors, _ = TwingateConnectorCredential.validate(_credential_entry(access_token=None, refresh_token=None))
    for fname in ("access_token", "refresh_token"):
        assert any(f"missing '{fname}'" in err for err in errors), fname
    return


def test_category_loads_a_twingate_connector_credential() -> None:
    cm = CredentialManager()
    cm.load_credentials({"credentials": [_credential_entry()]})
    assert isinstance(cm.lookup_credential(IDENTIFIER), TwingateConnectorCredential)
    return


def test_loaded_credential_is_found_by_category() -> None:
    cm = CredentialManager()
    cm.load_credentials({"credentials": [_credential_entry()]})
    found = [cred.identifier for cred in cm.get_credentials_by_categories(categories=["twingate-connector"])]
    assert found == [IDENTIFIER]
    return


def test_missing_refresh_token_raises_at_load() -> None:
    assert "missing 'refresh_token'" in _load_error_text(_credential_entry(refresh_token=None))
    return


def test_numeric_refresh_token_raises_at_load() -> None:
    assert "refresh_token" in _load_error_text(_credential_entry(refresh_token=12345678))
    return


def test_load_error_omits_the_tokens() -> None:
    text = _load_error_text(_credential_entry(refresh_token=None, network="bad network"))
    assert ACCESS_TOKEN not in text
    assert REFRESH_TOKEN not in text
    return


def test_twingate_connector_cannot_be_combined_with_other_categories() -> None:
    entry = _credential_entry(category=["twingate-connector", "basic"], username="u", password="p")
    assert len(_load_error_text(entry)) > 0
    return


def test_unknown_field_warning_omits_the_tokens() -> None:
    with mock.patch("ccai.credentials.credentialmanager.logger") as fake_logger:
        CredentialManager().load_credentials({"credentials": [_credential_entry(username="ignored")]})

    logged = " ".join(str(arg) for call in fake_logger.warning.call_args_list for arg in call.args)
    assert "username" in logged
    assert ACCESS_TOKEN not in logged
    assert REFRESH_TOKEN not in logged
    return
