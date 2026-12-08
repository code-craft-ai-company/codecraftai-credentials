"""
    .. module:: nebiusserviceaccountcredential
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Module that contains the :class:`NebiusServiceAccountCredential` which
                   wraps the Nebius venue service-account authentication material.

    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

__author__ = "Myron Walker"
__copyright__ = "Copyright 2025, Code Craft AI LLC"
__credits__ = []


from typing import Any, Dict, List, Optional, Tuple

import os

from ccai.errors.exceptions import ConfigurationError

from ccai.credentials.basecredential import BaseCredential


# Fields of the service-account authorized-key form; all three are given
# together (https://docs.nebius.com/rest-api/authentication.md, "Create a JWT":
# the account ID, the authorized key ID and the private key).
NEBIUS_SERVICE_ACCOUNT_KEY_FIELDS = ("service_account_id", "public_key_id", "private_key")

# Marker every PEM-encoded private key carries ("-----BEGIN PRIVATE KEY-----",
# "-----BEGIN RSA PRIVATE KEY-----", ...).
_PEM_PRIVATE_KEY_MARKER = "PRIVATE KEY-----"


def _is_blank(value: Any) -> bool:
    """
        Indicates whether a credential field value is absent.

        :param value: The field value.

        :returns: ``True`` for ``None`` or an empty string.
    """
    rtnval = value is None or (isinstance(value, str) and len(value) == 0)
    return rtnval


class NebiusServiceAccountCredential(BaseCredential):
    """
        The :class:`NebiusServiceAccountCredential` is a container object that wraps the
        Nebius venue service-account authentication material.  It takes one of two forms.

        A service-account authorized key: the client signs a short-lived RS256 JWT with the
        private key for every token exchange (nebius/api README, "Service Account
        Authentication"; https://docs.nebius.com/rest-api/authentication.md).

        .. code:: yaml
            "identifier": "nebius-svc"
            "category": "hpc-venue"
            "provider": "nebius"
            "service_account_id": "serviceaccount-e00..."
            "public_key_id": "publickey-e00..."
            "private_key": "-----BEGIN PRIVATE KEY-----\\n...\\n-----END PRIVATE KEY-----\\n"

        A static IAM access token, sent as the bearer token as it is (an access token is valid
        for 12 hours; https://docs.nebius.com/rest-api/authentication.md).

        .. code:: yaml
            "identifier": "nebius-svc"
            "category": "hpc-venue"
            "provider": "nebius"
            "token": "ne1...."

    """

    def __init__(self, *, identifier: str, categories: List[str], token: Optional[str] = None,
                 role: Optional[str] = "priv", service_account_id: Optional[str] = None,
                 public_key_id: Optional[str] = None, private_key: Optional[str] = None) -> None:
        """
            Initializes a :class:`NebiusServiceAccountCredential` instance.

            :param identifier: The identifier that is used to reference this credential.  (required)
            :param categories: The categories of authentication that are supported by the credential.
            :param token: A Nebius IAM access token, used as the bearer token as it is.  Required
                          unless the service-account key fields are given.
            :param role: Identifies the role of the credential.
            :param service_account_id: The service account ID (``serviceaccount-...``), the JWT
                                       issuer and subject.
            :param public_key_id: The authorized key ID (``publickey-...``), the JWT ``kid``.
            :param private_key: The PEM-encoded RSA private key of the authorized key.

            :raises: ConfigurationError
        """
        super().__init__(identifier=identifier, categories=categories, role=role)

        if "hpc-venue" not in categories:
            errmsg_lines = [
                "The NebiusServiceAccountCredential should be given credentials of category 'hpc-venue'.",
                "MISSING CATEGORY: hpc-venue",
            ]
            errmsg = os.linesep.join(errmsg_lines)
            raise ConfigurationError(errmsg)

        key_values = {
            "service_account_id": service_account_id,
            "public_key_id": public_key_id,
            "private_key": private_key,
        }
        given_key_fields = [name for name, value in key_values.items() if not _is_blank(value)]

        if len(given_key_fields) > 0:
            missing = [name for name in NEBIUS_SERVICE_ACCOUNT_KEY_FIELDS if name not in given_key_fields]
            if len(missing) > 0:
                errmsg_lines = [
                    "The NebiusServiceAccountCredential service-account key form requires "
                    "'service_account_id', 'public_key_id' and 'private_key' together.",
                    "MISSING: {}".format(", ".join(missing)),
                ]
                errmsg = os.linesep.join(errmsg_lines)
                raise ConfigurationError(errmsg)

            for name in NEBIUS_SERVICE_ACCOUNT_KEY_FIELDS:
                if not isinstance(key_values[name], str):
                    errmsg = "The NebiusServiceAccountCredential '{}' must be a string.".format(name)
                    raise ConfigurationError(errmsg)

            if _PEM_PRIVATE_KEY_MARKER not in private_key:
                raise ConfigurationError(
                    "The NebiusServiceAccountCredential 'private_key' must be a PEM-encoded private key "
                    "('-----BEGIN PRIVATE KEY-----...')."
                )

            if not _is_blank(token):
                raise ConfigurationError(
                    "The NebiusServiceAccountCredential takes either 'token' or the service-account key "
                    "('service_account_id', 'public_key_id', 'private_key'), not both."
                )

        elif token is None or len(token) == 0:
            raise ConfigurationError("The NebiusServiceAccountCredential constructor requires a non-empty 'token' parameter be provided.")

        self._token = token if not _is_blank(token) else None
        self._service_account_id = service_account_id if len(given_key_fields) > 0 else None
        self._public_key_id = public_key_id if len(given_key_fields) > 0 else None
        self._private_key = private_key if len(given_key_fields) > 0 else None
        return

    @property
    def token(self) -> Optional[str]:
        """
            Returns the static Nebius IAM access token.

            :returns: The access-token string, or ``None`` for the service-account key form.
        """
        return self._token

    @property
    def service_account_id(self) -> Optional[str]:
        """
            Returns the service account ID of the service-account key form.

            :returns: The service account ID, or ``None`` for the token form.
        """
        return self._service_account_id

    @property
    def public_key_id(self) -> Optional[str]:
        """
            Returns the authorized key ID of the service-account key form.

            :returns: The authorized key ID, or ``None`` for the token form.
        """
        return self._public_key_id

    @property
    def private_key(self) -> Optional[str]:
        """
            Returns the PEM-encoded private key of the service-account key form.

            :returns: The PEM private key, or ``None`` for the token form.
        """
        return self._private_key

    @property
    def has_service_account_key(self) -> bool:
        """
            Indicates whether this credential is the service-account key form.

            :returns: ``True`` when the service-account key fields are set.
        """
        rtnval = self._private_key is not None
        return rtnval

    @classmethod
    def validate(cls, cred_info: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        """
            Validates the dictionary describing a Nebius service-account credential: either
            'token' or all of 'service_account_id', 'public_key_id' and 'private_key'.
            Messages name fields only, never values.

            :param cred_info: Credential definition dictionary to validate.

            :returns: A tuple of lists containing errors and warnings.
        """

        errors = []
        warnings = []

        given_key_fields = [name for name in NEBIUS_SERVICE_ACCOUNT_KEY_FIELDS
                            if not _is_blank(cred_info.get(name, None))]

        if len(given_key_fields) > 0:
            for name in NEBIUS_SERVICE_ACCOUNT_KEY_FIELDS:
                if name not in given_key_fields:
                    errors.append("missing '{}' in nebius-service-account credential; the service-account "
                                  "key form needs 'service_account_id', 'public_key_id' and "
                                  "'private_key'.".format(name))
                elif not isinstance(cred_info[name], str):
                    errors.append("'{}' must be a string in nebius-service-account credential.".format(name))
            private_key = cred_info.get("private_key", None)
            if isinstance(private_key, str) and len(private_key) > 0 and _PEM_PRIVATE_KEY_MARKER not in private_key:
                errors.append("'private_key' must be a PEM-encoded private key in nebius-service-account credential.")
            if not _is_blank(cred_info.get("token", None)):
                errors.append("nebius-service-account credential takes either 'token' or the service-account "
                              "key fields, not both.")
        elif "token" not in cred_info:
            errors.append("missing 'token' in nebius-service-account credential (or give 'service_account_id', "
                          "'public_key_id' and 'private_key').")

        return errors, warnings

    def as_dict(self) -> Dict[str, Any]:
        """
            Returns a dictionary representation of this credential object.  It round-trips the
            configuration, so it carries the secret fields; use :meth:`as_redacted_dict` for
            display or logging ('token' and 'private_key' are masked there).
        """
        rtnval = super().as_dict()

        if self._private_key is not None:
            rtnval["service_account_id"] = self._service_account_id
            rtnval["public_key_id"] = self._public_key_id
            rtnval["private_key"] = self._private_key
        else:
            rtnval["token"] = self._token

        return rtnval

    def __repr__(self) -> str:
        """
            Returns a debug representation of this credential with the token and the private
            key redacted.

            :returns: A redacted string representation safe for logs.
        """
        if self._private_key is not None:
            rtnval = (
                "NebiusServiceAccountCredential("
                "identifier={!r}, categories={!r}, service_account_id={!r}, "
                "public_key_id={!r}, private_key='***')"
            ).format(self._identifier, self._categories, self._service_account_id,
                     self._public_key_id)
        else:
            rtnval = (
                "NebiusServiceAccountCredential("
                "identifier={!r}, categories={!r}, token='***')"
            ).format(self._identifier, self._categories)

        return rtnval
