============================
Code Craft AI Credentials
============================

The ``codecraftai-credentials`` package is the credentials vocabulary for the ccai suite. It defines a small hierarchy of credential classes rooted at ``BaseCredential`` and adds concrete types for the authentication styles the rest of the suite has to talk to. A ``CredentialManager`` loads credentials from configuration and exposes them by name so that protocol and REST clients (for example ``codecraftai-protocol-ssh``, ``codecraftai-restclient-github-public``, and ``codecraftai-gitlab``) can request the credential they need without hard-coding authentication details.

Highlights
==========

- ``BaseCredential`` root and ``CredentialManager`` for declarative credential lookup by name.
- SSH-oriented credential types: ``BasicCredential``, ``PublicKeyCredential``, and ``SshCredential``.
- Token-oriented types: ``ApiTokenCredential``, ``SecretTokenCredential``, ``PersonalApiTokenCredential``.
- Vendor-specific credentials: ``GithubTokenCredential``, ``GithubAppCredential``, ``AwsAccessKeyCredential``, and ``AzureClientSecretCredential``.
- ``WifiChoiceCredential`` for network-selection scenarios.
- ``MutualTlsCredential`` (category ``mutual-tls``) for mutual-TLS material: ``certfile``, ``keyfile`` and ``ca_certs`` paths plus an optional ``keypasswd``.  The key path and password are masked in ``repr`` and ``as_redacted_dict``; a missing path raises ``ConfigurationError`` at load.

  .. code-block:: yaml

     credentials:
       - identifier: tasker-controller-tls
         category: mutual-tls
         certfile: ~/.tasker/controller-cert.pem
         keyfile: ~/.tasker/controller-key.pem
         ca_certs: ~/.tasker/tasker-ca.pem
- ``TwingateConnectorCredential`` (category ``twingate-connector``) for a Twingate connector's ``access_token`` and ``refresh_token`` (both required) plus an optional, non-secret ``network`` (the remote network name).  Both tokens are masked in ``repr`` and ``as_redacted_dict`` and never appear in validation messages; a missing token raises ``ConfigurationError`` at load.

  .. code-block:: yaml

     credentials:
       - identifier: tg-connector-lab1
         category: twingate-connector
         access_token: <connector access token>
         refresh_token: <connector refresh token>
         network: acme
- Structurally satisfies the ``IBasicCredential`` ``typing.Protocol`` from ``codecraftai-foundations`` (the protocol is structural, so no explicit inheritance or runtime dependency is required).

Repository Structure
====================

- ``development/`` - Runtime environment scripts.
- ``repository-setup/`` - Repository homing and setup scripts.
- ``source/packages/`` - Package source code.
- ``source/tests/`` - ``unittest``-based tests.
- ``specs/`` - Requirements, design, and task documentation.
- ``userguide/`` - Standards, conventions, and documentation.

Environment Setup
=================

When working in a Codex container:

.. code-block:: bash

   ./development/setup-agent-container

For local development:

.. code-block:: bash

   ./repository-setup/rehome-repository
   ./development/setup-environment

Running Tests
=============

Activate the virtual environment:

.. code-block:: bash

   source .venv/bin/activate

Run ``unittest`` tests:

.. code-block:: bash

   python -m unittest discover -s source/tests -p "test_*.py"

Standards and Conventions
=========================

- Naming conventions: ``userguide/10-02-naming-conventions.rst``
- Code organization: ``userguide/10-01-code-organization.rst``
- Coding standards: ``userguide/10-00-coding-standards.rst``

Additional Resources
====================

- User guide entry point: ``userguide/userguide.rst``
- Design documentation: ``specs/design.md``
- Requirements: ``specs/requirements.md``
