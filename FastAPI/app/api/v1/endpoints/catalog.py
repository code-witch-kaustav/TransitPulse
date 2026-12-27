"""Cities, stops, operators, routes, buses, and dynamic trip search endpoints."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Bus
from app.db.session import get_db
from app.schemas.catalog import CityOut, OperatorOut, RouteOut, StopOut, TripSearchResponse, TripSummaryOut
from app.services import catalog_service

router = APIRouter(tags=["catalog"])


@router.get("/cities", response_model=list[CityOut])
def cities(db: Session = Depends(get_db)):
    return [
        CityOut(city_id=c.city_id, city_name=c.city_name, state=c.state, is_hub=c.is_hub)
        for c in catalog_service.list_cities(db)
    ]


@router.get("/stops", response_model=list[StopOut])
def stops(city_id: str | None = None, db: Session = Depends(get_db)):
    return [
        StopOut(
            stop_id=s.stop_id,
            city_id=s.city_id,
            stop_name=s.stop_name,
            landmark=s.landmark,
            stop_type=s.stop_type,
        )
        for s in catalog_service.list_stops(db, city_id=city_id)
    ]


@router.get("/operators", response_model=list[OperatorOut])
def operators(db: Session = Depends(get_db)):
    return [
        OperatorOut(
            operator_id=o.operator_id,
            operator_code=o.operator_code,
            operator_name=o.operator_name,
            rating=o.rating,
        )
        for o in catalog_service.list_operators(db)
    ]


@router.get("/routes", response_model=list[RouteOut])
def routes(db: Session = Depends(get_db)):
    return catalog_service.list_routes(db)


@router.get("/buses")
def buses(operator_id: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Bus).where(Bus.is_active.is_(True))
    if operator_id:
        stmt = stmt.where(Bus.operator_id == operator_id)
    return [
        {
            "bus_id": b.bus_id,
            "operator_id": b.operator_id,
            "bus_name": b.bus_name,
            "bus_type": b.bus_type,
            "layout_template": b.layout_template,
            "total_seats": b.total_seats,
            "has_upper_deck": b.has_upper_deck,
            "amenities": list(b.amenities or []),
        }
        for b in db.scalars(stmt.order_by(Bus.bus_id)).all()
    ]


@router.get("/trips", response_model=TripSearchResponse)
def search_trips(
    source_city_id: str = Query(..., description="Origin city ID, e.g. CTY-KOL"),
    destination_city_id: str = Query(..., description="Destination city ID, e.g. CTY-DIG"),
    journey_date: date = Query(..., description="Journey date YYYY-MM-DD"),
    bus_type: str | None = None,
    operator_id: str | None = None,
    min_fare: Decimal | None = None,
    max_fare: Decimal | None = None,
    amenity: str | None = None,
    departure_window: str | None = Query(default=None, pattern="^(morning|afternoon|evening|night)$"),
    min_seats: int = Query(default=1, ge=1, le=10),
    sort_by: str = Query(default="departure", pattern="^(departure|arrival|fare|duration)$"),
    db: Session = Depends(get_db),
):
    return catalog_service.search_trips(
        db,
        source_city_id=source_city_id,
        destination_city_id=destination_city_id,
        journey_date=journey_date,
        bus_type=bus_type,
        operator_id=operator_id,
        min_fare=min_fare,
        max_fare=max_fare,
        amenity=amenity,
        departure_window=departure_window,
        min_seats=min_seats,
        sort_by=sort_by,
    )


@router.get("/trips/{trip_id}", response_model=TripSummaryOut)
def trip_detail(trip_id: str, db: Session = Depends(get_db)):
    return catalog_service.get_trip_summary(db, trip_id)
