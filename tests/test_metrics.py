"""Offline public-profile rendering and artifact contract regression tests."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_metrics
import check_metrics_output


def sample_collection():
    today = datetime.now(timezone.utc).date().isoformat()
    return {
        "totalCommitContributions": 1,
        "totalIssueContributions": 0,
        "totalPullRequestContributions": 0,
        "totalPullRequestReviewContributions": 0,
        "totalRepositoriesWithContributedCommits": 1,
        # Deliberately present in the mock response, although not requested.
        "restrictedContributionsCount": 999999,
        "contributionCalendar": {
            "totalContributions": 1,
            "weeks": [{"contributionDays": [{"date": today, "contributionCount": 1}]}],
        },
    }


def repo(private, lang, stars):
    return {
        "isPrivate": private,
        "stargazerCount": stars,
        "languages": {"edges": [{"size": 3, "node": {"name": lang}}]},
    }


class ProfileMetricsTests(TestCase):
    def test_public_profile_artifacts_ignore_private_repository_response(self):
        pages = [
            {"user": {
                "createdAt": "2020-01-01T00:00:00Z",
                "repositories": {
                    "nodes": [repo(False, "PublicLanguage", 2), repo(True, "PrivateSentinel", 999)],
                    "pageInfo": {"hasNextPage": True, "endCursor": "next"},
                },
            }},
            {"user": {
                "createdAt": "2020-01-01T00:00:00Z",
                "repositories": {
                    "nodes": [repo(False, "PublicLanguage", 1)],
                    "pageInfo": {"hasNextPage": False, "endCursor": None},
                },
            }},
            {"user": {"last": sample_collection(), "y2026": sample_collection()}},
        ]
        with TemporaryDirectory() as temp, mock.patch.object(
            build_metrics, "graphql", side_effect=pages
        ) as graphql, mock.patch.dict(
            build_metrics.os.environ, {"GITHUB_TOKEN": "synthetic"}, clear=True
        ), mock.patch.object(sys, "argv", ["build_metrics", "--out", temp]):
            build_metrics.main()
            directory = Path(temp)
            for call in graphql.call_args_list[:2]:
                self.assertIn("privacy: PUBLIC", call.args[0])
                self.assertIn("isPrivate", call.args[0])
            self.assertEqual(graphql.call_args_list[1].args[1]["cursor"], "next")
            self.assertNotIn("restrictedContributionsCount", graphql.call_args.args[0])
            metrics = json.loads((directory / "metrics.json").read_text())
            self.assertEqual(metrics["public_repos"], 2)
            self.assertEqual(metrics["stars"], 3)
            self.assertNotIn("private", metrics["year"])
            self.assertEqual(metrics["languages"], [["PublicLanguage", 100.0]])
            # Only the snake action is not run; supply inert, valid XML for its contract.
            for name in ("snake-dark.svg", "snake-light.svg"):
                (directory / name).write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
            check_metrics_output.check(directory)
            for path in directory.iterdir():
                text = path.read_text()
                self.assertNotIn("PrivateSentinel", text)
                self.assertNotIn("synthetic", text)

    def test_legacy_private_opt_in_is_rejected_before_fetch(self):
        cfg = build_metrics.load_config()
        cfg["metrics"]["include_private_languages"] = True
        with mock.patch.object(build_metrics, "load_config", return_value=cfg), mock.patch.object(
            build_metrics, "graphql"
        ) as graphql, mock.patch.dict(
            build_metrics.os.environ, {"GITHUB_TOKEN": "synthetic"}, clear=True
        ), mock.patch.object(sys, "argv", ["build_metrics"]):
            with self.assertRaisesRegex(SystemExit, "Private repository metrics"):
                build_metrics.main()
            graphql.assert_not_called()


class ArtifactContractTests(TestCase):
    def test_expected_set_and_nonempty_regular_files(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            for name in check_metrics_output.EXPECTED:
                text = '{"year":{}}' if name.endswith(".json") else '<svg xmlns="http://www.w3.org/2000/svg"/>'
                (directory / name).write_text(text)
            check_metrics_output.check(directory)
            (directory / "unexpected.txt").write_text("not part of the contract")
            with self.assertRaisesRegex(ValueError, "Unexpected or missing"):
                check_metrics_output.check(directory)
            (directory / "unexpected.txt").unlink()
            (directory / "stats.svg").unlink()
            with self.assertRaisesRegex(ValueError, "Unexpected or missing"):
                check_metrics_output.check(directory)
            (directory / "stats.svg").symlink_to("streak.svg")
            with self.assertRaisesRegex(ValueError, "regular artifact"):
                check_metrics_output.check(directory)

    def test_restricted_count_is_not_accepted_for_publication(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            for name in check_metrics_output.EXPECTED:
                text = '{"year":{"private":1}}' if name.endswith(".json") else '<svg xmlns="http://www.w3.org/2000/svg"/>'
                (directory / name).write_text(text)
            with self.assertRaisesRegex(ValueError, "restricted-contribution"):
                check_metrics_output.check(directory)
