"""
chatbot.py
Python port of the front-end `getBotReply()` / `buildCodingAnswer()` /
`codeSampleFor()` / `detectCodeTopic()` functions found in
bookorbit-dashboard_7_.html. Same regex intents, same canned answers,
so the API-driven chat behaves identically to the original in-browser
mock assistant.
"""

import re

CODE_SAMPLES = {
    "javascript": {
        "lang": "javascript",
        "code": (
            "function calculateDiscount(price, percent) {\n"
            "  const discount = price * (percent / 100);\n"
            "  return +(price - discount).toFixed(2);\n"
            "}\n\n"
            "// Example: 15% off a \u20b9499 book\n"
            "console.log(calculateDiscount(499, 15)); // 424.15"
        ),
    },
    "python": {
        "lang": "python",
        "code": (
            "def calculate_discount(price: float, percent: float) -> float:\n"
            "    discount = price * (percent / 100)\n"
            "    return round(price - discount, 2)\n\n"
            "# Example: 15% off a book priced at 499\n"
            "print(calculate_discount(499, 15))  # 424.15"
        ),
    },
    "sql": {
        "lang": "sql",
        "code": (
            "SELECT b.title, b.author, SUM(o.quantity) AS units_sold\n"
            "FROM books b\n"
            "JOIN order_items o ON o.book_id = b.id\n"
            "GROUP BY b.id\n"
            "ORDER BY units_sold DESC\n"
            "LIMIT 5;"
        ),
    },
    "html": {
        "lang": "html",
        "code": (
            '<button class="primary-btn" onclick="addToCart(\'book-101\')">\n'
            '  <i class="fa-solid fa-cart-plus"></i> Add to Cart\n'
            "</button>"
        ),
    },
    "css": {
        "lang": "css",
        "code": (
            ".book-card {\n"
            "  display: flex;\n"
            "  flex-direction: column;\n"
            "  border-radius: 12px;\n"
            "  box-shadow: var(--shadow-sm);\n"
            "  transition: transform 0.2s ease;\n"
            "}\n"
            ".book-card:hover {\n"
            "  transform: translateY(-4px);\n"
            "}"
        ),
    },
    "react": {
        "lang": "jsx",
        "code": (
            "function BookCard({ title, author, price }) {\n"
            "  return (\n"
            '    <div className="book-card">\n'
            "      <h4>{title}</h4>\n"
            "      <p>by {author}</p>\n"
            "      <span>\u20b9{price}</span>\n"
            "    </div>\n"
            "  );\n"
            "}"
        ),
    },
}


def detect_code_topic(t):
    if re.search(r"python", t):
        return "python"
    if re.search(r"\bsql\b|database|query", t):
        return "sql"
    if re.search(r"react|jsx|component", t):
        return "react"
    if re.search(r"\bhtml\b", t):
        return "html"
    if re.search(r"\bcss\b|style(sheet)?", t):
        return "css"
    return "javascript"


def code_sample_for(topic):
    return CODE_SAMPLES.get(topic, CODE_SAMPLES["javascript"])


def build_coding_answer(t):
    topic = detect_code_topic(t)
    sample = code_sample_for(topic)
    return (
        "Here's how I'd approach this:\n\n"
        "1. **Understand the goal** \u2014 pin down the exact input and output you need.\n"
        "2. **Break it into small steps** \u2014 handle one piece of logic at a time instead of one big block.\n"
        "3. **Write the core logic** \u2014 keep it readable, name variables for what they hold.\n"
        "4. **Test with a real example** \u2014 run it against sample data before wiring it into the app.\n\n"
        "Here's a working example:\n\n"
        f"```{sample['lang']}\n{sample['code']}\n```\n\n"
        "Want me to adapt this to a specific function, file, or a different language?"
    )


