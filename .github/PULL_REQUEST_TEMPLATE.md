## Summary
<!-- State what changed and which single area/variable this PR covers. -->

## Related issue
<!-- e.g. Closes #1 -->

## Verification
- [ ] `python3 harness/scripts/check_repo_hygiene.py` passed (`0` issues)
- [ ] `python3 -m unittest discover -s tests -v` passed
- [ ] `python3 -m py_compile` passed for modified Python scripts
- [ ] `bash -n` (and `shellcheck` if available) passed for modified shell scripts
- [ ] Zero private IPs, Tailscale hostnames, usernames, personal emails, or raw `.jfr`/`.log` captures included
- [ ] If touching runtime/rendering behavior: tested on an isolated lab clone with a single variable changed and metrics attached
