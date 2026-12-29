import os
import unittest
from unittest.mock import patch

from app.security import request_has_valid_api_key


class SecurityTests(unittest.TestCase):
    def test_api_key_is_open_when_not_configured(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            self.assertTrue(request_has_valid_api_key(None, None))

    def test_api_key_requires_exact_bearer_or_header_value(self) -> None:
        with patch.dict(os.environ, {"BUGBOUNTY_API_KEY": "local-secret"}, clear=True):
            self.assertTrue(request_has_valid_api_key("Bearer local-secret", None))
            self.assertTrue(request_has_valid_api_key(None, "local-secret"))
            self.assertFalse(request_has_valid_api_key("Bearer wrong", None))
            self.assertFalse(request_has_valid_api_key(None, "local-secret-extra"))
