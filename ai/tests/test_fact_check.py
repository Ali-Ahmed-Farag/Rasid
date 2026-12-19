"""Test the offline boundary without claiming provider integration."""

import asyncio
import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.fact_check import FactCheckReply, StubFactCheckClient


class FactCheckStubTests(unittest.IsolatedAsyncioTestCase):
    async def test_scripted_replies_preserve_order(self):
        first = FactCheckReply("Fictional first raw response")
        second = FactCheckReply("Fictional second raw response")
        client = StubFactCheckClient([first, second])
        self.assertIs(await client.lookup_claim(claim="Fictional claim"), first)
        self.assertIs(await client.lookup_claim(claim="Other claim"), second)
        self.assertEqual(client.calls, 2)

    async def test_empty_or_exhausted_script_never_fabricates_evidence(self):
        for script in ([], [FactCheckReply("Fictional response")]):
            client = StubFactCheckClient(script)
            if script:
                await client.lookup_claim(claim="Fictional claim")
            with self.assertRaises(ServiceError) as caught:
                await client.lookup_claim(claim="Fictional claim")
            self.assertEqual(caught.exception.code, "ai_unavailable")

    async def test_service_error_instance_and_retry_guidance_are_preserved(self):
        error = ServiceError("rate_limited")
        error.retry_after = "12"
        reply = FactCheckReply("Fictional later response")
        client = StubFactCheckClient([error, reply])
        with self.assertRaises(ServiceError) as caught:
            await client.lookup_claim(claim="Fictional claim")
        self.assertIs(caught.exception, error)
        self.assertEqual(caught.exception.retry_after, "12")
        self.assertIs(await client.lookup_claim(claim="Fictional claim"), reply)

    async def test_cancellation_is_preserved(self):
        client = StubFactCheckClient([asyncio.CancelledError()])
        with self.assertRaises(asyncio.CancelledError):
            await client.lookup_claim(claim="Fictional claim")
        self.assertEqual(client.calls, 1)

    async def test_claim_is_not_retained_and_representations_hide_content(self):
        reply = FactCheckReply("FICTIONAL_PRIVATE_RESPONSE")
        client = StubFactCheckClient([reply])
        await client.lookup_claim(claim="FICTIONAL_PRIVATE_CLAIM")
        self.assertNotIn("FICTIONAL_PRIVATE_CLAIM", repr(vars(client)))
        self.assertNotIn("FICTIONAL_PRIVATE_RESPONSE", repr(client) + repr(reply))
        self.assertEqual(set(vars(client)), {"_script", "_position"})

    async def test_invalid_scripts_are_rejected(self):
        for script in (None, "private", {}, [object()], [ValueError("private")]):
            with self.subTest(kind=type(script).__name__):
                with self.assertRaises(ValueError) as caught:
                    StubFactCheckClient(script)
                self.assertEqual(
                    str(caught.exception), "Invalid Fact Check stub script."
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
