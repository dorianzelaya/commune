# Workflow failure 49174483849 — root cause and repair

- The run's installation and persistence steps succeeded. GitHub Actions committed the Rose Philippine Duchesne frontispiece as commit `9ed29d5fac197e44f235ac08543483e9f7d41127`.
- The run failed only at `python tools/saints-artwork/comparison_search.py comparison-review`.
- The script had a truncated regular-expression line inside the `claret-archive` HTML image parser. The next Python comment was embedded before the string and expression closed, producing invalid Python syntax. This was introduced while assembling the prior script.
- The follow-up workflow removes that parser, keeps the CESC archive lead as a held research record, validates Python syntax and the existing rights-screening self-test before acquisition, and no longer tries to reinstall an asset that already succeeded.
- The acquisition output remains research-only. It does not alter production data, deploy, or approve assets for publication.
