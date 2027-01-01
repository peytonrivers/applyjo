"""Authenticated immediate-change HTTP endpoints (sandbox only)."""
import logging
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session
from auth import get_current_user_id
from database.database import get_db
from account_service import validate_account_routing_origin
import immediate_plan_change_api as immediate
import plan_change_service as service

logger=logging.getLogger(__name__)
NO_STORE={'Cache-Control':'private, no-store','Pragma':'no-cache'}


class PrivateRoute(APIRoute):
    def get_route_handler(self):
        handler=super().get_route_handler()
        async def private_handler(request):
            try:
                response=await handler(request)
            except HTTPException as exc:
                exc.headers={**(exc.headers or {}),**NO_STORE}
                raise
            response.headers.update(NO_STORE)
            return response
        return private_handler


router=APIRouter(prefix='/subscriptions/change',route_class=PrivateRoute)


def guarded(db,fn):
    try:
        result=fn()
        db.commit()
        return {'success':True,**result}
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        # Avoid traceback/Stripe response logging: payment authentication secrets can be present.
        logger.error('Immediate plan change failed: %s',type(exc).__name__)
        raise HTTPException(502,'Unable to verify subscription change. Check its status before taking further action.') from None


@router.post('/{change_id}/confirm')
def confirm(change_id:UUID, request:Request,
            user_id:str=Depends(get_current_user_id),db:Session=Depends(get_db)):
    validate_account_routing_origin(request=request)
    # Confirmation is the only route permitted to start the original durable operation.
    # Subsequent calls return the existing state; they never replay Subscription.modify.
    def perform():
        service.confirm_immediate_plan_change(db=db,user_id=user_id,change_id=change_id)
        return immediate.local_status(db,user_id,change_id)
    return guarded(db,perform)


@router.get('/{change_id}/status')
def status(change_id:UUID,user_id:str=Depends(get_current_user_id),db:Session=Depends(get_db)):
    # GET performs a local read only. No Stripe reads/mutations or client secrets.
    return guarded(db,lambda:immediate.local_status(db,user_id,change_id))


@router.post('/{change_id}/refresh')
def refresh(change_id:UUID,request:Request,
            user_id:str=Depends(get_current_user_id),db:Session=Depends(get_db)):
    validate_account_routing_origin(request=request)
    # Explicit user action: retrieve/reconcile an existing payment, not start one.
    return guarded(db,lambda:immediate.refresh_status(db,user_id,change_id))


@router.post('/{change_id}/cancel')
def cancel(change_id:UUID,request:Request,
            user_id:str=Depends(get_current_user_id),db:Session=Depends(get_db)):
    validate_account_routing_origin(request=request)
    return guarded(db,lambda:immediate.cancel_unused_authorization(db,user_id,change_id))
