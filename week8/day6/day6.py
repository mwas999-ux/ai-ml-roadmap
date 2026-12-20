import re

EMAILS = [
    (
        "PHISH",
        "KRA Refund <refund@kra-secure-claims.example>",
        "URGENT: Your tax refund of KES 48,500 is pending. Verify your PIN within 24 hours or it will be cancelled: http://192.168.5.9/kra/verify",
    ),
    (
        "PHISH",
        "Equity Support <alert@equity-login-check.example>",
        "Your account has been suspended. Click here to confirm your password immediately: http://equity-login-check.example/confirm",
    ),
    (
        "PHISH",
        "HR Payroll <payroll@company-hr.example>",
        "Dear Customer, update your bank details now to receive your salary. http://bit.ly/3xYz12",
    ),
    (
        "SAFE",
        "Wanjiku <wanjiku@mku.example>",
        "Hi Mwangi, the lab session is moved to Thursday 2pm. Bring your laptop.",
    ),
    (
        "SAFE",
        "GitHub <noreply@github.example>",
        "A new commit was pushed to mwas999-ux/ai-ml-roadmap. View it here: https://github.example/mwas999-ux/ai-ml-roadmap",
    ),
    (
        "SAFE",
        "Safaricom <info@safaricom.example>",
        "Your monthly statement is ready. Log in to the official app to view it.",
    ),
]

URGENT = ["urgent", "immediately", "within 24 hours", "suspended", "cancelled", "now"]
ASKS = ["password", "pin", "verify", "confirm", "bank details", "click here"]
SHORTENERS = ["bit.ly", "tinyurl", "t.co"]


def features(sender, body):
    text = body.lower()
    urls = re.findall(r"https?://[^\s]+", body)
    return {
        "n_urls": len(urls),
        "url_has_ip": int(
            any(re.match(r"https?://\d+\.\d+\.\d+\.\d+", u) for u in urls)
        ),
        "url_shortener": int(any(s in u for u in urls for s in SHORTENERS)),
        "urgent_words": sum(w in text for w in URGENT),
        "asks_credentials": sum(w in text for w in ASKS),
        "generic_greeting": int("dear customer" in text),
        "body_length": len(body),
    }


header = f"{'label':<6}{'urls':>5}{'ip':>4}{'short':>6}{'urgent':>7}{'asks':>5}{'generic':>8}{'len':>5}  sender"
print(header)
for label, sender, body in EMAILS:
    f = features(sender, body)
    print(
        f"{label:<6}{f['n_urls']:>5}{f['url_has_ip']:>4}{f['url_shortener']:>6}{f['urgent_words']:>7}"
        f"{f['asks_credentials']:>5}{f['generic_greeting']:>8}{f['body_length']:>5}  {sender[:30]}"
    )
