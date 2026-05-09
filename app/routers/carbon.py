from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import ElectricityData, User, Equipment, Space

router = APIRouter(prefix="/api/carbon", tags=["carbon"])


@router.get("/summary")
def carbon_summary(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    total_electricity = db.scalar(select(func.sum(ElectricityData.tag_value))) or 0
    emission_factor = 0.5703  # tCO2/MWh
    # kWh to MWh is / 1000
    estimated_carbon_emission = round(float(total_electricity) * emission_factor / 1000, 4)
    
    # Space breakdown
    spaces = db.execute(select(Space.name, func.sum(ElectricityData.tag_value))
                       .join(Equipment, Equipment.space_id == Space.id)
                       .join(ElectricityData, ElectricityData.equipment_id == Equipment.id)
                       .group_by(Space.id)).all()
    
    items = []
    for s_name, s_val in spaces:
        items.append({
            "space_name": s_name,
            "electricity": round(float(s_val or 0), 2),
            "carbon": round(float(s_val or 0) * emission_factor / 1000, 4)
        })

    return success(
        {
            "total_electricity": round(float(total_electricity), 2),
            "estimated_carbon_emission": estimated_carbon_emission,
            "emission_factor": emission_factor,
            "unit": "tCO2",
            "items": items,
            "total": len(items),
            "page_size": 20
        }
    )
