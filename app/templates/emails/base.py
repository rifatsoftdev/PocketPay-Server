# PocketPay-Server/app/templates/emails/base.py

import html

from datetime import datetime

from app.constants import String



def escape(value) -> str:
    """Escape dynamic values before inserting them into HTML."""
    return html.escape(str(value if value is not None else ""), quote=True)


def button(text: str, url: str, color: str = "#1E88E5") -> str:
    if not url:
        return ""

    return f"""
    <div style="text-align:center;margin:25px 0;">
      <a href="{escape(url)}"
         style="display:inline-block;background:{escape(color)};
                color:#ffffff;text-decoration:none;padding:14px 28px;
                border-radius:6px;font-size:16px;font-weight:bold;">
        {escape(text)}
      </a>
    </div>
    """


def info_box(items: dict) -> str:
    rows = "".join(
        f"""
        <p style="margin:8px 0;">
          <strong>{escape(key)}:</strong> {escape(value)}
        </p>
        """
        for key, value in items.items()
    )

    return f"""
    <div style="background:#f1f2f6;padding:18px;border-radius:8px;
                margin:20px 0;text-align:left;font-size:14px;color:#333;">
      {rows}
    </div>
    """


def main_structure(body: str) -> str:
    year = datetime.now().year

    return f"""
    <!DOCTYPE html>
    <html lang="en">
      <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{escape(String.COMPANY_NAME)}</title>
      </head>

      <body style="margin:0;padding:20px 10px;
                   font-family:Arial,sans-serif;background:#f5f6fa;">

        <table role="presentation" align="center" width="100%"
               cellpadding="0" cellspacing="0"
               style="max-width:600px;margin:auto;background:#fff;
                      border-radius:10px;overflow:hidden;">

          <!-- Header -->
          <tr>
            <td style="background:#1E88E5;padding:25px;text-align:center;">
              <img src="{escape(String.COMPANY_LOGO)}"
                   alt="{escape(String.COMPANY_NAME)}"
                   width="120" style="display:block;margin:auto;">
            </td>
          </tr>

          <!-- Email Content -->
          {body}

          <!-- Footer -->
          <tr>
            <td style="background:#f1f2f6;padding:20px;
                       text-align:center;font-size:12px;color:#777;">
              {escape(String.COMPANY_NAME)} |
              {escape(String.COMPANY_ADDRESS)} |
              {escape(String.COMPANY_CONTACT)}
              <br>
              &copy; {escape(String.COMPANY_NAME)} {year}
            </td>
          </tr>

        </table>
      </body>
    </html>
    """


def email_response(title: str, content: str) -> dict:
    return {
        "title": title,
        "body": main_structure(content),
    }


def content_wrapper(content: str) -> str:
    return f"""
    <tr>
      <td style="padding:35px;color:#555;font-size:16px;line-height:1.6;">
        {content}
      </td>
    </tr>
    """


def heading(text: str) -> str:
    return f"""
    <h2 style="color:#333;text-align:center;margin-top:0;">
      {escape(text)}
    </h2>
    """


def paragraph(text: str) -> str:
    return f"""
    <p style="color:#555;font-size:16px;line-height:1.6;">
      {escape(text)}
    </p>
    """


def small_note(text: str) -> str:
    return f"""
    <p style="color:#999;font-size:13px;line-height:1.5;margin-top:25px;">
      {escape(text)}
    </p>
    """
