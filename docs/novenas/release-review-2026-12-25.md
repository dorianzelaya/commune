# Novena release review — December 25, 2026

Baseline: recovery branch aa9dd732ceb79b8c4976213c79ab0ce2053f2a25; main ca955cbe9fcdc6193b86f321563a9439e39eead9. All six prayer files remain research-only and unchanged.

## Cadence and rights assessment
Based on the existing historical source records, not a fresh independent human review:
- St Joseph: both source editions explicitly attest daily recitation in a novena. Preserve the full seven petitions and closing texts daily, not one petition per day. Common prayer rubrics still need verified runtime treatment.
- Holy Spirit: Leo XIII's Divinum illud munus and the historical Raccolta rule support the Pentecost novena and traditional prayer use. The two acquired Veni Creator translations are authentic historical hymn texts, not a separately printed nine-day sequence. Keep the proposed repeated hymn form held for review.
- Sacred Heart: supplied 1857 p. 139 explicitly attests daily use and daily recitation for a month; it does not prescribe nine days. The 1910 Raccolta historical rule supports the proposed approach but is not proof that this exact offering is a published novena. Keep the proposed repeated offering held for review.
- Historical publication dates support US public-domain status; exact edition/source-country rights and independent text review remain outstanding. Do not redistribute scans, claim historical indulgences as current, or treat AI-assisted comparison as human approval.

## Technical verification
Created .github/workflows/novena-verification.yml at 024d8c5af9d21ae9be0ad7d971d887c2ade9db0c. It runs the full existing frontend novena test command and Vite build with a loopback API URL, plus isolated SQLite and PostgreSQL novena integration tests using disposable credentials. No production secrets, migration or deployment steps. Local git ls-remote failed DNS; Node v22.16.0 available, but full local checkout unavailable. GitHub Actions run query initially returned zero runs; no hosted result verified yet. Browser/mobile verification and full application regression remain separate.

Next: inspect actual Actions run and resolve failures, then complete independent source/cadence/rights review and device testing. No production activation or approval flags changed.

## Follow-up — verified native CI result

Frontend and backend jobs in run 51901964488 passed. See [verification and remaining acceptance](native-integration-verification-2026-12-25.md). This supersedes the earlier pending CI status.
