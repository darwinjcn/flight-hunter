from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database.session import Base

class Route(Base):
    __tablename__ = "routes"
    
    id = Column(Integer, primary_key=True)
    origin = Column(String(3), nullable=False)   # IATA: CCS, MAD, BOG
    destination = Column(String(3), nullable=False)
    active = Column(Boolean, default=True)
    
    prices = relationship("Price", back_populates="route")
    
    __table_args__ = (
        Index("idx_route", "origin", "destination"),
    )

class Price(Base):
    __tablename__ = "prices"
    
    id = Column(Integer, primary_key=True)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    source = Column(String(50), nullable=False)    # serpapi (google flights)
    price_usd = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    departure_date = Column(DateTime, nullable=False)
    return_date = Column(DateTime)
    airline = Column(String(50))
    flight_number = Column(String(20))
    raw_data = Column(JSONB)                       # Respuesta cruda
    captured_at = Column(DateTime, default=datetime.utcnow)
    is_anomaly = Column(Boolean, default=False)
    anomaly_score = Column(Float)
    
    route = relationship("Route", back_populates="prices")
    
    __table_args__ = (
        Index("idx_price_route_date", "route_id", "departure_date"),
        Index("idx_price_captured", "captured_at"),
    )

class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True)
    price_id = Column(Integer, ForeignKey("prices.id"))
    alert_type = Column(String(30))   # error_fare, price_drop, trend
    message = Column(String(500))
    sent_to = Column(String(100))     # telegram, email
    sent_at = Column(DateTime, default=datetime.utcnow)
    acknowledged = Column(Boolean, default=False)
