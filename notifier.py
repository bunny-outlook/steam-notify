
import html
import smtplib

from email.message import EmailMessage

from config import (
    EMAIL_USERNAME,
    EMAIL_PASSWORD,
    EMAIL_TO,
    SMTP_HOST,
    SMTP_PORT,
    REQUEST_TIMEOUT
)


# ============================================================
# VALIDATE EMAIL CONFIGURATION
# ============================================================

def validate_email_config():

    if not EMAIL_USERNAME:
        raise RuntimeError("EMAIL_USERNAME is missing")

    if not EMAIL_PASSWORD:
        raise RuntimeError("EMAIL_PASSWORD is missing")

    if not EMAIL_TO:
        raise RuntimeError("EMAIL_TO is missing")


# ============================================================
# PRICE FORMATTING
# ============================================================

def format_price(price):

    return f"₹{price:,.2f}"


# ============================================================
# BUILD EMAIL
# ============================================================

def build_email(alerts):

    count = len(alerts)

    subject = (
        f"🎮 Game Price Alert: {count} "
        f"{'offer' if count == 1 else 'offers'}"
    )

    text_body = (
        "Hi, Bunny.\n\n"
        "Your configured game price conditions "
        "have been reached!\n\n"
    )

    html_rows = []

    for item in alerts:

        game = item["game"]
        price = item["price_data"]

        text_body += (
            f"{game['name']} - {price['store']}\n"
            f"Original Price: "
            f"{format_price(price['original_price'])}\n"
            f"Current Price: "
            f"{format_price(price['current_price'])}\n"
            f"Discount: {price['discount']}%\n"
            f"Store: {price['url']}\n"
            f"Reasons: {'; '.join(item['reasons'])}\n\n"
        )

        safe_name = html.escape(game["name"])
        safe_store = html.escape(price["store"])

        safe_url = html.escape(
            price["url"],
            quote=True
        )

        html_rows.append(f"""
            <tr>
                <td>
                    <a href="{safe_url}">
                        {safe_name}
                    </a>
                </td>

                <td>{safe_store}</td>

                <td>
                    {format_price(price['original_price'])}
                </td>

                <td>
                    <strong>
                        {format_price(price['current_price'])}
                    </strong>
                </td>

                <td>{price['discount']}%</td>
            </tr>
        """)

    html_body = f"""
    <html>
    <body>

        <p>Hi, Bunny.</p>

        <p>
            Your configured game price conditions
            have been reached!
        </p>

        <table
            border="1"
            cellpadding="8"
            cellspacing="0"
            style="border-collapse:collapse;"
        >

            <thead>
                <tr>
                    <th>Game</th>
                    <th>Store</th>
                    <th>Original Price</th>
                    <th>Current Price</th>
                    <th>Discount</th>
                </tr>
            </thead>

            <tbody>
                {''.join(html_rows)}
            </tbody>

        </table>

        <p>Happy gaming! 🎮</p>

    </body>
    </html>
    """

    message = EmailMessage()

    message["Subject"] = subject

    message["From"] = (
        f"Game Price Tracker <{EMAIL_USERNAME}>"
    )

    message["To"] = EMAIL_TO

    message.set_content(text_body)

    message.add_alternative(
        html_body,
        subtype="html"
    )

    return message


# ============================================================
# SEND EMAIL
# ============================================================

def send_email(alerts):

    if not alerts:
        return

    validate_email_config()

    message = build_email(alerts)

    with smtplib.SMTP_SSL(
        SMTP_HOST,
        SMTP_PORT,
        timeout=REQUEST_TIMEOUT
    ) as smtp:

        smtp.login(
            EMAIL_USERNAME,
            EMAIL_PASSWORD
        )

        smtp.send_message(message)

    print("Email sent successfully.")
