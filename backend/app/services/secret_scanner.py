import re
from dataclasses import dataclass


@dataclass
class SecretFinding:
    secret_type: str
    line_number: int


class SecretScanner:
    PATTERNS = {
        "AWS_ACCESS_KEY": re.compile(
            r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
        ),

        "GITHUB_TOKEN": re.compile(
            r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}"
            r"|github_pat_[A-Za-z0-9_]{40,})\b"
        ),

        "GOOGLE_API_KEY": re.compile(
            r"\bAIza[A-Za-z0-9_-]{35}\b"
        ),

        "PRIVATE_KEY": re.compile(
            r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?"
            r"PRIVATE KEY-----"
        ),

        "DATABASE_URL": re.compile(
            r"(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?)"
            r"://[^/\s:@]+:[^@\s]+@",
            re.IGNORECASE,
        ),

        "HARDCODED_PASSWORD": re.compile(
            r"""(?:password|passwd|pwd)\s*[:=]\s*["'][^"'\n]{6,}["']""",
            re.IGNORECASE,
        ),

        "GENERIC_API_KEY": re.compile(
            r"""(?:api[_-]?key|secret[_-]?key|access[_-]?token)"""
            r"""\s*[:=]\s*["'][A-Za-z0-9_./+=-]{16,}["']""",
            re.IGNORECASE,
        ),
    }

    def scan(self, content: str) -> list[SecretFinding]:
        findings = []

        for line_number, line in enumerate(
            content.splitlines(), start=1
        ):
            for secret_type, pattern in self.PATTERNS.items():
                if pattern.search(line):
                    findings.append(
                        SecretFinding(
                            secret_type=secret_type,
                            line_number=line_number,
                        )
                    )

        return findings

    def contains_secrets(self, content: str) -> bool:
        return bool(self.scan(content))