"""
Transfer API Endpoints

Endpoints for:
- Smart redistribution recommendations (registered before /{transfer_id})
- Transfer validation
- Transfer CRUD and workflow (create, approve, reject, dispatch, receive, cancel)
"""

from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import (
    get_db, get_current_user, require_role, NETWORK_WIDE_ROLES,
)
from app.schemas.common import PaginatedResponse, PaginationMeta
from app.models.user import User, UserRole
from app.models.transfer import TransferStatus
from app.schemas.transfer import (
    TransferCreate, TransferResponse, TransferListItem,
    TransferRejectRequest, TransferDispatchRequest,
    TransferReceiveRequest, TransferCancelRequest, TransferCreateResponse,
    TransferValidateRequest, TransferValidateResponse,
    TransferRecommendation, NetworkRecommendationsResponse,
    TransferValidationResponse,
    DonorInfo, RecipientInfo, BatchRecommendation,
)
from app.services.redistribution_service import RedistributionService
from app.core.exceptions import NotFoundError, ValidationError, ConflictError, InsufficientStockError

router = APIRouter()


def get_redistribution_service(db: AsyncSession = Depends(get_db)) -> RedistributionService:
    return RedistributionService(db)


def _handle_domain_error(exc: Exception) -> HTTPException:
    if isinstance(exc, NotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, ConflictError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, (ValidationError, InsufficientStockError)):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


# =========================================================================
# Smart Redistribution Recommendations & Validation (BEFORE /{transfer_id})
# =========================================================================

@router.get(
    "/recommendations",
    response_model=NetworkRecommendationsResponse,
    summary="Get AI redistribution recommendations",
)
async def get_recommendations(
    medicine_id: Optional[UUID] = None,
    risk_threshold: int = Query(40, ge=0, le=100),
    current_user: User = Depends(get_current_user),
    service: RedistributionService = Depends(get_redistribution_service),
):
    recommendations = await service.get_network_recommendations(
        medicine_id=medicine_id,
        risk_threshold=risk_threshold,
    )

    # Filter for hospital-bound roles
    if current_user.role not in NETWORK_WIDE_ROLES and current_user.hospital_id:
        user_hosp = str(current_user.hospital_id)
        recommendations = [
            rec for rec in recommendations
            if rec.donor["hospital_id"] == user_hosp or rec.recipient["hospital_id"] == user_hosp
        ]

    rec_items = [
        TransferRecommendation(
            medicine_id=rec.medicine_id,
            medicine_name=rec.medicine_name,
            donor=DonorInfo(**rec.donor),
            recipient=RecipientInfo(**rec.recipient),
            proposed_transfer_qty=rec.proposed_transfer_qty,
            batches=[BatchRecommendation(**b) for b in rec.batches],
            transport_hours=rec.transport_hours,
            estimated_cost=rec.estimated_cost,
            validation=TransferValidationResponse(
                is_valid=rec.validation.is_valid,
                errors=rec.validation.errors,
                warnings=rec.validation.warnings,
                donor_remaining_stock=rec.validation.donor_remaining_stock,
                donor_protected_requirement=rec.validation.donor_protected_requirement,
                recipient_days_of_supply_after=rec.validation.recipient_days_of_supply_after,
            ),
            rationale=rec.rationale,
            priority=rec.priority,
        )
        for rec in recommendations
    ]

    return NetworkRecommendationsResponse(
        recommendations=rec_items,
        total=len(rec_items),
    )


@router.post(
    "/validate",
    response_model=TransferValidateResponse,
    summary="Validate transfer proposal",
)
async def validate_transfer(
    request: TransferValidateRequest,
    current_user: User = Depends(get_current_user),
    service: RedistributionService = Depends(get_redistribution_service),
):
    validation = await service.validate_transfer(
        from_hospital_id=request.from_hospital_id,
        to_hospital_id=request.to_hospital_id,
        items=[item.model_dump() for item in request.items],
    )

    return TransferValidateResponse(
        is_valid=validation.is_valid,
        errors=validation.errors,
        warnings=validation.warnings,
        donor_remaining_stock=validation.donor_remaining_stock,
        donor_protected_requirement=validation.donor_protected_requirement,
        recipient_days_of_supply_after=validation.recipient_days_of_supply_after,
    )


# =========================================================================
# Transfer CRUD & Workflow
# =========================================================================

