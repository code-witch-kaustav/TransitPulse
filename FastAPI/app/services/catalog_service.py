"""Dynamic catalog, route listing, and trip search services backed by Neon."""

from __future__ import annotations

from datetime import date, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError, NotFoundError
from app.db.models import Bus, City, Operator, Route, Stop, Trip, TripSeat
from app.repositories.seats import release_expired_holds
from app.schemas.catalog import RouteOut, TripSearchResponse, TripSummaryOut

IST = timezone(timedelta(hours=5, minutes=30))


def list_cities(db: Session) -> list[City]:
    return list(db.scalars(select(City).order_by(City.is_hub.desc(), City.city_name.asc())).all())


def list_stops(db: Session, city_id: str | None = None) -> list[Stop]:
    stmt = select(Stop).where(Stop.is_active.is_(True))
    if city_id:
        stmt = stmt.where(Stop.city_id == city_id)
    return list(db.scalars(stmt.order_by(Stop.city_id, Stop.stop_name)).all())


def list_operators(db: Session) -> list[Operator]:
    return list(
        db.scalars(
            select(Operator)
            .where(Operator.is_active.is_(True))
            .order_by(Operator.rating.desc(), Operator.operator_name.asc())
        ).all()
    )


def list_routes(db: Session) -> list[RouteOut]:
    cities = {c.city_id: c.city_name for c in db.scalars(select(City)).all()}
    routes = list(
        db.scalars(
            select(Route).where(Route.is_active.is_(True)).order_by(Route.route_code)
        ).all()
    )
    stats_rows = db.execute(
        select(
            Trip.route_id,
            func.min(Trip.base_fare),
            func.count(Trip.trip_id),
        )
        .where(Trip.trip_status == "SCHEDULED")
        .group_by(Trip.route_id)
    ).all()
    stats = {r[0]: (r[1], int(r[2])) for r in stats_rows}

    out: list[RouteOut] = []
    for rt in routes:
        min_fare, cnt = stats.get(rt.route_id, (None, 0))
        out.append(
            RouteOut(
                route_id=rt.route_id,
                route_code=rt.route_code,
                source_city_id=rt.source_city_id,
                source_city_name=cities.get(rt.source_city_id, rt.source_city_id),
                destination_city_id=rt.destination_city_id,
                destination_city_name=cities.get(rt.destination_city_id, rt.destination_city_id),
                source_stop_id=rt.source_stop_id,
                destination_stop_id=rt.destination_stop_id,
                distance_km=rt.distance_km,
                estimated_duration_minutes=rt.estimated_duration_minutes,
                min_fare=min_fare,
                upcoming_trips_count=cnt,
            )
        )
    return out


