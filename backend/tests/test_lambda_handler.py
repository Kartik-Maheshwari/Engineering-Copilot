import json

from lambda_handler import handler


def test_lambda_health():
    event = {
        "version": "2.0",
        "routeKey": "GET /health",
        "rawPath": "/health",
        "rawQueryString": "",
        "headers": {
            "host": "localhost",
        },
        "requestContext": {
            "http": {
                "method": "GET",
                "path": "/health",
                "sourceIp": "127.0.0.1",
            }
        },
        "body": None,
        "pathParameters": None,
        "stageVariables": None,
        "isBase64Encoded": False,
    }

    response = handler(event, {})

    assert response["statusCode"] == 200

    body = json.loads(response["body"])

    assert body == {"status": "ok"}