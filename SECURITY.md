# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `1.2.x` | Yes |
| `1.1.x` | Security patches only |
| `< 1.1` | No |

## Reporting a Vulnerability

Please **do not** disclose security vulnerabilities in public GitHub issues before a fix is coordinated.

1. Contact the security maintainers via private advisory or email `security@example.com` with:
   - Affected component/file path
   - Reproduction steps or proof-of-concept
   - Impact assessment
2. We target an initial acknowledgment within **48 hours** and a remediation timeline based on CVSS severity.

## Security Controls in This Service

- Outbound webhooks are signed with `HMAC-SHA256` (`X-OrderFlow-Signature`).
- Containers run as a non-root user (`appuser`) in `Dockerfile`.
- Environment secrets are loaded exclusively from environment variables or a secret manager—never hardcoded.
