"""
    .. module:: mutualtlscredential
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Module that contains the :class:`MutualTlsCredential` which holds the file paths of
                   the certificate, private key and CA bundle used for a mutual-TLS connection.

    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

__author__ = "Myron Walker"
__copyright__ = "Copyright 2025, Code Craft AI LLC"
__credits__ = []


from typing import Any, Dict, List, Optional, Tuple

import os

from ccai.errors.exceptions import ConfigurationError

from ccai.credentials.basecredential import BaseCredential


MUTUAL_TLS_CATEGORY = "mutual-tls"

# The file path fields every mutual-TLS credential must declare.
MUTUAL_TLS_PATH_FIELDS = ("certfile", "keyfile", "ca_certs")


def expand_credential_path(path: str) -> str:
    """
        Expands a leading '~' and any environment variable references in a credential file path.
        The path is not made absolute, so a relative path keeps resolving against the working
        directory of the code that opens the file.

        :param path: The path as declared in the credential configuration.

        :returns: The expanded path.
    """
    rtnval = os.path.expandvars(os.path.expanduser(path))
    return rtnval


class MutualTlsCredential(BaseCredential):
    """
        The :class:`MutualTlsCredential` is a container object for the material used to open or accept a
        mutual-TLS connection: this end's PEM certificate (``certfile``), its PEM private key (``keyfile``)
        and the PEM CA bundle used to verify the other end (``ca_certs``).  The credential holds file
        paths; the files themselves are supplied by the operator and are not read at load time.

        The ``keyfile`` path and the optional ``keypasswd`` are treated as secret: they are masked in
        :meth:`as_redacted_dict` and ``repr`` and never appear in an error message.

        .. code:: yaml
            "identifier": "tasker-controller-tls"
            "category": "mutual-tls"
            "certfile": "~/.tasker/controller-cert.pem"
            "keyfile": "~/.tasker/controller-key.pem"
            "ca_certs": "~/.tasker/tasker-ca.pem"
            "keypasswd": "@@&_@@&_LetMeComeIn"     # optional, only for an encrypted private key
    """

    # The private key path is not matched by the sensitive field-name heuristic; 'keypasswd'
    # is already caught by it ('passwd').
    SECRET_FIELDS = ("keyfile",)

    def __init__(self, *, identifier: str, categories: List[str], certfile: str, keyfile: str, ca_certs: str,
                 keypasswd: Optional[str] = None, role: Optional[str] = "priv"):
        """
            Initializes a :class:`MutualTlsCredential` instance.  A leading '~' and environment variable
            references in the three paths are expanded.

            :param identifier: The identifier that is used to reference this credential.  (required)
            :param categories: The categories of authentication that are supported by the credential.
            :param certfile: The path of this end's PEM certificate (or certificate chain).
            :param keyfile: The path of this end's PEM private key.
            :param ca_certs: The path of the PEM CA bundle used to verify the certificate of the other end.
            :param keypasswd: The password that decrypts the private key, if the key is encrypted.
            :param role: Identifies the role of the credential.

            :raises ConfigurationError: When the category is not 'mutual-tls', or a path is missing, empty
                                        or not a string, or 'keypasswd' is given but is empty or not a string.
        """
        super().__init__(identifier=identifier, categories=categories, role=role)

        if MUTUAL_TLS_CATEGORY not in categories:
            errmsg = f"The MutualTlsCredential should only be given credentials of category '{MUTUAL_TLS_CATEGORY}'."
            raise ConfigurationError(errmsg)

        path_values = {"certfile": certfile, "keyfile": keyfile, "ca_certs": ca_certs}
        for fname, fvalue in path_values.items():
            # Only the field name goes into the message; the key path is secret.
            if not isinstance(fvalue, str) or len(fvalue) == 0:
                errmsg = (f"The MutualTlsCredential constructor requires a non-empty '{fname}' path string "
                          f"(credential '{identifier}').")
                raise ConfigurationError(errmsg)

        if keypasswd is not None and (not isinstance(keypasswd, str) or len(keypasswd) == 0):
            errmsg = (f"The MutualTlsCredential 'keypasswd' must be a non-empty string when it is given "
                      f"(credential '{identifier}').")
            raise ConfigurationError(errmsg)

        self._certfile = expand_credential_path(certfile)
        self._keyfile = expand_credential_path(keyfile)
        self._ca_certs = expand_credential_path(ca_certs)
        self._keypasswd = keypasswd
        return

    @property
    def ca_certs(self) -> str:
        """
            Returns the path of the PEM CA bundle used to verify the certificate of the other end.

            :returns: The CA bundle path.
        """
        return self._ca_certs

    @property
    def certfile(self) -> str:
        """
            Returns the path of this end's PEM certificate.

            :returns: The certificate path.
        """
        return self._certfile

    @property
    def keyfile(self) -> str:
        """
            Returns the path of this end's PEM private key.  Treat the value as secret: do not log it.

            :returns: The private key path.
        """
        return self._keyfile

    @property
    def keypasswd(self) -> Optional[str]:
        """
            Returns the password that decrypts the private key.

            :returns: The key password or ``None`` when the key is not encrypted.
        """
        return self._keypasswd

    @classmethod
    def validate(cls, cred_info: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        """
            Validates the dictionary describing a mutual-TLS credential.  The messages name fields only,
            never their values.

            :param cred_info: Credential definition dictionary to validate.

            :returns: A tuple of lists containing errors and warnings.
        """

        errors = []
        warnings = []

        for fname in MUTUAL_TLS_PATH_FIELDS:
            if fname not in cred_info:
                errors.append(f"missing '{fname}' in {MUTUAL_TLS_CATEGORY} credential.")
            else:
                fvalue = cred_info[fname]
                if not isinstance(fvalue, str) or len(fvalue) == 0:
                    errors.append(f"'{fname}' in {MUTUAL_TLS_CATEGORY} credential must be a non-empty path string.")

        if "keypasswd" in cred_info:
            keypasswd = cred_info["keypasswd"]
            if not isinstance(keypasswd, str) or len(keypasswd) == 0:
                errors.append(f"'keypasswd' in {MUTUAL_TLS_CATEGORY} credential must be a non-empty string when given.")

        return errors, warnings

    def as_dict(self) -> Dict[str, Any]:
        """
            Returns a dictionary representation of this credential object.

            .. warning::
                The returned dictionary includes the private key path and key password.  Use
                :meth:`as_redacted_dict` for display or logging.
        """
        rtnval = super().as_dict()

        rtnval["certfile"] = self._certfile
        rtnval["keyfile"] = self._keyfile
        rtnval["ca_certs"] = self._ca_certs

        if self._keypasswd is not None:
            rtnval["keypasswd"] = self._keypasswd

        return rtnval
