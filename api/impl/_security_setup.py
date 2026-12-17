"""Installs the AuthX-backed security shim into the generated security_api."""

from typing import Any, cast

import biblioteca_api.security_api as security_api

from api.impl._security import get_payload


def install_security_shim() -> None:
    """Make generated routers resolve the real AuthX TokenPayload."""
    # The generated stub declares a sync cookie dependency whose return value the
    # routers discard; only the 401 side effect matters. The async payload lookup is
    # cast through Any at this adapter boundary.
    security_api.get_token_AuthXAccessCookie = cast(Any, get_payload)
