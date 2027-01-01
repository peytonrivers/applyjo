"""Authenticated sandbox scheduled-change routes; existing immediate routes unchanged."""
import logging
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from auth import get_current_user_id
from database.database import get_db
from account_service import validate_account_routing_origin
from plan_change_service import PlanChangeAuthorizationRequest
import scheduled_plan_change_api as api

logger=logging.getLogger(__name__)
NO_STORE={'Cache-Control':'private, no-store','Pragma':'no-cache'}

class PrivateRoute(APIRoute):
    def get_route_handler(self):
        handler=super().get_route_handler()
        async def private_handler(request):
            try:
                response=await handler(request)
            except RequestValidationError:
                return JSONResponse(status_code=422,content={'detail':'Invalid scheduled change request.'},headers=NO_STORE)
            except HTTPException as exc:
                exc.headers={**(exc.headers or {}),**NO_STORE}
                raise
            response.headers.update(NO_STORE)
            return response
        return private_handler

router=APIRouter(prefix='/subscriptions/change',route_class=PrivateRoute)

def guarded(db,fn):
    try:
        result=fn(); db.commit(); return {'success':True,**result}
    except HTTPException:
        db.rollback(); raise
    except Exception as exc:
        db.rollback(); logger.error('Scheduled change failed: %s',type(exc).__name__)
        raise HTTPException(502,'Unable to verify scheduled change. Check its status before taking further action.') from None

@router.get('/current')
def current(user_id:str=Depends(get_current_user_id),db:Session=Depends(get_db)):
    return guarded(db,lambda:api.current(db,user_id))

@router.get('/{change_id}/scheduled/status')
def status(change_id:UUID,user_id:str=Depends(get_current_user_id),db:Session=Depends(get_db)):
    return guarded(db,lambda:api.local_status(db,user_id,change_id))

@router.post('/{change_id}/scheduled/confirm')
def confirm(change_id:UUID,request:Request,user_id:str=Depends(get_current_user_id),db:Session=Depends(get_db)):
    def perform():
        validate_account_routing_origin(request=request)
        return api.confirm(db,user_id,change_id)
    return guarded(db,perform)

@router.post('/{change_id}/scheduled/refresh')
def refresh(change_id:UUID,request:Request,user_id:str=Depends(get_current_user_id),db:Session=Depends(get_db)):
    def perform():
        validate_account_routing_origin(request=request)
        return api.refresh(db,user_id,change_id)
    return guarded(db,perform)

@router.post('/{change_id}/scheduled/cancel')
def cancel(change_id:UUID,request:Request,user_id:str=Depends(get_current_user_id),db:Session=Depends(get_db)):
    def perform():
        validate_account_routing_origin(request=request)
        return api.cancel(db,user_id,change_id)
    return guarded(db,perform)

@router.post('/{change_id}/scheduled/convert')
def convert(change_id:UUID,payload:PlanChangeAuthorizationRequest,request:Request,user_id:str=Depends(get_current_user_id),db:Session=Depends(get_db)):
    def perform():
        validate_account_routing_origin(request=request)
        return api.convert(db,user_id,change_id,payload)
    return guarded(db,perform)
