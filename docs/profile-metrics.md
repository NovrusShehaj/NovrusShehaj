# Public profile metrics

The daily workflow generates the existing SVG artwork and `metrics.json` on a
GitHub-hosted runner. The build job uses only the repository-scoped, read-only
`github.token`; no optional personal access token is read or passed to any
action. The former `METRICS_TOKEN` setting is no longer used by this workflow.
Review or revoke an obsolete token separately if it was provisioned exclusively
for this workflow. Do not supply a PAT with private repository access to the
public renderer.

Repository language and star totals use public, non-fork repositories only.
Restricted contribution counts are not requested or separately serialized.
Contribution activity and streaks follow GitHub's public profile calendar;
GitHub may include anonymous private contribution activity when the profile
owner chooses to publish it. No private repository identity or language detail
is needed. The old private-language opt-in is refused to prevent accidental
publication.

The build and publish jobs both target the default `main` branch. All action
references are exact commit IDs, verified against the upstream version tags
shown in the workflow. Checkout does not persist credentials. The second job
only downloads the named artifact from the same run and publishes to the
existing `output` branch, with the previous `keep_history: false` behavior and
no Jekyll processing. It alone receives contents write permission. This does
not establish an independent artifact-content security boundary against
malicious trusted-main code; review build changes before merging.

Offline local validation (Python 3.11 or later):

```sh
python3 -m unittest discover -s tests -v
actionlint
```

Tests mock the GitHub API and generate synthetic SVG/JSON files in temporary
directories. They never dispatch the metrics workflow or publish generated
files. A prospective first live run after review must confirm the repository
token can query the public GitHub profile, both snake images complete and the
same named artifact arrives and publishes successfully. Review the actual
public output before treating the change as deployed. Historical output or
secrets are not read or cleaned up by this change.
