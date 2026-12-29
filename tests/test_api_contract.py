import unittest

from main import app


class ApiContractTests(unittest.TestCase):
    def test_next_stage_routes_are_published(self) -> None:
        paths = app.openapi()["paths"]
        expected = {
            "/findings/{finding_id}/promote-candidate-evidence",
            "/transfer/workspace",
            "/reports/findings/{finding_id}/markdown",
            "/reports/programmes/{programme_id}/markdown",
            "/analysis/runs",
        }
        self.assertTrue(expected.issubset(paths))

    def test_large_list_routes_publish_pagination_controls(self) -> None:
        for path in ("/programmes", "/findings", "/recon-results", "/integrations/burp/captures"):
            parameters = {item["name"] for item in app.openapi()["paths"][path]["get"].get("parameters", [])}
            self.assertIn("limit", parameters, path)
            self.assertIn("offset", parameters, path)


if __name__ == "__main__":
    unittest.main()
