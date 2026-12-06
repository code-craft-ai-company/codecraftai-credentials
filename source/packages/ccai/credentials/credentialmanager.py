"""
    .. module:: credentialmanager
        :platform: Darwin, Linux, Unix, Windows
        :synopsis: Module that contains the :class:`CredentialManager` which is used to
                   load credentials.

    .. moduleauthor:: Myron Walker <myron.walker@gmail.com>
"""

__author__ = "Myron Walker"
__copyright__ = "Copyright 2025, Code Craft AI LLC"
__credits__ = []


from typing import Any, Dict, List, Optional, Tuple, Type, Union

import inspect
import logging
import os

from ccai.errors.exceptions import ConfigurationError

from ccai.credentials.apitokencredential import ApiTokenCredential
from ccai.credentials.awsaccesskeycredential import AwsAccessKeyCredential
from ccai.credentials.azureclientsecretcredential import AzureClientSecretCredential
from ccai.credentials.basecredential import BaseCredential, is_sensitive_field
from ccai.credentials.basiccredential import BasicCredential
from ccai.credentials.githubappcredential import GithubAppCredential
from ccai.credentials.githubtokencredential import GithubTokenCredential
from ccai.credentials.mutualtlscredential import MutualTlsCredential
from ccai.credentials.personalapitokencredential import PersonalApiTokenCredential
from ccai.credentials.publickeycredential import PublicKeyCredential
from ccai.credentials.secrettokencredential import SecretTokenCredential
from ccai.credentials.sshcredential import SshCredential
from ccai.credentials.tailscaleauthkeycredential import TailscaleAuthKeyCredential
from ccai.credentials.tailscaleoauthcredential import TailscaleOAuthCredential
from ccai.credentials.twingateconnectorcredential import TwingateConnectorCredential
from ccai.credentials.twingateserviceaccountcredential import TwingateServiceAccountCredential
from ccai.credentials.wifichoicecredential import WifiChoiceCredential

from ccai.credentials.venueregistry import (
    VENUE_PROVIDER_REGISTRY,
    VENUE_UMBRELLA_CATEGORIES,
    known_providers,
)

logger = logging.getLogger(__name__)


# Maps a single (non-venue) credential category to the class the manager constructs for it.
CATEGORY_CREDENTIAL_CLASSES: Dict[str, Type[BaseCredential]] = {
    "api-token": ApiTokenCredential,
    "aws-access-key": AwsAccessKeyCredential,
    "azure-client-secret": AzureClientSecretCredential,
    "basic": BasicCredential,
    "rest-basic": BasicCredential,
    "github-app": GithubAppCredential,
    "github-token": GithubTokenCredential,
    "mutual-tls": MutualTlsCredential,
    "personal-api-token": PersonalApiTokenCredential,
    "public-key": PublicKeyCredential,
    "secret-token": SecretTokenCredential,
    "ssh": SshCredential,
    "tailscale-authkey": TailscaleAuthKeyCredential,
    "tailscale-oauth": TailscaleOAuthCredential,
    "twingate-connector": TwingateConnectorCredential,
    "twingate-service-account": TwingateServiceAccountCredential,
    "wifi-choice": WifiChoiceCredential,
}

# Fields that only an :class:`SshCredential` accepts.  A multi-category credential is
# built as a username/password :class:`BasicCredential`, so these fields are ignored there.
SSH_ONLY_FIELDS = ("keyfile", "keyraw", "keypasswd", "allow_agent", "primitive")

def accepted_constructor_fields(cred_class: Type[BaseCredential]) -> List[str]:
    """
        Returns the keyword names accepted by the constructor of a credential class.

        :param cred_class: The credential class to inspect.

        :returns: The list of keyword parameter names of the class constructor.
    """
    signature = inspect.signature(cred_class.__init__)

    rtnval = []
    for pname, param in signature.parameters.items():
        if pname == "self":
            continue
        if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        rtnval.append(pname)

    return rtnval