def get_bot_reply(raw_text):
    t = (raw_text or "").lower().strip()

    # Greetings
    if re.match(r"^(hi|hey|hello|yo|hii+)\b", t):
        return (
            "Hey! I'm your store assistant. Ask me about bestsellers, orders, "
            "discounts, staff, reports \u2014 or a coding question and I'll walk "
            "through the process and give you a code sample."
        )

    # Coding / technical questions
    if re.search(
        r"\b(code|function|script|program|debug|bug|error|algorithm|javascript|"
        r"python|html|css|sql|react|api|regex|loop|array|variable)\b",
        t,
    ):
        return build_coding_answer(t)

    # Store domain: bestsellers / recommendations
    if re.search(r"best ?seller|trending|popular|recommend", t):
        return (
            "**\U0001f4c8 Current top performers:**\n\n"
            "1. **Atomic Habits** \u2014 James Clear \u2014 steady #1 for 6 weeks running\n"
            "2. **The Alchemist** \u2014 Paulo Coelho \u2014 strong repeat-buyer rate\n"
            "3. **Sapiens** \u2014 Yuval Noah Harari \u2014 spiking with the \"curious\" mood segment\n\n"
            "Want me to break this down by genre or by store location?"
        )

    # Orders
    if re.search(r"order|delivery|shipment|dispatch", t):
        return (
            "**\U0001f4e6 Orders overview:**\n\n"
            "1. Check *Orders* tab for status: pending, dispatched, or delivered.\n"
            "2. Pending orders older than 24h are flagged red for follow-up.\n"
            "3. Use *Create New Order* to log a manual/phone order.\n\n"
            "Tell me an order ID if you want its exact status."
        )

    # Returns / refunds
    if re.search(r"return|refund|exchange", t):
        return (
            "**\u21a9\ufe0f Returns process:**\n\n"
            "1. Confirm the item is within the 7-day return window.\n"
            "2. Check the book's condition against the return checklist.\n"
            "3. Log it under *Orders \u2192 Returns* to trigger the refund automatically.\n\n"
            "Let me know the order number and I can check its eligibility."
        )

    # Discounts / coupons
    if re.search(r"discount|coupon|offer|sale", t):
        return (
            "**\U0001f3f7\ufe0f Discounts:**\n\n"
            "1. Go to *Discounts* to view active coupon nodes.\n"
            "2. Use *Generate Coupon Node* to create a new code with a % or flat discount.\n"
            "3. Set an expiry date so it doesn't run indefinitely.\n\n"
            "Want a fresh coupon generated now?"
        )

    # Inventory / stock
    if re.search(r"stock|inventory|out of stock|low stock", t):
        return (
            "**\U0001f4da Inventory status:**\n\n"
            "1. The *Books* tab shows live stock counts per title.\n"
            "2. Titles under 5 units are flagged as low stock.\n"
            "3. Use *Append Book Entry* to restock or add a new title.\n\n"
            "Want me to list titles currently low on stock?"
        )

    # Staff
    if re.search(r"staff|employee|team member", t):
        return (
            "**\U0001f465 Staff:**\n\n"
            "1. The *Staff* tab lists all active accounts and roles.\n"
            "2. Admins can add, deactivate, or reassign roles from there.\n"
            "3. Login activity per staff member shows in *Reports*.\n\n"
            "Want me to pull up a specific staff member's activity?"
        )

    # Reports / analytics
    if re.search(r"report|analytics|revenue|sales figure", t):
        return (
            "**\U0001f4ca Reports:**\n\n"
            "1. The *Reports* tab covers revenue, top titles, and traffic by day.\n"
            "2. Export as CSV for deeper analysis outside the dashboard.\n"
            "3. Filter by date range to compare periods.\n\n"
            "Want a quick summary of this month vs last month?"
        )

    # Fallback
    return (
        "Good question. Here's how I'd tackle it:\n\n"
        "1. **Clarify the goal** \u2014 what outcome are you after?\n"
        "2. **Check the relevant tab** \u2014 Books, Orders, Discounts, Staff, or Reports usually has the data.\n"
        "3. **Ask me to go deeper** \u2014 I can pull specific numbers or write code if this is a technical task.\n\n"
        "Could you tell me a bit more about what you're trying to do?"
    )
