"""Perplexity top-level client class."""

from __future__ import annotations

from logging import getLogger

from orjson import loads

from perplexity_webui_scraper._internal.constants import ENDPOINT_AUTH_SESSION, ENDPOINT_USER_SETTINGS
from perplexity_webui_scraper._internal.logging import configure_logging
from perplexity_webui_scraper.auth.cookies import parse_session_credential
from perplexity_webui_scraper.config.client import ClientConfig
from perplexity_webui_scraper.config.conversation import ConversationConfig
from perplexity_webui_scraper.core.account import AccountProfile, AccountSession, AccountSettings
from perplexity_webui_scraper.core.conversation import Conversation
from perplexity_webui_scraper.http.client import HTTPClient


logger = getLogger(__name__)


class Perplexity:
    """Web scraper client for Perplexity AI conversations.

    The primary entry point. Reuse a client for one account-scoped session credential.

    Example:
        ```python
        with Perplexity(session_token="...") as client:
            conversation = client.create_conversation()
            conversation.ask("Hello, world!")
            print(conversation.answer)
        ```

    Args:
        session_token: Account-scoped credential as either a raw
            ``__Secure-pplx.session.<UUIDv4>=<JWE>`` cookie pair or a compact
            ``wsk_`` v1 session token.
        config: Optional client settings (timeouts, retries, logging).

    Raises:
        SessionTokenError: If ``session_token`` is neither a valid
            UUIDv4 cookie pair nor a valid compact ``wsk_`` token.
    """

    __slots__ = ("_http",)

    def __init__(
        self,
        session_token: str,
        config: ClientConfig | None = None,
    ) -> None:
        parse_session_credential(session_token)

        cfg = config or ClientConfig()
        configure_logging(level=cfg.logging_level, log_file=cfg.log_file)

        self._http = HTTPClient(
            session_token,
            timeout=cfg.timeout,
            impersonate=cfg.impersonate,
            max_retries=cfg.max_retries,
            retry_base_delay=cfg.retry_base_delay,
            retry_max_delay=cfg.retry_max_delay,
            retry_jitter=cfg.retry_jitter,
            requests_per_second=cfg.requests_per_second,
            rotate_fingerprint=cfg.rotate_fingerprint,
            max_init_query_length=cfg.max_init_query_length,
        )

        logger.info("Perplexity client initialized")

    def create_conversation(
        self,
        config: ConversationConfig | None = None,
    ) -> Conversation:
        """Create and return a new :class:`~perplexity_webui_scraper.Conversation`.

        Args:
            config: Optional per-conversation settings.  Defaults to
                :class:`~perplexity_webui_scraper.config.ConversationConfig`
                defaults.

        Returns:
            A new :class:`~perplexity_webui_scraper.Conversation` instance
            ready to receive queries.
        """
        return Conversation(self._http, config or ConversationConfig())

    def get_account_session(self) -> AccountSession:
        """Return typed account/session information for the current token.

        This reads Perplexity's ``/api/auth/session`` endpoint and normalizes
        the account tier into ``free``, ``pro``, ``max``, or ``unknown``.
        """
        response = self._http.get(ENDPOINT_AUTH_SESSION)

        return AccountSession.model_validate(loads(response.content))

    def get_account_settings(self) -> AccountSettings:
        """Return typed user settings for the current token."""
        response = self._http.get(ENDPOINT_USER_SETTINGS)

        return AccountSettings.model_validate(loads(response.content))

    def get_account_profile(self) -> AccountProfile:
        """Return combined account data, using settings when session tier is incomplete."""
        session = self.get_account_session()
        settings = self.get_account_settings() if session.account_tier == "unknown" else None

        return AccountProfile(session=session, settings=settings)

    def close(self) -> None:
        """Close the HTTP session and release all underlying resources."""
        self._http.close()

    def __enter__(self) -> Perplexity:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
