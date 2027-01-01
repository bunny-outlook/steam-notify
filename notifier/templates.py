import html
from email.message import EmailMessage
from typing import Any


def format_price(price: float) -> str:
    return f"₹{price:,.2f}"


def _build_text_body(alerts: list[dict[str, Any]]) -> str:
    sections = [
        "Hi, Bunny.\n\n"
        "Your configured game price conditions have been reached!\n"
    ]

    for item in alerts:
        game = item["game"]
        price = item["price_data"]
        reasons = "; ".join(item["reasons"])

        sections.append(
            f"{game['name']} - {price['store']}\n"
            f"Original Price: {format_price(price['original_price'])}\n"
            f"Current Price: {format_price(price['current_price'])}\n"
            f"Discount: {price['discount']}%\n"
            f"Store: {price['url']}\n"
            f"Reasons: {reasons}\n"
        )

    return "\n".join(sections)


def _build_html_body(alerts: list[dict[str, Any]]) -> str:
    html_rows = []

    for item in alerts:
        game = item["game"]
        price = item["price_data"]

        safe_name = html.escape(game["name"])
        safe_store = html.escape(price["store"])
        safe_url = html.escape(price["url"], quote=True)

        html_rows.append(
            f"""
            <tr>
                <td><a href="{safe_url}">{safe_name}</a></td>
                <td>{safe_store}</td>
                <td>{format_price(price['original_price'])}</td>
                <td><strong>{format_price(price['current_price'])}</strong></td>
                <td>{price['discount']}%</td>
            </tr>
            """
        )

    return f"""
    <html>
    <body>
        <p>Hi, Bunny.</p>
        <p>Your configured game price conditions have been reached!</p>
        <table border="1" cellpadding="8" cellspacing="0" style="border-collapse:collapse;">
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


def build_email(
    alerts: list[dict[str, Any]],
    sender: str,
    recipient: str,
) -> EmailMessage:
    count = len(alerts)
    offer_label = "offer" if count == 1 else "offers"

    message = EmailMessage()
    message["Subject"] = f"🎮 Game Price Alert: {count} {offer_label}"
    message["From"] = f"Game Price Tracker <{sender}>"
    message["To"] = recipient

    message.set_content(_build_text_body(alerts))
    message.add_alternative(_build_html_body(alerts), subtype="html")

    return message
