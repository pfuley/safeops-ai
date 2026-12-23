import unittest
from unittest.mock import patch, call
import json
from safeops.providers import ollama_provider

class TestOllamaProvider(unittest.TestCase):
    @patch("safeops.providers.http.client.HTTPConnection")
    def test_ollama_provider_success(self, factory):
        connection = factory.return_value
        response = connection.getresponse.return_value
        response.status = 200
        response.read.return_value = json.dumps({
            "response": "{\"answer\":\"ok\",\"citations\":[\"T-001\"],\"action\":null}"
        }).encode()
        
        result = ollama_provider("reset", [{"id":"T-001","content":"reset password"}])
        self.assertEqual(json.loads(result)["answer"], "ok")
        
        factory.assert_called_once_with("127.0.0.1", 11434, timeout=45)
        connection.close.assert_called_once()
        
        payload = json.loads(connection.request.call_args.args[2])
        self.assertFalse(payload["stream"])
        self.assertEqual(set(payload["format"]["required"]), {"answer","citations","action"})
        self.assertFalse(payload["format"]["additionalProperties"])
        self.assertFalse(payload["think"])

    @patch("safeops.providers.http.client.HTTPConnection")
    def test_ollama_provider_non_200_status(self, factory):
        connection = factory.return_value
        response = connection.getresponse.return_value
        response.status = 500
        
        with self.assertRaises(Exception):
            ollama_provider("reset", [{"id":"T-001","content":"reset password"}])
        
        factory.assert_called_once_with("127.0.0.1", 11434, timeout=45)
        connection.close.assert_called_once()

    @patch("safeops.providers.http.client.HTTPConnection")
    def test_ollama_provider_oversized_response(self, factory):
        connection = factory.return_value
        response = connection.getresponse.return_value
        response.status = 200
        response.read.return_value = b"a" * 1024 * 1024  # 1MB response
        
        with self.assertRaises(Exception):
            ollama_provider("reset", [{"id":"T-001","content":"reset password"}])
        
        factory.assert_called_once_with("127.0.0.1", 11434, timeout=45)
        connection.close.assert_called_once()

if __name__ == "__main__":
    unittest.main()

