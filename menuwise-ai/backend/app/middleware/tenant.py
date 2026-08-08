from fastapi import Request, HTTPException, status

async def set_tenant_context(request: Request, call_next):
    restaurant_id = getattr(request.state, 'restaurant_id', None)
    
    if restaurant_id:
        request.state.db_tenant = restaurant_id
    
    response = await call_next(request)
    return response

async def get_current_restaurant_id(request: Request):
    restaurant_id = getattr(request.state, 'restaurant_id', None)
    if not restaurant_id:
        raise HTTPException(status_code=401, detail="Restaurant context not set")
    return restaurant_id