@router.post(
    "/",
    response_model=TransferCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create transfer proposal",
)
async def create_transfer(
    transfer_data: TransferCreate,
    current_user: User = Depends(get_current_user),
    service: RedistributionService = Depends(get_redistribution_service),
):
    if current_user.role == UserRole.HOSPITAL_MANAGER:
        if current_user.hospital_id not in [transfer_data.from_hospital_id, transfer_data.to_hospital_id]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Hospital managers can only propose transfers involving their own hospital",
            )
    elif current_user.role not in NETWORK_WIDE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to create transfers",
        )

    transfer, validation = await service.create_transfer_proposal(
        from_hospital_id=transfer_data.from_hospital_id,
        to_hospital_id=transfer_data.to_hospital_id,
        items=[item.model_dump() for item in transfer_data.items],
        priority=transfer_data.priority,
        notes=transfer_data.notes,
        requested_by=current_user.id,
    )

    if not transfer:
        await service.db.rollback()
        return TransferCreateResponse(
            id=UUID("00000000-0000-0000-0000-000000000000"),
            status=TransferStatus.DRAFT,
            validation=TransferValidationResponse(
                is_valid=validation.is_valid,
                errors=validation.errors,
                warnings=validation.warnings,
                donor_remaining_stock=validation.donor_remaining_stock,
                donor_protected_requirement=validation.donor_protected_requirement,
                recipient_days_of_supply_after=validation.recipient_days_of_supply_after,
            ),
            message="Transfer validation failed",
        )

    await service.db.commit()
    return TransferCreateResponse(
        id=transfer.id,
        status=transfer.status,
        validation=TransferValidationResponse(
            is_valid=validation.is_valid,
            errors=validation.errors,
            warnings=validation.warnings,
            donor_remaining_stock=validation.donor_remaining_stock,
            donor_protected_requirement=validation.donor_protected_requirement,
            recipient_days_of_supply_after=validation.recipient_days_of_supply_after,
        ),
        message="Transfer proposal created, pending approval",
    )


@router.get(
    "/",
    response_model=PaginatedResponse[TransferListItem],
    summary="List transfers",
)
async def list_transfers(
    status_filter: Optional[str] = Query(None, alias="status"),
    from_hospital_id: Optional[UUID] = None,
    to_hospital_id: Optional[UUID] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: RedistributionService = Depends(get_redistribution_service),
):
    if current_user.role not in NETWORK_WIDE_ROLES and current_user.hospital_id:
        if from_hospital_id and from_hospital_id != current_user.hospital_id:
            if to_hospital_id != current_user.hospital_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot view transfers unrelated to your hospital",
                )
        if to_hospital_id and to_hospital_id != current_user.hospital_id:
            if from_hospital_id != current_user.hospital_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot view transfers unrelated to your hospital",
                )

    parsed_status = None
    if status_filter:
        try:
            parsed_status = TransferStatus(status_filter.upper())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid status: {status_filter}",
            )

    involved_hosp = (
        current_user.hospital_id
        if current_user.role not in NETWORK_WIDE_ROLES and current_user.hospital_id
        else None
    )
    transfers, total = await service.list_transfers(
        status=parsed_status,
        from_hospital_id=from_hospital_id,
        to_hospital_id=to_hospital_id,
        involved_hospital_id=involved_hosp,
        page=page,
        size=size,
    )

    items = []
    for t in transfers:
        total_qty = sum(item.proposed_quantity for item in t.items)
        items.append(TransferListItem(
            id=t.id,
            proposal_id=t.proposal_id,
            from_hospital_id=t.from_hospital_id,
            from_hospital_name=t.from_hospital.name if t.from_hospital else "Unknown",
            to_hospital_id=t.to_hospital_id,
            to_hospital_name=t.to_hospital.name if t.to_hospital else "Unknown",
            status=t.status,
            priority=t.priority,
            items=[
                {
                    "id": item.id,
                    "medicine_id": item.medicine_id,
                    "medicine_name": item.medicine.generic_name if item.medicine else "Unknown",
                    "batch_id": item.batch_id,
                    "batch_number": item.batch.batch_number if item.batch else None,
                    "batch_expiry_date": item.batch.expiry_date if item.batch else None,
                    "proposed_quantity": item.proposed_quantity,
                    "dispatched_quantity": item.dispatched_quantity,
                    "received_quantity": item.received_quantity,
                }
                for item in t.items
            ],
            total_quantity=total_qty,
            transport_hours=float(t.transport_time_hours) if t.transport_time_hours else None,
            estimated_cost=None,
            requested_by=t.requested_by,
            requested_at=t.requested_at,
            approved_by=t.approved_by,
            approved_at=t.approved_at,
        ))

    return PaginatedResponse(
        data=items,
        meta=PaginationMeta(
            page=page,
            size=size,
            total=total,
            pages=(total + size - 1) // size if total > 0 else 0,
        ),
    )


