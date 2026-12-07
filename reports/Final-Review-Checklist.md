# Final Review Checklist

## Evidence reviewed for this package
- Processed CSV snapshot and SQL KPI scorecard from the supplied archive.
- Market intelligence report, PRD, recommendations and delivery notes.
- Executive Overview screenshot showing six reconciled KPIs and a rendered theme.
- Power BI report package metadata (five pages, nine model tables, six relationships, 43 measures including three presentation measures).

## Local release checks
- [ ] Run `python scripts/validation/audit_portfolio.py`; inspect the JSON report and resolve any failures.
- [ ] Open saved PBIX; verify all five pages, full monthly axis, slicer interactions, filter scope and feature matrix labels. Capture remaining four screenshots.
- [ ] Open the analytical Excel workbook and six product-analysis workbooks; inspect filters, formulas and text layout.
- [ ] Confirm notebook output and SQL execution manifest match the final dataset.
- [ ] Verify source URL permissions and whether each public record may be redistributed. Do not publish personal details, credentials or restricted data. Remove unnecessary raw copies and logs.
- [ ] Review `git status --short`, `git diff --stat`, `git ls-files` and actual file contents. Inspect Git history for secrets before publication.
- [ ] Check repository remote and intended visibility; confirm license only covers material you may license. Review any large PBIX/XLSX files against hosting limits.
- [ ] Commit and publish only after reviewing all changes. Verify README links and report downloads on the remote.

## Verification boundary
Local repository contents, the saved final PBIX, four remaining report pages, live slicer behavior, Git history and source sites were not independently inspected during final packaging. Earlier user confirmation is not a substitute for runtime evidence. The final audit script is a local gate, not a certification.
