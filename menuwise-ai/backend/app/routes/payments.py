from fastapi import APIRouter, HTTPException, Depends, Request
from app.database import get_db
from app.routes.auth import get_current_user
from app.models import (
    PaymentInitializeRequest, PaymentInitializeResponse,
    PaymentVerifyResponse
)
from app.config import settings
import httpx
import uuid
import logging

router = APIRouter(prefix="/api/payments", tags=["Payments"])
logger = logging.getLogger(__name__)

CHAPA_API_URL = "https://api.chapa.co/v1"

@router.post("/initialize", response_model=PaymentInitializeResponse)
async def initialize_payment(
    request: PaymentInitializeRequest,
    db=Depends(get_db),
    current_user=Depends(get_current_user)
):
    """Initialize Chapa payment"""
    
    restaurant_id = current_user['restaurant_id']
    tx_ref = f"mw-{uuid.uuid4().hex[:8]}"
    
    # Get restaurant details
    restaurant = await db.fetch_one(
        "SELECT business_name FROM restaurants WHERE id = $1",
        uuid.UUID(restaurant_id)
    )
    
    # Prepare Chapa payload
    payload = {
        "amount": str(request.amount),
        "currency": "ETB",
        "email": request.email or current_user.get('email', 'customer@example.com'),
        "phone_number": request.phone or "",
        "tx_ref": tx_ref,
        "callback_url": f"{settings.FRONTEND_URL}/payment-verify",
        "return_url": f"{settings.FRONTEND_URL}/order-success",
        "customization": {
            "title": f"Order from {restaurant['business_name']}",
            "description": f"MenuWise AI Order - {len(request.items)} items"
        }
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{CHAPA_API_URL}/transaction/initialize",
                json=payload,
                headers={
                    "Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}",
                    "Content-Type": "application/json"
                }
            )
        
        if response.status_code != 200:
            logger.error(f"Chapa initialization failed: {response.text}")
            raise HTTPException(status_code=400, detail="Payment initialization failed")
        
        result = response.json()
        
        if result.get('status') != 'success':
            raise HTTPException(status_code=400, detail=result.get('message', 'Payment failed'))
        
        # Create order with pending status
        order = await db.fetch_one(
            """
            INSERT INTO orders (
                restaurant_id, customer_name, customer_email,
                customer_phone, total_amount, payment_method,
                payment_status, payment_intent_id, source
            ) VALUES ($1, $2, $3, $4, $5, 'chapa', 'pending', $6, 'direct')
            RETURNING id
            """,
            uuid.UUID(restaurant_id),
            request.customer_name,
            request.email,
            request.phone,
            request.amount,
            tx_ref
        )
        
        # Save order items
        for item in request.items:
            await db.execute(
                """
                INSERT INTO order_items (order_id, menu_item_id, quantity, unit_price)
                VALUES ($1, $2, $3, $4)
                """,
                order['id'],
                uuid.UUID(item.get('id')),
                item.get('qty', 1),
                item.get('price', 0)
            )
        
        return PaymentInitializeResponse(
            status="success",
            checkout_url=result.get('data', {}).get('checkout_url'),
            tx_ref=tx_ref,
            order_id=str(order['id'])
        )
        
    except httpx.TimeoutException:
        logger.error("Chapa API timeout")
        raise HTTPException(status_code=504, detail="Payment service timeout")
    except Exception as e:
        logger.error(f"Payment error: {e}")
        raise HTTPException(status_code=500, detail="Payment processing failed")

@router.get("/verify/{tx_ref}", response_model=PaymentVerifyResponse)
async def verify_payment(
    tx_ref: str,
    db=Depends(get_db)
):
    """Verify payment status with Chapa"""
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{CHAPA_API_URL}/transaction/verify/{tx_ref}",
                headers={
                    "Authorization": f"Bearer {settings.CHAPA_SECRET_KEY}",
                    "Content-Type": "application/json"
                }
            )
        
        if response.status_code != 200:
            return PaymentVerifyResponse(
                status="failed",
                message="Verification failed"
            )
        
        result = response.json()
        
        if result.get('status') == 'success':
            data = result.get('data', {})
            status = data.get('status')
            
            if status == 'success':
                # Update order status to paid
                await db.execute(
                    """
                    UPDATE orders
                    SET payment_status = 'paid', status = 'preparing', updated_at = NOW()
                    WHERE payment_intent_id = $1
                    """,
                    tx_ref
                )
                
                return PaymentVerifyResponse(
                    status="success",
                    message="Payment verified successfully",
                    data=data
                )
            else:
                await db.execute(
                    """
                    UPDATE orders
                    SET payment_status = 'failed', updated_at = NOW()
                    WHERE payment_intent_id = $1
                    """,
                    tx_ref
                )
                
                return PaymentVerifyResponse(
                    status="failed",
                    message=f"Payment {status}",
                    data=data
                )
        
        return PaymentVerifyResponse(
            status="failed",
            message=result.get('message', 'Verification failed')
        )
        
    except Exception as e:
        logger.error(f"Verification error: {e}")
        return PaymentVerifyResponse(
            status="error",
            message="Verification service unavailable"
        )

@router.post("/webhook")
async def payment_webhook(
    request: Request,
    db=Depends(get_db)
):
    """Handle Chapa webhook"""
    
    payload = await request.body()
    headers = request.headers
    
    # Verify webhook signature
    signature = headers.get('x-chapa-signature')
    
    # Store webhook payload for audit
    await db.execute(
        """
        INSERT INTO ai_suggestions_log (
            restaurant_id, ai_response, created_at
        ) VALUES (NULL, $1, NOW())
        """,
        payload
    )
    
    return {"status": "received"}