@router.get(
    "/{transfer_id}",
    response_model=TransferResponse,
    summary="Get transfer details",
)
async def get_transfer(
    transfer_id: UUID,
    current_user: User = Depends(get_current_user),
    service: RedistributionService = Depends(get_redistribution_service),
):
    try:
        transfer = await service.get_transfer(transfer_id)
    except (NotFoundError, ValidationError, ConflictError, InsufficientStockError) as exc:
        raise _handle_domain_error(exc)

    if current_user.role not in NETWORK_WIDE_ROLES and current_user.hospital_id:
        if current_user.hospital_id not in [transfer.from_hospital_id, transfer.to_hospital_id]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: transfer does not involve your hospital",
            )

    total_qty = sum(item.proposed_quantity for item in transfer.items)
    total_dispatched = sum(item.dispatched_quantity for item in transfer.items)
    total_received = sum(item.received_quantity for item in transfer.items)

    return TransferResponse(
        id=transfer.id,
        proposal_id=transfer.proposal_id,
        from_hospital_id=transfer.from_hospital_id,
        from_hospital_name=transfer.from_hospital.name if transfer.from_hospital else "Unknown",
        to_hospital_id=transfer.to_hospital_id,
        to_hospital_name=transfer.to_hospital.name if transfer.to_hospital else "Unknown",
        status=transfer.status,
        priority=transfer.priority,
        items=[
            {
                "id": item.id,
                "medicine_id": item.medicine_id,
                "medicine_name": item.medicine.generic_name if item.medicine else "Unknown",
                "batch_id": item.batch_id,
                "batch_number": item.batch.batch_number if item.batch else None,
                "batch_expiry_date": item.batch.expiry_date if item.batch else None,
                "proposed_quantity": item.proposed_quantity,
                "dispatched_quantity": item.dispatched_quantity,
                "received_quantity": item.received_quantity,
            }
            for item in transfer.items
        ],
        total_quantity=total_qty,
        total_dispatched=total_dispatched,
        total_received=total_received,
        transport_hours=float(transfer.transport_time_hours) if transfer.transport_time_hours else None,
        estimated_cost=None,
        requested_by=transfer.requested_by,
        requested_by_name=transfer.requested_by_user.full_name if transfer.requested_by_user else None,
        approved_by=transfer.approved_by,
        approved_by_name=transfer.approved_by_user.full_name if transfer.approved_by_user else None,
        dispatched_by=transfer.dispatched_by,
        received_by=transfer.received_by,
        requested_at=transfer.requested_at,
        approved_at=transfer.approved_at,
        dispatched_at=transfer.dispatched_at,
        received_at=transfer.received_at,
        transport_time_hours=transfer.transport_time_hours,
        estimated_arrival=transfer.estimated_arrival,
        actual_arrival=transfer.actual_arrival,
        notes=transfer.notes,
        rejection_reason=transfer.rejection_reason,
        created_at=transfer.created_at,
        updated_at=transfer.updated_at,
    )


@router.post(
    "/{transfer_id}/approve",
    response_model=TransferResponse,
    summary="Approve transfer",
)
async def approve_transfer(
    transfer_id: UUID,
    current_user: User = Depends(require_role([UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN, UserRole.HOSPITAL_MANAGER])),
    service: RedistributionService = Depends(get_redistribution_service),
):
    transfer_preview = await service.get_transfer(transfer_id)
    if current_user.role == UserRole.HOSPITAL_MANAGER:
        if current_user.hospital_id != transfer_preview.from_hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Hospital administrators can only approve transfers releasing stock from their own hospital",
            )
    try:
        await service.approve_transfer(transfer_id, current_user.id)
        await service.db.commit()
    except (NotFoundError, ValidationError, ConflictError, InsufficientStockError) as exc:
        await service.db.rollback()
        raise _handle_domain_error(exc)

    return await get_transfer(transfer_id, current_user, service)


