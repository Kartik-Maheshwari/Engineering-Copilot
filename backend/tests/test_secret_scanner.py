from app.services.secret_scanner import SecretScanner

scanner = SecretScanner()

def test_clean_content():
    content = """
def add(a, b):
    return a + b
"""
    assert scanner.scan(content) == []
    assert scanner.contains_secrets(content) is False

def test_hardcoded_password():
    content = 'password = "fake_test_password"'

    findings = scanner.scan(content)

    assert len(findings) == 1
    assert findings[0].secret_type == "HARDCODED_PASSWORD"
    assert findings[0].line_number == 1

def test_aws_access_key():
    content = "AKIA" + "X" * 16

    findings = scanner.scan(content)

    assert findings[0].secret_type == "AWS_ACCESS_KEY"

def test_github_token():
    content = "ghp_" + "X" * 36

    findings = scanner.scan(content)

    assert findings[0].secret_type == "GITHUB_TOKEN"

def test_private_key():
    content = "-----BEGIN RSA PRIVATE KEY-----"

    findings = scanner.scan(content)

    assert findings[0].secret_type == "PRIVATE_KEY"

def test_database_url():
    content = "postgresql://testuser:fakepassword@localhost/testdb"

    findings = scanner.scan(content)

    assert findings[0].secret_type == "DATABASE_URL"

def test_generic_api_key():
    content = 'api_key = "fake_test_key_123456789"'

    findings = scanner.scan(content)

    assert findings[0].secret_type == "GENERIC_API_KEY"

def test_multiple_secrets():
    content = (
        'password = "fake_test_password"\n'
        + "ghp_" + "X" * 36
    )

    findings = scanner.scan(content)

    assert len(findings) == 2
    assert findings[0].line_number == 1
    assert findings[1].line_number == 2

def test_secret_value_not_returned():
    content = 'password = "fake_test_password"'

    findings = scanner.scan(content)

    assert "fake_test_password" not in str(findings)