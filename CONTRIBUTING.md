# Contributing

Use English for documentation, issues and pull requests. Please discuss new
features in an issue before making large changes.

## Local checks

Run `python3 -m unittest discover -s tests -v` from the repository root.
Use an isolated Home Assistant instance for runtime checks. Include the
versions tested and distinguish automated checks from observations in a live
DJ session.

## Test data and privacy

Use synthetic artist names, track titles and network addresses in examples.
Keep recordings, private hostnames, tokens and Home Assistant configuration
out of commits and issue reports. Review the staged diff before submitting.
