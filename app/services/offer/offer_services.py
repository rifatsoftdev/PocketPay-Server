from fastapi import BackgroundTasks, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.constants import String
from app.core.logger import app_logger
from app.models import OfferTable
from app.schema import GlobalResponse, OfferCreateRequest, OfferUpdateRequest
from app.utils import TimezoneHelpers
from app.services.admin.admin_verification import AdminVerificationService


class OfferServices:
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def _verify_admin(self) -> None:
        AdminVerificationService(
            db=self.db,
            background_tasks=self.background_tasks,
            request=self.request,
        ).verify_authorization()

    def _offer_to_dict(self, offer: OfferTable) -> dict:
        return {
            "id": offer.id,
            "image_url": offer.image_url,
            "title": offer.title,
            "description": offer.description,
            "target_user": offer.target_user,
            "meta_data": offer.meta_data,
            "created_at": offer.created_at.isoformat() if offer.created_at else None,
            "expires_at": offer.expires_at.isoformat() if offer.expires_at else None,
        }
    
    def create_offer(self, payload: OfferCreateRequest) -> GlobalResponse:
        try:
            self._verify_admin()
            offer = OfferTable(
                image_url=payload.image_url,
                title=payload.title,
                description=payload.description,
                target_user=payload.target_user,
                meta_data=payload.meta_data,
                expires_at=payload.expires_at
            )

            self.db.add(offer)
            self.db.commit()
            self.db.refresh(offer)
            app_logger.info("Offer created: offer_id=%s", offer.id)

            return GlobalResponse(
                success=True,
                message="Offer added successfully",
                data={
                    "offer": self._offer_to_dict(offer)
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Offer creation failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def update_offer(self, payload: OfferUpdateRequest) -> GlobalResponse:
        try:
            self._verify_admin()
            offer = self.db.query(OfferTable).filter(OfferTable.id == payload.offer_id).first()

            if not offer:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Offer not found"
                )

            update_data = payload.model_dump(exclude_unset=True, exclude={"offer_id"})
            if not update_data:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No update data provided"
                )

            for field, value in update_data.items():
                setattr(offer, field, value)

            self.db.commit()
            self.db.refresh(offer)
            app_logger.info("Offer updated: offer_id=%s", offer.id)

            return GlobalResponse(
                success=True,
                message="Offer updated successfully",
                data={
                    "offer": self._offer_to_dict(offer)
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Offer update failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def delete_offer(self, offer_id) -> GlobalResponse:
        try:
            self._verify_admin()
            offer = self.db.query(OfferTable).filter(OfferTable.id == offer_id).first()

            if not offer:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Offer not found"
                )

            self.db.delete(offer)
            self.db.commit()
            app_logger.info("Offer deleted: offer_id=%s", offer_id)

            return GlobalResponse(
                success=True,
                message="Offer deleted successfully",
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Offer deletion failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def get_offer(self, offer_id) -> GlobalResponse:
        try:
            offer = self.db.query(OfferTable).filter(OfferTable.id == offer_id).first()

            if not offer:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Offer not found"
                )
            app_logger.debug("Offer retrieved: offer_id=%s", offer_id)

            return GlobalResponse(
                success=True,
                message="Offer fetched successfully",
                data={
                    "offer": self._offer_to_dict(offer)
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception("Offer retrieval failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def list_offers(self, include_expired: bool) -> GlobalResponse:
        # Logic to list all offers
        try:
            query = self.db.query(OfferTable)

            if not include_expired:
                query = query.filter(OfferTable.expires_at >= TimezoneHelpers.utcnow())

            offers = query.order_by(OfferTable.created_at.desc()).all()
            app_logger.debug("Offer list retrieved: count=%s include_expired=%s", len(offers), include_expired)

            return GlobalResponse(
                success=True,
                message="Offers fetched successfully",
                data={
                    "offers": [self._offer_to_dict(offer) for offer in offers]
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception("Offer list retrieval failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)