@router.post(
    "/{transfer_id}/reject",
    response_model=TransferResponse,
    summary="Reject transfer",
)
async def reject_transfer(
    transfer_id: UUID,
    request: TransferRejectRequest,
    current_user: User = Depends(require_role([UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN, UserRole.HOSPITAL_MANAGER])),
    service: RedistributionService = Depends(get_redistribution_service),
):
    transfer_preview = await service.get_transfer(transfer_id)
    if current_user.role == UserRole.HOSPITAL_MANAGER:
        if current_user.hospital_id not in [transfer_preview.from_hospital_id, transfer_preview.to_hospital_id]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Hospital administrators can only reject transfers involving their own hospital",
            )
    try:
        await service.reject_transfer(
            transfer_id=transfer_id,
            rejected_by=current_user.id,
            rejection_reason=request.rejection_reason,
        )
        await service.db.commit()
    except (NotFoundError, ValidationError, ConflictError, InsufficientStockError) as exc:
        await service.db.rollback()
        raise _handle_domain_error(exc)

    return await get_transfer(transfer_id, current_user, service)


@router.post(
    "/{transfer_id}/dispatch",
    response_model=TransferResponse,
    summary="Dispatch transfer",
)
async def dispatch_transfer(
    transfer_id: UUID,
    request: TransferDispatchRequest = TransferDispatchRequest(),
    current_user: User = Depends(get_current_user),
    service: RedistributionService = Depends(get_redistribution_service),
):
    transfer = await service.get_transfer(transfer_id)

    if current_user.role in [UserRole.HOSPITAL_MANAGER, UserRole.PHARMACY_STAFF]:
        if current_user.hospital_id != transfer.from_hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only donor hospital staff can dispatch",
            )
    elif current_user.role not in NETWORK_WIDE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )

    try:
        await service.dispatch_transfer(
            transfer_id=transfer_id,
            dispatched_items=request.dispatched_items,
            transport_hours=request.transport_hours,
            notes=request.notes,
            dispatched_by=current_user.id,
        )
        await service.db.commit()
    except (NotFoundError, ValidationError, ConflictError, InsufficientStockError) as exc:
        await service.db.rollback()
        raise _handle_domain_error(exc)

    return await get_transfer(transfer_id, current_user, service)


@router.post(
    "/{transfer_id}/receive",
    response_model=TransferResponse,
    summary="Receive transfer",
)
async def receive_transfer(
    transfer_id: UUID,
    request: TransferReceiveRequest = TransferReceiveRequest(),
    current_user: User = Depends(get_current_user),
    service: RedistributionService = Depends(get_redistribution_service),
):
    transfer = await service.get_transfer(transfer_id)

    if current_user.role in [UserRole.HOSPITAL_MANAGER, UserRole.PHARMACY_STAFF]:
        if current_user.hospital_id != transfer.to_hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only recipient hospital staff can confirm receipt",
            )
    elif current_user.role not in NETWORK_WIDE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )

    try:
        await service.receive_transfer(
            transfer_id=transfer_id,
            received_items=request.received_items,
            notes=request.notes,
            received_by=current_user.id,
        )
        await service.db.commit()
    except (NotFoundError, ValidationError, ConflictError, InsufficientStockError) as exc:
        await service.db.rollback()
        raise _handle_domain_error(exc)

    return await get_transfer(transfer_id, current_user, service)


@router.post(
    "/{transfer_id}/cancel",
    response_model=TransferResponse,
    summary="Cancel transfer",
)
async def cancel_transfer(
    transfer_id: UUID,
    request: TransferCancelRequest,
    current_user: User = Depends(get_current_user),
    service: RedistributionService = Depends(get_redistribution_service),
):
    transfer = await service.get_transfer(transfer_id)

    if current_user.role == UserRole.HOSPITAL_MANAGER:
        if current_user.id != transfer.requested_by and current_user.hospital_id not in [transfer.from_hospital_id, transfer.to_hospital_id]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only requester or involved hospital can cancel",
            )
    elif current_user.role not in NETWORK_WIDE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )

    try:
        await service.cancel_transfer(
            transfer_id=transfer_id,
            cancelled_by=current_user.id,
            reason=request.reason,
        )
        await service.db.commit()
    except (NotFoundError, ValidationError, ConflictError, InsufficientStockError) as exc:
        await service.db.rollback()
        raise _handle_domain_error(exc)

    return await get_transfer(transfer_id, current_user, service)
