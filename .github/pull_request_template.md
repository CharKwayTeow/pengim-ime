## Summary

- What changed? (e.g., added missing colloquial readings, new Teochew phrases, schema fix)
- Related issue(s): #

## Contributor Checklist

- [ ] Edited only canonical source files (`data/*.tsv`, `config/*.json`, `scripts/`, `docs/`) — not generated `dist/` files
- [ ] Ran `python3 scripts/validate.py --fix` and verified zero errors
- [ ] Ran `python3 -m unittest discover -s scripts/tests -v`
- [ ] Verified Traditional Chinese headwords and `source` / `note` metadata for new entries
- [ ] Confirmed any third-party reference data is compatible with **GPL-3.0**