def search_trips(
    db: Session,
    *,
    source_city_id: str,
    destination_city_id: str,
    journey_date: date,
    bus_type: str | None = None,
    operator_id: str | None = None,
    min_fare: Decimal | None = None,
    max_fare: Decimal | None = None,
    amenity: str | None = None,
    departure_window: str | None = None,
    min_seats: int = 1,
    sort_by: str = "departure",
) -> TripSearchResponse:
    if source_city_id == destination_city_id:
        raise AppError(
            "INVALID_ROUTE",
            "Source and destination cities must be different.",
            status_code=422,
        )

    # Release expired temporary holds safely before reporting availability
    if release_expired_holds(db):
        db.commit()

    cities = {c.city_id: c.city_name for c in db.scalars(select(City)).all()}
    if source_city_id not in cities or destination_city_id not in cities:
        raise NotFoundError("CITY_NOT_FOUND", "Unknown source or destination city ID.")

    stmt = (
        select(Trip, Route, Bus, Operator)
        .join(Route, Route.route_id == Trip.route_id)
        .join(Bus, Bus.bus_id == Trip.bus_id)
        .join(Operator, Operator.operator_id == Trip.operator_id)
        .where(
            Route.source_city_id == source_city_id,
            Route.destination_city_id == destination_city_id,
            Route.is_active.is_(True),
            Trip.journey_date == journey_date,
            Trip.trip_status == "SCHEDULED",
            Bus.is_active.is_(True),
            Operator.is_active.is_(True),
        )
    )
    if bus_type:
        stmt = stmt.where(Bus.bus_type == bus_type)
    if operator_id:
        stmt = stmt.where(Operator.operator_id == operator_id)

    rows = db.execute(stmt).all()
    if not rows:
        return TripSearchResponse(
            source_city_id=source_city_id,
            destination_city_id=destination_city_id,
            journey_date=journey_date,
            total=0,
            trips=[],
        )

    trip_ids = [t.trip_id for t, _, _, _ in rows]
    seat_stats_rows = db.execute(
        select(
            TripSeat.trip_id,
            func.count(TripSeat.trip_seat_id),
            func.count(TripSeat.trip_seat_id).filter(TripSeat.seat_status == "AVAILABLE"),
            func.min(TripSeat.fare_amount),
            func.max(TripSeat.fare_amount),
        )
        .where(TripSeat.trip_id.in_(trip_ids))
        .group_by(TripSeat.trip_id)
    ).all()
    seat_stats = {r[0]: (int(r[1]), int(r[2]), r[3], r[4]) for r in seat_stats_rows}

    results: list[TripSummaryOut] = []
    for trip, route, bus, op in rows:
        total_seats, avail_seats, min_s_fare, max_s_fare = seat_stats.get(
            trip.trip_id, (bus.total_seats, 0, trip.base_fare, trip.base_fare)
        )
        if avail_seats < min_seats:
            continue
        if min_fare is not None and min_s_fare < min_fare:
            continue
        if max_fare is not None and min_s_fare > max_fare:
            continue
        if amenity and amenity.lower() not in {a.lower() for a in (bus.amenities or [])}:
            continue
        if departure_window:
            dep_hr = trip.departure_time.astimezone(IST).hour
            if departure_window == "morning" and not (5 <= dep_hr < 12):
                continue
            if departure_window == "afternoon" and not (12 <= dep_hr < 17):
                continue
            if departure_window == "evening" and not (17 <= dep_hr < 21):
                continue
            if departure_window == "night" and not (dep_hr >= 21 or dep_hr < 5):
                continue

        dur = int((trip.arrival_time - trip.departure_time).total_seconds() // 60)
        results.append(
            TripSummaryOut(
                trip_id=trip.trip_id,
                route_id=route.route_id,
                source_city_id=route.source_city_id,
                source_city_name=cities[route.source_city_id],
                destination_city_id=route.destination_city_id,
                destination_city_name=cities[route.destination_city_id],
                operator_id=op.operator_id,
                operator_name=op.operator_name,
                operator_rating=op.rating,
                bus_id=bus.bus_id,
                bus_name=bus.bus_name,
                bus_type=bus.bus_type,
                layout_template=bus.layout_template,
                has_upper_deck=bus.has_upper_deck,
                amenities=list(bus.amenities or []),
                journey_date=trip.journey_date,
                departure_time=trip.departure_time,
                arrival_time=trip.arrival_time,
                duration_minutes=dur,
                base_fare=trip.base_fare,
                min_seat_fare=min_s_fare,
                max_seat_fare=max_s_fare,
                currency=trip.currency.strip(),
                trip_status=trip.trip_status,
                total_seats=total_seats,
                available_seats=avail_seats,
                boarding_points=list(trip.boarding_points or []),
                dropping_points=list(trip.dropping_points or []),
            )
        )

    if sort_by == "fare":
        results.sort(key=lambda x: x.min_seat_fare)
    elif sort_by == "arrival":
        results.sort(key=lambda x: x.arrival_time)
    elif sort_by == "duration":
        results.sort(key=lambda x: x.duration_minutes)
    else:
        results.sort(key=lambda x: x.departure_time)

    return TripSearchResponse(
        source_city_id=source_city_id,
        destination_city_id=destination_city_id,
        journey_date=journey_date,
        total=len(results),
        trips=results,
    )


def get_trip_summary(db: Session, trip_id: str) -> TripSummaryOut:
    row = db.execute(
        select(Trip, Route, Bus, Operator)
        .join(Route, Route.route_id == Trip.route_id)
        .join(Bus, Bus.bus_id == Trip.bus_id)
        .join(Operator, Operator.operator_id == Trip.operator_id)
        .where(Trip.trip_id == trip_id)
    ).first()
    if row is None:
        raise NotFoundError("TRIP_NOT_FOUND", f"Trip {trip_id} was not found.")
    trip, route, bus, op = row
    cities = {c.city_id: c.city_name for c in db.scalars(select(City)).all()}
    total_seats, avail_seats, min_s_fare, max_s_fare = db.execute(
        select(
            func.count(TripSeat.trip_seat_id),
            func.count(TripSeat.trip_seat_id).filter(TripSeat.seat_status == "AVAILABLE"),
            func.min(TripSeat.fare_amount),
            func.max(TripSeat.fare_amount),
        ).where(TripSeat.trip_id == trip_id)
    ).one()
    dur = int((trip.arrival_time - trip.departure_time).total_seconds() // 60)
    return TripSummaryOut(
        trip_id=trip.trip_id,
        route_id=route.route_id,
        source_city_id=route.source_city_id,
        source_city_name=cities.get(route.source_city_id, route.source_city_id),
        destination_city_id=route.destination_city_id,
        destination_city_name=cities.get(route.destination_city_id, route.destination_city_id),
        operator_id=op.operator_id,
        operator_name=op.operator_name,
        operator_rating=op.rating,
        bus_id=bus.bus_id,
        bus_name=bus.bus_name,
        bus_type=bus.bus_type,
        layout_template=bus.layout_template,
        has_upper_deck=bus.has_upper_deck,
        amenities=list(bus.amenities or []),
        journey_date=trip.journey_date,
        departure_time=trip.departure_time,
        arrival_time=trip.arrival_time,
        duration_minutes=dur,
        base_fare=trip.base_fare,
        min_seat_fare=min_s_fare or trip.base_fare,
        max_seat_fare=max_s_fare or trip.base_fare,
        currency=trip.currency.strip(),
        trip_status=trip.trip_status,
        total_seats=int(total_seats),
        available_seats=int(avail_seats),
        boarding_points=list(trip.boarding_points or []),
        dropping_points=list(trip.dropping_points or []),
    )