def string_typed_identity_fields(cred_class: Type[BaseCredential]) -> List[str]:
    """
        Returns the constructor fields of a credential class that are typed as a string and
        carry a username or secret material.  Those fields must be given as strings; a YAML
        scalar such as ``password: 12345678`` is loaded as an integer and is rejected.

        :param cred_class: The credential class to inspect.

        :returns: The list of string-typed username or secret field names.
    """
    signature = inspect.signature(cred_class.__init__)

    rtnval = []
    for pname, param in signature.parameters.items():
        if param.annotation not in (str, Optional[str]):
            continue
        if pname == "username" or is_sensitive_field(pname):
            rtnval.append(pname)

    return rtnval


def describe_credential_entry(index: int, cinfo: Dict[str, Any]) -> str:
    """
        Returns a secret-safe description of a credential definition for an error or
        warning message: the identifier (or list index) and the sorted key names.  Field
        values are never included, because they may hold secret material.

        :param index: The position of the definition in the 'credentials' list.
        :param cinfo: The credential definition.

        :returns: A description that names the definition without any of its values.
    """
    key_names = sorted(str(key) for key in cinfo.keys())

    identifier = cinfo.get("identifier", None)
    if isinstance(identifier, str):
        rtnval = f"'{identifier}' (keys={key_names})"
    else:
        rtnval = f"at index {index} (keys={key_names})"

    return rtnval


