from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, date

# Add parent directory to sys.path to import app modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import select, func, text
from app.db.session import SessionLocal, engine
from app.db.base import Base
from app.core.security import hash_password
from app.models.entities import (
    User, Role, UserRole, Space, EnergyType, EnergyRate, EnergyRateDetail,
    EquipmentTree, Equipment, Tag, ElectricityData, RepairOrder,
    RepairWorkOrder, MaintenancePlan
)

def clear_db(db):
    print("Clearing all tables...")
    # Bypass constraints
    if "mysql" in str(engine.url):
        db.execute(text("SET FOREIGN_KEY_CHECKS = 0;"))
    elif "sqlite" in str(engine.url):
        db.execute(text("PRAGMA foreign_keys = OFF;"))
        
    meta = Base.metadata
    for table in reversed(meta.sorted_tables):
        db.execute(table.delete())
    
    if "mysql" in str(engine.url):
        db.execute(text("SET FOREIGN_KEY_CHECKS = 1;"))
    elif "sqlite" in str(engine.url):
        db.execute(text("PRAGMA foreign_keys = ON;"))
        
    db.commit()

def populate():
    db = SessionLocal()
    try:
        clear_db(db)
        
        print("1. Creating Users and Roles...")
        admin = User(username="admin", password_hash=hash_password("admin123"), real_name="系统管理员")
        demo = User(username="demo", password_hash=hash_password("demo123"), real_name="演示用户")
        db.add_all([admin, demo])
        db.flush()
        
        roles = [
            Role(code="admin", name="超级管理员", remark="拥有所有系统权限"),
            Role(code="operator", name="值班员", remark="负责日常数据监测"),
            Role(code="maintainer", name="维修工", remark="处理工单与巡检"),
        ]
        db.add_all(roles)
        db.flush()
        
        db.add_all([
            UserRole(user_id=admin.id, role_id=roles[0].id),
            UserRole(user_id=demo.id, role_id=roles[1].id),
        ])
        
        print("2. Creating Complex Space Hierarchy...")
        park = Space(name="智慧物联产业园", remark="示范性智慧园区") # id 1
        db.add(park)
        db.flush()
        
        builds = [Space(name=f"{i}号楼", parent_id=park.id) for i in range(1, 4)]
        db.add_all(builds)
        db.flush()
        
        # Floors for Building 1
        floors = [Space(name=f"{i}层", parent_id=builds[0].id) for i in range(1, 6)]
        db.add_all(floors)
        db.flush()
        
        # Sections for Workshop (Building 2)
        sections = [
            Space(name="注塑车间", parent_id=builds[1].id),
            Space(name="组装中心", parent_id=builds[1].id),
            Space(name="物流仓库", parent_id=builds[1].id),
        ]
        db.add_all(sections)
        db.flush()
        
        print("3. Creating Energy Types and Rates...")
        types = [
            EnergyType(code="electricity", name="电能", unit="kWh"),
            EnergyType(code="water", name="自来水", unit="m³"),
            EnergyType(code="gas", name="天然气", unit="m³"),
            EnergyType(code="steam", name="工业蒸汽", unit="t")
        ]
        db.add_all(types)
        db.flush()
        
        r1 = EnergyRate(name="工业分时电价", energy_type_code="electricity", unit="kWh")
        r2 = EnergyRate(name="阶梯水价", energy_type_code="water", unit="m³")
        db.add_all([r1, r2])
        db.flush()
        
        db.add_all([
            EnergyRateDetail(rate_id=r1.id, period_type="valley", start_time="00:00", end_time="08:00", price=0.35),
            EnergyRateDetail(rate_id=r1.id, period_type="flat", start_time="08:00", end_time="11:00", price=0.70),
            EnergyRateDetail(rate_id=r1.id, period_type="peak", start_time="11:00", end_time="15:00", price=1.10),
            EnergyRateDetail(rate_id=r1.id, period_type="flat", start_time="15:00", end_time="19:00", price=0.70),
            EnergyRateDetail(rate_id=r1.id, period_type="peak", start_time="19:00", end_time="22:00", price=1.10),
            EnergyRateDetail(rate_id=r1.id, period_type="valley", start_time="22:00", end_time="23:59", price=0.35),
            EnergyRateDetail(rate_id=r2.id, period_type="flat", start_time="00:00", end_time="23:59", price=4.50),
        ])
        
        print("4. Creating Equipment System...")
        trees = [
            EquipmentTree(name="变配电系统"),
            EquipmentTree(name="中央空调系统"),
            EquipmentTree(name="工艺冷却水系统"),
            EquipmentTree(name="核心制造设备")
        ]
        db.add_all(trees)
        db.flush()
        
        eq_data = [
            ("PD-MAIN-001", "1号总变压器", trees[0].id, park.id, "running", "变电站A"),
            ("PD-LV-001", "办公楼低压柜", trees[0].id, builds[0].id, "running", "1B配电室"),
            ("AC-CHILLER-01", "1号螺杆机组", trees[1].id, builds[0].id, "running", "楼顶机房"),
            ("AC-PUMP-01", "冷/热水循环泵", trees[1].id, builds[0].id, "running", "楼顶机房"),
            ("PROD-MOLD-01", "海天注塑机#1", trees[3].id, sections[0].id, "running", "A区"),
            ("PROD-MOLD-02", "海天注塑机#2", trees[3].id, sections[0].id, "fault", "A区"),
            ("PROD-MOLD-03", "海天注塑机#3", trees[3].id, sections[0].id, "maintenance", "A区"),
            ("PROD-ASSM-01", "自动组装线", trees[3].id, sections[1].id, "running", "B1"),
            ("PV-INV-101", "100KW逆变器", trees[3].id, park.id, "running", "楼顶"),
        ]
        
        equips = []
        for c, n, t, s, st, l in eq_data:
            e = Equipment(code=c, name=n, equipment_tree_id=t, space_id=s, status=st, location=l)
            db.add(e)
            equips.append(e)
        db.flush()
        
        tags = []
        for e in equips:
            # Electricity tag for all
            t1 = Tag(code=f"{e.code}-P", name=f"{e.name}功率", tag_type="electricity", unit="kW", equipment_id=e.id)
            t2 = Tag(code=f"{e.code}-KWH", name=f"{e.name}电量", tag_type="electricity", unit="kWh", equipment_id=e.id)
            db.add_all([t1, t2])
            tags.append(t2)
        db.flush()
        
        print("5. Generating High-Density Electricity Data (Last 30 Days)...")
        now = datetime.now()
        start = now - timedelta(days=30)
        
        data_rows = []
        for i in range(30 * 24 + 1):
            ts = start + timedelta(hours=i)
            if ts > now: break
            
            for e, t in zip(equips, tags):
                # Pattern Logic
                hour = ts.hour
                base = 2.0
                if "MAIN" in e.code: base = 100.0
                elif "CHILLER" in e.code: base = 30.0
                elif "PROD" in e.code: base = 15.0
                
                # Active hours (8-18)
                mult = 2.5 if 8 <= hour <= 18 else 0.4
                if e.status != "running": mult = 0.1
                
                val = round(base * mult + (i % 5)*0.5, 2)
                
                data_rows.append(ElectricityData(
                    tag_id=t.id, tag_name=t.name,
                    equipment_id=e.id, equipment_name=e.name,
                    log_time=ts, tag_value=val,
                    year=ts.year, month=ts.month, day=ts.strftime("%Y-%m-%d"),
                    time=ts.strftime("%H:%M:%S"), year_month=ts.strftime("%Y-%m"),
                    week=int(ts.strftime("%W")), day_of_week=ts.isoweekday()
                ))
                
                if len(data_rows) >= 1000:
                    db.add_all(data_rows)
                    db.commit()
                    data_rows = []
        
        if data_rows:
            db.add_all(data_rows)
            db.commit()
            
        print("6. Creating Maintenance & Operations Data...")
        db.add_all([
            RepairOrder(order_no="WO-202404001", title="设备定期巡检", equipment_id=equips[0].id, space_id=equips[0].space_id, status="completed", reported_at=now-timedelta(days=10), completed_at=now-timedelta(days=10), reported_by="admin"),
            RepairOrder(order_no="WO-202404002", title="逆变器风扇故障", equipment_id=equips[-1].id, space_id=equips[-1].space_id, status="pending", reported_at=now-timedelta(hours=12), reported_by="demo", priority="high"),
            RepairWorkOrder(code="RW-001", title="紧急抢修-控制板烧毁", equipment_id=equips[5].id, status="in_progress", priority="emergency", assignee="张师傅", planned_date=date.today()),
            MaintenancePlan(code="MP-001", name="半年度深度保养", equipment_id=equips[2].id, cycle_days=180, assignee="李工")
        ])
        db.commit()
        
        print("Done! Database is now packed with data.")
        
    except Exception as e:
        print(f"FAILED: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    populate()
