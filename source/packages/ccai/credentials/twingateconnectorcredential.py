"""
    .. module:: twingateconnectorcredential
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Module that contains the :class:`TwingateConnectorCredential` which holds the
                   access and refresh tokens a Twingate connector uses to join its remote network.

    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

__author__ = "Myron Walker"
__copyright__ = "Copyright 2026, Code Craft AI LLC"
__credits__ = []


from typing import Any, Dict, List, Optional, Tuple

from ccai.errors.exceptions import ConfigurationError

from ccai.credentials.basecredential import BaseCredential


TWINGATE_CONNECTOR_CATEGORY = "twingate-connector"

# The token fields every Twingate connector credential must declare.
TWINGATE_CONNECTOR_TOKEN_FIELDS = ("access_token", "refresh_token")


def _has_whitespace(value: str) -> bool:
    """
        Indicates whether a string contains any whitespace character.

        :param value: The string to test.

        :returns: ``True`` if the string contains whitespace.
    """
    rtnval = False
    for ch in value:
        if ch.isspace():
            rtnval = True
            break
    return rtnval


class TwingateConnectorCredential(BaseCredential):
    """
        The :class:`TwingateConnectorCredential` is a container object for the tokens a Twingate
        connector reads from its configuration (``TWINGATE_ACCESS_TOKEN`` and ``TWINGATE_REFRESH_TOKEN``
        in ``/etc/twingate/connector.conf``).  Connector tokens are generated in the Twingate admin
        console for one connector and are supplied by the operator; they are not minted at run time.

        The optional ``network`` is the Twingate remote network name (``<network>.twingate.com``).  It is
        not secret and may also come from the VPN join specification.

        Both tokens are treated as secret: they are masked in :meth:`as_redacted_dict` and ``repr`` and
        never appear in an error message.

        .. code:: yaml
            "identifier": "tg-connector-lab1"
            "category": "twingate-connector"
            "access_token": "eyJhbGciOi..."
            "refresh_token": "Xm9vYmFy..."
            "network": "acme"     # optional
    """

    # Both token fields are also matched by the sensitive field-name heuristic ('token'); they are
    # declared here so the masking does not depend on the heuristic.
    SECRET_FIELDS = TWINGATE_CONNECTOR_TOKEN_FIELDS

    def __init__(self, *, identifier: str, categories: List[str], access_token: str, refresh_token: str,
                 network: Optional[str] = None, role: Optional[str] = "priv"):
        """
            Initializes a :class:`TwingateConnectorCredential` instance.

            :param identifier: The identifier that is used to reference this credential.  (required)
            :param categories: The categories of authentication that are supported by the credential.
            :param access_token: The connector access token.
            :param refresh_token: The connector refresh token.
            :param network: The Twingate remote network name (no whitespace), if known.
            :param role: Identifies the role of the credential.

            :raises ConfigurationError: When the category is not 'twingate-connector', a token is missing,
                                        empty or not a string, or 'network' is given but is empty, not a
                                        string or contains whitespace.
        """
        super().__init__(identifier=identifier, categories=categories, role=role)

        if TWINGATE_CONNECTOR_CATEGORY not in categories:
            errmsg = (f"The TwingateConnectorCredential should only be given credentials of category "
                      f"'{TWINGATE_CONNECTOR_CATEGORY}'.")
            raise ConfigurationError(errmsg)

        token_values = {"access_token": access_token, "refresh_token": refresh_token}
        for fname, fvalue in token_values.items():
            # Only the field name goes into the message; the token is secret.
            if not isinstance(fvalue, str) or len(fvalue) == 0:
                errmsg = (f"The TwingateConnectorCredential constructor requires a non-empty '{fname}' string "
                          f"(credential '{identifier}').")
                raise ConfigurationError(errmsg)

        if network is not None and (not isinstance(network, str) or len(network) == 0 or _has_whitespace(network)):
            errmsg = (f"The TwingateConnectorCredential 'network' must be a non-empty string with no whitespace "
                      f"when it is given (credential '{identifier}').")
            raise ConfigurationError(errmsg)

        self._access_token = access_token
        self._refresh_token = refresh_token
        self._network = network
        return

    @property
    def access_token(self) -> str:
        """
            Returns the connector access token.  Treat the value as secret: do not log it.

            :returns: The access token.
        """
        return self._access_token

    @property
    def network(self) -> Optional[str]:
        """
            Returns the Twingate remote network name.

            :returns: The network name or ``None`` when the credential does not declare one.
        """
        return self._network

    @property
    def refresh_token(self) -> str:
        """
            Returns the connector refresh token.  Treat the value as secret: do not log it.

            :returns: The refresh token.
        """
        return self._refresh_token

    @classmethod
    def validate(cls, cred_info: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        """
            Validates the dictionary describing a Twingate connector credential.  The messages name
            fields only, never their values.

            :param cred_info: Credential definition dictionary to validate.

            :returns: A tuple of lists containing errors and warnings.
        """

        errors = []
        warnings = []

        for fname in TWINGATE_CONNECTOR_TOKEN_FIELDS:
            if fname not in cred_info:
                errors.append(f"missing '{fname}' in {TWINGATE_CONNECTOR_CATEGORY} credential.")
            else:
                fvalue = cred_info[fname]
                if not isinstance(fvalue, str) or len(fvalue) == 0:
                    errors.append(f"'{fname}' in {TWINGATE_CONNECTOR_CATEGORY} credential must be a non-empty string.")

        if "network" in cred_info:
            network = cred_info["network"]
            if not isinstance(network, str) or len(network) == 0 or _has_whitespace(network):
                errors.append(f"'network' in {TWINGATE_CONNECTOR_CATEGORY} credential must be a non-empty string "
                              f"with no whitespace when given.")

        return errors, warnings

    def as_dict(self) -> Dict[str, Any]:
        """
            Returns a dictionary representation of this credential object.

            .. warning::
                The returned dictionary includes both tokens.  Use :meth:`as_redacted_dict` for display
                or logging.
        """
        rtnval = super().as_dict()

        rtnval["access_token"] = self._access_token
        rtnval["refresh_token"] = self._refresh_token

        if self._network is not None:
            rtnval["network"] = self._network

        return rtnval
