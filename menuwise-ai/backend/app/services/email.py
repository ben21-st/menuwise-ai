import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings
import logging

logger = logging.getLogger(__name__)

async def send_order_confirmation(
    email: str,
    order_number: str,
    items: list,
    total: float,
    restaurant_name: str
):
    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning("SMTP not configured, skipping email")
        return
    
    subject = f"Order Confirmation #{order_number} - {restaurant_name}"
    
    items_html = ""
    for item in items:
        items_html += f"<li>{item.get('name', 'Item')} x{item.get('qty', 1)} - ${item.get('price', 0):.2f}</li>"
    
    html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: #2563EB; padding: 20px; text-align: center; color: white; border-radius: 8px 8px 0 0;">
            <h1>Order Confirmed!</h1>
        </div>
        <div style="padding: 20px; border: 1px solid #E5E7EB; border-radius: 0 0 8px 8px;">
            <h2>Order #{order_number}</h2>
            <p>Thank you for your order from <strong>{restaurant_name}</strong>.</p>
            <h3>Order Details:</h3>
            <ul>{items_html}</ul>
            <p style="font-size: 20px; font-weight: bold; color: #2563EB;">Total: ${total:.2f}</p>
            <p style="color: #6B7280; font-size: 14px; margin-top: 20px;">
                Your order is being prepared. You'll receive updates as it progresses.
            </p>
            <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 20px 0;">
            <p style="color: #6B7280; font-size: 12px;">Powered by MenuWise AI</p>
        </div>
    </body>
    </html>
    """
    
    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = settings.SMTP_USER
    msg['To'] = email
    msg.attach(MIMEText(html, 'html'))
    
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
            logger.info(f"Order confirmation email sent to {email}")
    except Exception as e:
        logger.error(f"Failed to send email: {e}")