# Contributing

Keep changes small, testable, and consistent with the authorised-research
boundary.

Before opening a change:

1. Run `python -m unittest discover -s tests -q`.
2. Run `python -m compileall app main.py`.
3. Do not include real programme credentials, captured secrets, or databases.
4. Explain whether the change reads stored evidence or makes network requests.

New analysis signals must remain evidence-backed, create draft records, and
state that human verification is required.