class CredentialManager:
    """
        The :class:`CredentialManager` provides for loading credential
        definitions and returning credential objects on demand.
    """

    def __init__(self):
        """
            Initializes an instance of the :class:`CredentialManager` class.

            The manager maintains a collection of credential objects loaded from
            configuration sources.
        """

        self._credentials = {}
        self._source_uris = []

        return

    @property
    def credentials(self):
        """
            Returns the dictionary of credentials loaded by the manager.

            :returns: Dictionary mapping credential identifiers to credential objects.
        """
        return self._credentials

    def lookup_credential(self, credkey: str) -> Union[ApiTokenCredential,
                                                      AzureClientSecretCredential,
                                                      BasicCredential,
                                                      GithubAppCredential,
                                                      GithubTokenCredential,
                                                      PersonalApiTokenCredential,
                                                      PublicKeyCredential,
                                                      SecretTokenCredential,
                                                      SshCredential,
                                                      WifiChoiceCredential]:
        """
            Lookup a credential by key.
        """
        
        if credkey not in self._credentials:

            errmsg_lines = [
                f"Error missing credential '{credkey}'."
            ]
        
            if len(self._source_uris) > 0:
                errmsg_lines.append("CREDENTIAL URIS:")

                for cfile in self._source_uris:
                    errmsg_lines.append(f"    {cfile}")

            errmsg = os.linesep.join(errmsg_lines)

            raise ConfigurationError(errmsg)
        
        cred = self._credentials[credkey]
        
        return cred
    
    def lookup_multiple_credentials(self, credential_keys: List[str]) -> Dict[str, BaseCredential]:
        """
            Lookup a list of credentials by key and return a dictionary of credential names to
            credentails.
        """
        
        cred_table = {}

        for credkey in credential_keys:
            if credkey not in self._credentials:

                errmsg_lines = [
                    f"Error missing credential '{credkey}'."
                ]
            
                if len(self._source_uris) > 0:
                    errmsg_lines.append("CREDENTIAL URIS:")

                    for cfile in self._source_uris:
                        errmsg_lines.append(f"    {cfile}")

                errmsg = os.linesep.join(errmsg_lines)

                raise ConfigurationError(errmsg)
            
            cred = self._credentials[credkey]

            cred_table[credkey] = cred
        
        return cred_table

    def get_credentials_by_categories(self, *, categories: List[str]) -> List[BaseCredential]:
        """
            Returns the list of loaded credentials whose declared categories intersect the
            requested category list.

            :param categories: The list of categories to filter the loaded credentials against.

            :returns: The list of matching :class:`BaseCredential` instances (possibly empty).
        """

        category_set = set(categories)

        matches = []

        for cred in self._credentials.values():
            cred_categories = set(cred.categories)
            intersection = category_set & cred_categories
            if len(intersection) > 0:
                matches.append(cred)

        rtnval = matches
        return rtnval

    def load_credentials(self, credential_info: dict, source_uris: Optional[List[str]] = None):
        """
            Loads credentials from a dictionary object.

            :param credential_info: Dictionary containing credential definitions.
            :param source_uris: Optional list of source URIs for the credentials.
        """

        if source_uris != None:
            self._source_uris.extend(source_uris)

        if credential_info is not None and len(credential_info) > 0:
            try:
                credentials_list = credential_info["credentials"]
            except KeyError as kerr:
                errmsg = f"No 'credentials' field found."
                raise ConfigurationError(errmsg) from kerr

            errors, warnings = self._validate_credentials(credentials_list)

            if len(errors) == 0:
                for credential in credentials_list:
                    # Copy the credential so if we modify it, we dont modify the
                    # original declaration.
                    credential = credential.copy()

                    if "identifier" not in credential:
                        errmsg = "Credential items in 'environment/credentials' must have an 'identifier' member."
                        raise ConfigurationError(errmsg)
                    ident = credential["identifier"]

                    if "category" not in credential and "categories" not in credential:
                        errmsg = "Credential items in 'environment/credentials' must have an 'category' or categories member."
                        raise ConfigurationError(errmsg)

                    # If we find a 'category' or 'categories' parameter we need to pass the categories along as a single
                    # list parameter 
                    categories = []
                    if "category" in credential:
                        category = credential["category"]
                        del credential["category"]

                        if isinstance(category, list):
                            categories = category
                        else:
                            categories = [ category]

                        credential["categories"] = categories
                    
                    elif "categories" in credential:
                        categories = credential["categories"]

                        if isinstance(categories, str):
                            categories = [ categories ]

                        credential["categories"] = categories


                    # If the credential has more than one category, we create a simple `BasicCredential` which has a common set of
                    # attributes.  The only credential we support with common attributes is a simple 'username' and 'password' credential
                    if len(categories) > 1:

                        for category in categories:
                            if category not in ['basic', 'ssh', 'rest-basic']:
                                errmsg = "The only categories of credentials that can be used together are ['basic', 'ssh (with password)', 'rest-basic']"
                                raise ConfigurationError(errmsg)

                        if "username" in credential and "password" in credential:

                            username = credential["username"]
                            password = credential["password"]
                            role = credential.get("role", "priv")

                            # A multi-category credential is a username/password credential, so the
                            # SSH key fields are ignored; warn so the operator knows they are unused.
                            ignored_ssh_fields = [fname for fname in SSH_ONLY_FIELDS if fname in credential]
                            if len(ignored_ssh_fields) > 0:
                                logger.warning("Multi-category credential '%s' declares SSH key fields %s; a "
                                               "multi-category credential only uses 'username', 'password' and "
                                               "'role', so these fields are ignored.", ident, ignored_ssh_fields)

                            credential = self._remove_unaccepted_fields(ident, credential, BasicCredential,
                                                                        already_reported=tuple(ignored_ssh_fields))

                            credobj = BasicCredential(identifier=ident, categories=categories, username=username,
                                                      password=password, role=role)

                            self._credentials[ident] = credobj
                        
                        else:
                            errmsg = "Multi category credentials must have common attributes. Currently, the only common credential supported is a 'username' and 'password' credential."
                            raise ConfigurationError(errmsg)

                    else:
                        category = categories[0]

                        # Keys the target class does not accept are dropped with a warning rather
                        # than failing the load, so existing credential files keep loading.
                        cred_class = self._lookup_credential_class(category, credential)
                        if cred_class is not None:
                            dispatch_fields = ("provider",) if category in VENUE_UMBRELLA_CATEGORIES else ()
                            credential = self._remove_unaccepted_fields(ident, credential, cred_class,
                                                                        keep_fields=dispatch_fields)

                        if category == "api-token":
                            credobj = ApiTokenCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "aws-access-key":
                            credobj = AwsAccessKeyCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == 'azure-client-secret':
                            credobj = AzureClientSecretCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "basic" or category == "rest-basic":
                            credobj = BasicCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "github-app":
                            credobj = GithubAppCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "github-token":
                            credobj = GithubTokenCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "mutual-tls":
                            credobj = MutualTlsCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "personal-api-token":
                            credobj = PersonalApiTokenCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "public-key":
                            credobj = PublicKeyCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "secret-token":
                            credobj = SecretTokenCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "ssh":
                            credobj = SshCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "tailscale-authkey":
                            credobj = TailscaleAuthKeyCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "tailscale-oauth":
                            credobj = TailscaleOAuthCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "twingate-connector":
                            credobj = TwingateConnectorCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "twingate-service-account":
                            credobj = TwingateServiceAccountCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category == "wifi-choice":
                            credobj = WifiChoiceCredential(**credential)
                            self._credentials[ident] = credobj

                        elif category in VENUE_UMBRELLA_CATEGORIES:
                            # Venue umbrella categories are shared across many
                            # providers, so a 'provider' discriminator selects the
                            # concrete class. Validation (above) has already
                            # guaranteed a known provider is present, so a missing
                            # key here is a hard error rather than a silent drop.
                            provider = credential.get("provider", None)
                            if provider is None or provider not in VENUE_PROVIDER_REGISTRY:
                                errmsg = f"Venue credential '{ident}' (category '{category}') requires a known 'provider'. KNOWN PROVIDERS: {known_providers()}"
                                raise ConfigurationError(errmsg)
                            cred_class = VENUE_PROVIDER_REGISTRY[provider]
                            # 'provider' is a manager-level dispatch field, not a
                            # constructor argument for the concrete credential class.
                            cred_data = dict(credential)
                            del cred_data["provider"]
                            credobj = cred_class(**cred_data)
                            self._credentials[ident] = credobj

                        else:
                            errmsg = f"Unknown category '{category}' found in credential '{ident}'. The credential cannot be loaded."
                            raise ConfigurationError(errmsg)

            else:
                errmsg_lines = [
                    f"Errors found in credentials.",
                    "ERRORS:"
                ]
                for err in errors:
                    errmsg_lines.append(f"    {err}")

                errmsg_lines.append("WARNINGS:")
                for warn in warnings:
                    errmsg_lines.append(f"    {warn}")

                errmsg_lines.append("SOURCE_URIS:")
                for suri in self._source_uris:
                    errmsg_lines.append(f"    {suri}")

                errmsg = os.linesep.join(errmsg_lines)
                raise ConfigurationError(errmsg)


        return

    def _lookup_credential_class(self, category: str, cinfo: Dict[str, Any]) -> Optional[Type[BaseCredential]]:
        """
            Looks up the credential class the manager constructs for a single-category
            credential definition.

            :param category: The single category of the credential definition.
            :param cinfo: The credential definition, consulted for a venue 'provider'.

            :returns: The credential class, or None if the category or venue provider is unknown.
        """

        rtnval = None

        if category in CATEGORY_CREDENTIAL_CLASSES:
            rtnval = CATEGORY_CREDENTIAL_CLASSES[category]
        elif category in VENUE_UMBRELLA_CATEGORIES:
            provider = cinfo.get("provider", None)
            if isinstance(provider, str) and provider in VENUE_PROVIDER_REGISTRY:
                rtnval = VENUE_PROVIDER_REGISTRY[provider]

        return rtnval

    def _remove_unaccepted_fields(self, ident: str, credential: Dict[str, Any], cred_class: Type[BaseCredential],
                                  *, keep_fields: Tuple[str, ...] = (),
                                  already_reported: Tuple[str, ...] = ()) -> Dict[str, Any]:
        """
            Returns a copy of a credential definition without the fields that the constructor
            of the target class does not accept, and logs a warning naming the dropped fields.
            Only field names are logged, never their values.

            :param ident: The identifier of the credential, used in the warning.
            :param credential: The credential definition.
            :param cred_class: The credential class that will be constructed from the definition.
            :param keep_fields: Manager dispatch fields to keep even though the constructor does not
                                accept them (for example a venue 'provider').
            :param already_reported: Dropped fields that the caller has already warned about.

            :returns: The filtered copy of the credential definition.
        """

        accepted = set(accepted_constructor_fields(cred_class))
        accepted.update(keep_fields)

        rtnval = {}
        unreported = []

        for key, value in credential.items():
            if key in accepted:
                rtnval[key] = value
            elif key not in already_reported:
                unreported.append(str(key))

        if len(unreported) > 0:
            logger.warning("Credential '%s' declares fields that %s does not accept; they are ignored: %s",
                           ident, cred_class.__name__, sorted(unreported))

        return rtnval

    def _validate_credentials(self, cred_list: List[Dict[str, str]]):
        """
            Validates a list of credential dictionaries for correctness.  Error and warning
            messages name a credential by its identifier (or list index) and key names only;
            they never include field values, which may hold secret material.

            :param cred_list: List of credential dictionaries.

            :returns: A tuple containing a list of error strings and warning strings.
        """

        errors = []
        warnings = []

        if not isinstance(cred_list, list):
            errmsg = f"The 'credentials' field must be a list of credential definitions, found {type(cred_list).__name__}."
            errors.append(errmsg)
            return errors, warnings

        identifier_set = set()

        for index, cinfo in enumerate(cred_list):
            if not isinstance(cinfo, dict):
                errmsg = f"The credential definition at index {index} must be a mapping, found {type(cinfo).__name__}."
                errors.append(errmsg)
                continue

            cdesc = describe_credential_entry(index, cinfo)

            if "identifier" in cinfo:
                identifier = cinfo["identifier"]
                if not isinstance(identifier, str) or len(identifier) == 0:
                    errmsg = f"The 'identifier' of credential {cdesc} must be a non-empty string."
                    errors.append(errmsg)
                elif identifier in identifier_set:
                    errmsg = f"Duplicate identifer found. identifier={identifier}"
                    errors.append(errmsg)
                else:
                    identifier_set.add(identifier)
            else:
                errmsg = f"All credentials must have an identifier field. credential {cdesc}"
                errors.append(errmsg)

            if "category" in cinfo or "categories" in cinfo:

                if 'category' in cinfo and 'categories' in cinfo:
                    errmsg = "A credential should not have both a 'category' and 'categories' field.  The newest method is to just use a 'categories' field."
                    raise ConfigurationError(errmsg)

                categories = None

                if "category" in cinfo:
                    category = cinfo["category"]

                    if isinstance(category, list):
                        categories = category
                    else:
                        categories = [category]

                elif "categories" in cinfo:
                    categories = cinfo["categories"]
                    if isinstance(categories, str):
                        categories = [categories]

                categories_are_strings = isinstance(categories, list) and all(isinstance(cat, str) for cat in categories)
                if not categories_are_strings or len(categories) == 0:
                    errmsg = f"The categories of credential {cdesc} must be a category name or a non-empty list of category names."
                    errors.append(errmsg)
                    continue

                cred_class = None

                if len(categories) > 1:
                    for category in categories:
                        if category not in ['basic', 'ssh', 'rest-basic']:
                            errmsg = "The only categories of credentials that can be used together are ['basic', 'ssh (with password)', 'rest-basic']"
                            raise ConfigurationError(errmsg)
                    
                    if "username" not in cinfo or "password" not in cinfo:
                        errmsg = "Multi category credentials must have common attributes. Currently, the only common credential supported is a 'username' and 'password' credential."
                        raise ConfigurationError(errmsg)

                    cred_class = BasicCredential

                else:
                    category = categories[0]

                    if category == "basic" or category == "rest-basic":
                        child_errors, child_warnings = BasicCredential.validate(cinfo)
                    elif category == "ssh":
                        child_errors, child_warnings = SshCredential.validate(cinfo)
                    elif category == "api-token":
                        child_errors, child_warnings = ApiTokenCredential.validate(cinfo)
                    elif category == "aws-access-key":
                        child_errors, child_warnings = AwsAccessKeyCredential.validate(cinfo)
                    elif category == "azure-client-secret":
                        child_errors, child_warnings = AzureClientSecretCredential.validate(cinfo)
                    elif category == "github-app":
                        child_errors, child_warnings = GithubAppCredential.validate(cinfo)
                    elif category == "github-token":
                        child_errors, child_warnings = GithubTokenCredential.validate(cinfo)
                    elif category == "mutual-tls":
                        child_errors, child_warnings = MutualTlsCredential.validate(cinfo)
                    elif category == "personal-api-token":
                        child_errors, child_warnings = PersonalApiTokenCredential.validate(cinfo)
                    elif category == "public-key":
                        child_errors, child_warnings = PublicKeyCredential.validate(cinfo)
                    elif category == "secret-token":
                        child_errors, child_warnings = SecretTokenCredential.validate(cinfo)
                    elif category == "tailscale-authkey":
                        child_errors, child_warnings = TailscaleAuthKeyCredential.validate(cinfo)
                    elif category == "tailscale-oauth":
                        child_errors, child_warnings = TailscaleOAuthCredential.validate(cinfo)
                    elif category == "twingate-connector":
                        child_errors, child_warnings = TwingateConnectorCredential.validate(cinfo)
                    elif category == "twingate-service-account":
                        child_errors, child_warnings = TwingateServiceAccountCredential.validate(cinfo)
                    elif category == "wifi-choice":
                        child_errors, child_warnings = WifiChoiceCredential.validate(cinfo)
                    elif category in VENUE_UMBRELLA_CATEGORIES:
                        provider = cinfo.get("provider", None)
                        if provider is None:
                            child_errors = [f"Venue credential {cdesc} (category '{category}') must declare a 'provider'. KNOWN PROVIDERS: {known_providers()}."]
                            child_warnings = []
                        elif not isinstance(provider, str) or provider not in VENUE_PROVIDER_REGISTRY:
                            child_errors = [f"Unknown venue provider '{provider}' in credential {cdesc}. KNOWN PROVIDERS: {known_providers()}."]
                            child_warnings = []
                        else:
                            cred_class = VENUE_PROVIDER_REGISTRY[provider]
                            child_errors, child_warnings = cred_class.validate(cinfo)
                    else:
                        child_errors = [f"Unknown credential category={category} in credential {cdesc}."]
                        child_warnings = []

                    errors.extend(child_errors)
                    warnings.extend(child_warnings)

                    cred_class = self._lookup_credential_class(category, cinfo)

                # A YAML scalar such as 'password: 12345678' loads as an integer; the constructors
                # need strings, so report it here instead of failing later with a TypeError.
                if cred_class is not None:
                    for fname in string_typed_identity_fields(cred_class):
                        fvalue = cinfo.get(fname, None)
                        if fvalue is not None and not isinstance(fvalue, str):
                            errmsg = f"The '{fname}' field of credential {cdesc} must be a string, found {type(fvalue).__name__}."
                            errors.append(errmsg)

            else:
                errmsg = "Credential info has no category. credential %s" % cdesc
                errors.append(errmsg)

        return errors, warnings
