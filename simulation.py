"""
Elektrikli Araç Şarj İstasyonu Simülasyonu
AC/DC şarj üniteleri, kuyruktan vazgeçme, saatlik yoğunluk senaryosu,
rezervasyon sistemi ile kapsamlı simülasyon motoru.
"""

import simpy
import random
import time
import threading
import math
from dataclasses import dataclass, asdict, field
from typing import List, Dict, Optional


# ─── Araç Tipleri ve Batarya Kapasiteleri ───
VEHICLE_TYPES = {
    "Sedan":    {"battery_min": 40, "battery_max": 60,  "emoji": "🚗"},
    "SUV":      {"battery_min": 60, "battery_max": 85,  "emoji": "🚙"},
    "Ticari":   {"battery_min": 80, "battery_max": 100, "emoji": "🚐"},
    "Hatchback":{"battery_min": 30, "battery_max": 50,  "emoji": "🚗"},
    "Pickup":   {"battery_min": 70, "battery_max": 110, "emoji": "🛻"},
}

# ─── Şarj Ünitesi Tipleri ───
CHARGER_TYPES = {
    "AC": {
        "power_min_kw": 7,
        "power_max_kw": 24,
        "cost_per_kwh": 4.50,   # TL/kWh
        "efficiency": 0.88,
        "label": "AC",
        "icon": "🔌",
        "color": "#00b0ff",
    },
    "DC": {
        "power_min_kw": 50,
        "power_max_kw": 350,
        "cost_per_kwh": 8.75,   # TL/kWh
        "efficiency": 0.92,
        "label": "DC",
        "icon": "⚡",
        "color": "#00e676",
    },
}

# ─── Saatlik Yoğunluk Senaryosu (0-23 saat) ───
# Çarpan: 1.0 = normal, < 1.0 = sakin, > 1.0 = yoğun
HOURLY_TRAFFIC = {
    0: 0.15, 1: 0.10, 2: 0.08, 3: 0.05, 4: 0.08, 5: 0.20,
    6: 0.40, 7: 0.65, 8: 0.85, 9: 0.70, 10: 0.60, 11: 0.75,
    12: 1.00, 13: 0.90, 14: 0.70, 15: 0.65, 16: 0.80, 17: 1.20,
    18: 1.40, 19: 1.30, 20: 1.10, 21: 0.85, 22: 0.55, 23: 0.30,
}

QUEUE_ABANDON_TIMEOUT = 20.0  # dakika


@dataclass
class VehicleRecord:
    vehicle_id: int
    vehicle_type: str
    battery_capacity_kwh: float
    arrival_battery_pct: float
    target_battery_pct: float = 80.0
    priority: int = 3
    arrival_time: float = 0.0
    charge_start_time: float = 0.0
    charge_end_time: float = 0.0
    wait_time: float = 0.0
    charge_duration: float = 0.0
    energy_delivered_kwh: float = 0.0
    cost_tl: float = 0.0
    charger_type: str = ""
    charger_id: int = 0
    status: str = "arriving"
    has_reservation: bool = False
    reservation_time: float = 0.0
    abandoned: bool = False
    abandon_time: float = 0.0

    def to_dict(self):
        return asdict(self)


@dataclass
class ChargerUnit:
    unit_id: int
    charger_type: str  # "AC" or "DC"
    power_kw: float
    busy: bool = False
    current_vehicle: Optional[dict] = None
    progress: float = 0.0
    total_energy_delivered: float = 0.0
    total_vehicles_served: int = 0

    def to_dict(self):
        return {
            "unit_id": self.unit_id,
            "charger_type": self.charger_type,
            "power_kw": self.power_kw,
            "busy": self.busy,
            "current_vehicle": self.current_vehicle,
            "progress": self.progress,
            "total_energy_delivered": round(self.total_energy_delivered, 1),
            "total_vehicles_served": self.total_vehicles_served,
        }


@dataclass
class Reservation:
    reservation_id: int
    vehicle_type: str
    preferred_charger_type: str  # "AC" or "DC"
    reserved_time: float  # simülasyon dakikası
    battery_pct: float
    status: str = "active"  # active, used, expired, cancelled

    def to_dict(self):
        return asdict(self)


class ChargingStation:
    def __init__(self, num_ac=2, num_dc=3, ac_power_kw=22, dc_power_kw=150,
                 arrival_interval=5, sim_duration_hours=8,
                 speed_multiplier=5.0, start_hour=6):
        self.num_ac = num_ac
        self.num_dc = num_dc
        self.ac_power_kw = ac_power_kw
        self.dc_power_kw = dc_power_kw
        self.arrival_interval = arrival_interval
        self.sim_duration_minutes = sim_duration_hours * 60
        self.speed_multiplier = speed_multiplier
        self.start_hour = start_hour

        self.env: Optional[simpy.Environment] = None
        self.ac_resource: Optional[simpy.PriorityResource] = None
        self.dc_resource: Optional[simpy.PriorityResource] = None
        self.running = False
        self.paused = False
        self.vehicle_counter = 0
        self.reservation_counter = 0

        self.vehicles: List[VehicleRecord] = []
        self.abandoned_vehicles: List[VehicleRecord] = []
        self.reservations: List[Reservation] = []
        self.charger_units: List[ChargerUnit] = []
        self.events: List[dict] = []
        self.event_lock = threading.Lock()
        self.hourly_arrivals: Dict[int, int] = {}
        self.hourly_departures: Dict[int, int] = {}

        self.stats = {
            "total_served": 0,
            "total_arrived": 0,
            "total_abandoned": 0,
            "current_queue_ac": 0,
            "current_queue_dc": 0,
            "avg_wait": 0.0,
            "max_wait": 0.0,
            "utilization_ac": 0.0,
            "utilization_dc": 0.0,
            "current_time": 0.0,
            "current_hour": 0,
            "sim_duration": 0.0,
            "charger_states": [],
            "over_15_min_count": 0,
            "total_revenue_tl": 0.0,
            "total_energy_kwh": 0.0,
            "active_reservations": 0,
            "traffic_multiplier": 1.0,
        }

    def _init_charger_units(self):
        self.charger_units = []
        uid = 1
        for i in range(self.num_ac):
            self.charger_units.append(ChargerUnit(
                unit_id=uid, charger_type="AC", power_kw=self.ac_power_kw
            ))
            uid += 1
        for i in range(self.num_dc):
            self.charger_units.append(ChargerUnit(
                unit_id=uid, charger_type="DC", power_kw=self.dc_power_kw
            ))
            uid += 1

    def _get_current_hour(self):
        if self.env is None:
            return self.start_hour
        sim_minutes = self.env.now
        return (self.start_hour + int(sim_minutes // 60)) % 24

    def _get_traffic_multiplier(self):
        hour = self._get_current_hour()
        return HOURLY_TRAFFIC.get(hour, 1.0)

    def _get_priority(self, battery_pct: float, has_reservation: bool) -> int:
        if has_reservation:
            return 0
        if battery_pct < 10:
            return 1
        elif battery_pct < 20:
            return 2
        elif battery_pct < 30:
            return 3
        else:
            return 4

    def _calc_charge_time(self, capacity_kwh, current_pct, target_pct, power_kw, efficiency):
        energy_needed = (target_pct - current_pct) / 100.0 * capacity_kwh
        if power_kw <= 0:
            return 999
        charge_time_hours = energy_needed / (power_kw * efficiency)
        return max(1, charge_time_hours * 60)

    def _generate_vehicle(self, has_reservation=False) -> VehicleRecord:
        self.vehicle_counter += 1
        vtype = random.choice(list(VEHICLE_TYPES.keys()))
        vinfo = VEHICLE_TYPES[vtype]
        capacity = random.uniform(vinfo["battery_min"], vinfo["battery_max"])
        arrival_pct = random.uniform(5, 45)
        priority = self._get_priority(arrival_pct, has_reservation)
        return VehicleRecord(
            vehicle_id=self.vehicle_counter,
            vehicle_type=vtype,
            battery_capacity_kwh=round(capacity, 1),
            arrival_battery_pct=round(arrival_pct, 1),
            target_battery_pct=random.choice([80.0, 90.0, 100.0]),
            priority=priority,
            has_reservation=has_reservation,
        )

    def _push_event(self, event_type, data):
        with self.event_lock:
            self.events.append({
                "type": event_type,
                "time": round(self.env.now, 1) if self.env else 0,
                "hour": self._get_current_hour(),
                "data": data,
                "timestamp": time.time(),
            })

    def _choose_charger_type(self, vehicle: VehicleRecord):
        if vehicle.has_reservation:
            res = next((r for r in self.reservations
                        if r.status == "active"
                        and r.vehicle_type == vehicle.vehicle_type), None)
            if res:
                res.status = "used"
                return res.preferred_charger_type

        if vehicle.arrival_battery_pct < 15:
            return "DC"
        elif vehicle.battery_capacity_kwh > 70:
            return "DC" if random.random() < 0.7 else "AC"
        else:
            return random.choice(["AC", "DC"])

    def _find_charger_unit(self, charger_type):
        for cu in self.charger_units:
            if cu.charger_type == charger_type and not cu.busy:
                return cu
        return None

    def _update_charger_unit(self, unit_id, busy, vehicle_dict=None, progress=0):
        for cu in self.charger_units:
            if cu.unit_id == unit_id:
                cu.busy = busy
                cu.current_vehicle = vehicle_dict
                cu.progress = progress
                return

    def _vehicle_process(self, env, vehicle):
        vehicle.arrival_time = env.now
        vehicle.status = "waiting"
        self.vehicles.append(vehicle)

        hour = self._get_current_hour()
        self.hourly_arrivals[hour] = self.hourly_arrivals.get(hour, 0) + 1

        charger_type = self._choose_charger_type(vehicle)
        vehicle.charger_type = charger_type
        ctype_info = CHARGER_TYPES[charger_type]

        resource = self.dc_resource if charger_type == "DC" else self.ac_resource
        power_kw = self.dc_power_kw if charger_type == "DC" else self.ac_power_kw

        self._push_event("vehicle_arrived", {
            "vehicle": vehicle.to_dict(),
            "charger_type": charger_type,
        })
        self._update_stats()

        with resource.request(priority=vehicle.priority) as req:
            result = yield req | env.timeout(QUEUE_ABANDON_TIMEOUT)

            if req not in result:
                # Kuyruktan vazgeçti
                vehicle.status = "abandoned"
                vehicle.abandoned = True
                vehicle.abandon_time = env.now
                vehicle.wait_time = round(env.now - vehicle.arrival_time, 1)
                self.abandoned_vehicles.append(vehicle)
                self._push_event("vehicle_abandoned", {
                    "vehicle": vehicle.to_dict(),
                    "wait_time": vehicle.wait_time,
                })
                self._update_stats()
                return

            vehicle.charge_start_time = env.now
            vehicle.wait_time = round(env.now - vehicle.arrival_time, 1)
            vehicle.status = "charging"

            charge_time = self._calc_charge_time(
                vehicle.battery_capacity_kwh,
                vehicle.arrival_battery_pct,
                vehicle.target_battery_pct,
                power_kw,
                ctype_info["efficiency"],
            )
            vehicle.charge_duration = round(charge_time, 1)

            energy = (vehicle.target_battery_pct - vehicle.arrival_battery_pct) / 100.0 * vehicle.battery_capacity_kwh
            vehicle.energy_delivered_kwh = round(energy, 1)
            vehicle.cost_tl = round(energy * ctype_info["cost_per_kwh"], 2)

            cu = self._find_charger_unit(charger_type)
            if cu:
                vehicle.charger_id = cu.unit_id
                cu.busy = True
                cu.current_vehicle = vehicle.to_dict()

            self._push_event("charge_started", {
                "vehicle": vehicle.to_dict(),
                "charger_type": charger_type,
                "power_kw": power_kw,
            })
            self._update_stats()

            yield env.timeout(charge_time)

            vehicle.charge_end_time = env.now
            vehicle.status = "done"

            if cu:
                cu.busy = False
                cu.current_vehicle = None
                cu.progress = 0
                cu.total_energy_delivered += vehicle.energy_delivered_kwh
                cu.total_vehicles_served += 1

            dep_hour = self._get_current_hour()
            self.hourly_departures[dep_hour] = self.hourly_departures.get(dep_hour, 0) + 1

            self._push_event("charge_completed", {
                "vehicle": vehicle.to_dict(),
                "charger_type": charger_type,
            })
            self._update_stats()

    def _vehicle_generator(self, env):
        while True:
            traffic_mult = self._get_traffic_multiplier()
            adjusted_interval = self.arrival_interval / max(traffic_mult, 0.05)
            interval = random.expovariate(1.0 / adjusted_interval)
            yield env.timeout(max(0.5, interval))
            if not self.running:
                break
            has_res = False
            active_res = [r for r in self.reservations if r.status == "active"]
            if active_res and random.random() < 0.3:
                has_res = True
            vehicle = self._generate_vehicle(has_reservation=has_res)
            env.process(self._vehicle_process(env, vehicle))

    def _reservation_generator(self, env):
        while True:
            yield env.timeout(random.uniform(15, 45))
            if not self.running:
                break
            if random.random() < 0.4:
                self.reservation_counter += 1
                vtype = random.choice(list(VEHICLE_TYPES.keys()))
                pref = random.choice(["AC", "DC"])
                future_time = env.now + random.uniform(10, 60)
                res = Reservation(
                    reservation_id=self.reservation_counter,
                    vehicle_type=vtype,
                    preferred_charger_type=pref,
                    reserved_time=round(future_time, 1),
                    battery_pct=round(random.uniform(5, 30), 1),
                )
                self.reservations.append(res)
                self._push_event("reservation_created", {
                    "reservation": res.to_dict(),
                })

    def _update_stats(self):
        served = [v for v in self.vehicles if v.status == "done"]
        waiting = [v for v in self.vehicles if v.status == "waiting"]
        charging = [v for v in self.vehicles if v.status == "charging"]
        abandoned = [v for v in self.vehicles if v.status == "abandoned"]

        waiting_ac = [v for v in waiting if v.charger_type == "AC"]
        waiting_dc = [v for v in waiting if v.charger_type == "DC"]

        wait_times = [v.wait_time for v in served]
        avg_wait = sum(wait_times) / len(wait_times) if wait_times else 0
        max_wait = max(wait_times) if wait_times else 0
        over_15 = sum(1 for w in wait_times if w > 15)

        charger_states = []
        for cu in self.charger_units:
            if cu.busy and cu.current_vehicle:
                cv = cu.current_vehicle
                v_match = next((v for v in charging if v.vehicle_id == cv.get("vehicle_id")), None)
                if v_match and v_match.charge_duration > 0:
                    elapsed = self.env.now - v_match.charge_start_time
                    progress = min(100, (elapsed / v_match.charge_duration) * 100)
                    cu.progress = round(progress, 1)
                    cu.current_vehicle = v_match.to_dict()
                charger_states.append(cu.to_dict())
            else:
                cu.progress = 0
                charger_states.append(cu.to_dict())

        total_revenue = sum(v.cost_tl for v in served)
        total_energy = sum(v.energy_delivered_kwh for v in served)

        ac_busy = sum(v.charge_duration for v in served if v.charger_type == "AC")
        dc_busy = sum(v.charge_duration for v in served if v.charger_type == "DC")
        now = max(self.env.now, 1) if self.env else 1
        util_ac = min(100, ac_busy / (self.num_ac * now) * 100) if self.num_ac > 0 else 0
        util_dc = min(100, dc_busy / (self.num_dc * now) * 100) if self.num_dc > 0 else 0

        active_res = len([r for r in self.reservations if r.status == "active"])

        self.stats.update({
            "total_served": len(served),
            "total_arrived": len(self.vehicles),
            "total_abandoned": len(abandoned),
            "current_queue_ac": len(waiting_ac),
            "current_queue_dc": len(waiting_dc),
            "current_queue": len(waiting),
            "avg_wait": round(avg_wait, 1),
            "max_wait": round(max_wait, 1),
            "utilization_ac": round(util_ac, 1),
            "utilization_dc": round(util_dc, 1),
            "utilization": round((util_ac * self.num_ac + util_dc * self.num_dc) /
                                  max(self.num_ac + self.num_dc, 1), 1),
            "current_time": round(self.env.now, 1) if self.env else 0,
            "current_hour": self._get_current_hour(),
            "sim_duration": self.sim_duration_minutes,
            "charger_states": charger_states,
            "over_15_min_count": over_15,
            "over_15_min_pct": round(over_15 / len(served) * 100 if served else 0, 1),
            "waiting_vehicles": [v.to_dict() for v in waiting],
            "abandoned_vehicles": [v.to_dict() for v in abandoned[-20:]],
            "charging_count": len(charging),
            "total_revenue_tl": round(total_revenue, 2),
            "total_energy_kwh": round(total_energy, 1),
            "active_reservations": active_res,
            "traffic_multiplier": round(self._get_traffic_multiplier(), 2),
            "hourly_arrivals": dict(self.hourly_arrivals),
            "hourly_departures": dict(self.hourly_departures),
            "reservations": [r.to_dict() for r in self.reservations[-10:]],
        })

    def run_simulation(self):
        self.env = simpy.Environment()
        self.ac_resource = simpy.PriorityResource(self.env, capacity=self.num_ac) if self.num_ac > 0 else None
        self.dc_resource = simpy.PriorityResource(self.env, capacity=self.num_dc) if self.num_dc > 0 else None
        self.running = True
        self.paused = False
        self.vehicle_counter = 0
        self.reservation_counter = 0
        self.vehicles = []
        self.abandoned_vehicles = []
        self.reservations = []
        self.events = []
        self.hourly_arrivals = {}
        self.hourly_departures = {}
        self._init_charger_units()

        self.env.process(self._vehicle_generator(self.env))
        self.env.process(self._reservation_generator(self.env))

        step = 1.0
        while self.env.now < self.sim_duration_minutes and self.running:
            if self.paused:
                time.sleep(0.1)
                continue
            target = min(self.env.now + step, self.sim_duration_minutes)
            self.env.run(until=target)
            self._update_stats()
            if self.speed_multiplier > 0:
                delay = max(0.02, min(2.0, step / self.speed_multiplier))
                time.sleep(delay)

        self.running = False
        self._update_stats()

    def stop(self):
        self.running = False

    def pause(self):
        self.paused = not self.paused

    def get_events_since(self, idx):
        with self.event_lock:
            return self.events[idx:]

    def get_snapshot(self):
        self._update_stats()
        return {"stats": self.stats.copy(), "running": self.running, "paused": self.paused}

    def add_reservation(self, vehicle_type, charger_type, time_offset=30):
        self.reservation_counter += 1
        future_time = (self.env.now if self.env else 0) + time_offset
        res = Reservation(
            reservation_id=self.reservation_counter,
            vehicle_type=vehicle_type,
            preferred_charger_type=charger_type,
            reserved_time=round(future_time, 1),
            battery_pct=round(random.uniform(5, 30), 1),
        )
        self.reservations.append(res)
        if self.env:
            self._push_event("reservation_created", {"reservation": res.to_dict()})
        return res.to_dict()


def run_optimization(num_chargers_range=(1, 10), dc_power_kw=150, ac_power_kw=22,
                     num_ac=2, arrival_interval=5, sim_duration_hours=8, runs_per_config=3):
    results = []
    for n in range(num_chargers_range[0], num_chargers_range[1] + 1):
        waits_all = []
        over15_list = []
        abandoned_list = []
        for _ in range(runs_per_config):
            st = ChargingStation(
                num_ac=num_ac, num_dc=n, ac_power_kw=ac_power_kw,
                dc_power_kw=dc_power_kw, arrival_interval=arrival_interval,
                sim_duration_hours=sim_duration_hours, speed_multiplier=9999
            )
            env = simpy.Environment()
            st.env = env
            st.ac_resource = simpy.PriorityResource(env, capacity=max(num_ac, 1))
            st.dc_resource = simpy.PriorityResource(env, capacity=n)
            st.running = True
            st._init_charger_units()
            env.process(st._vehicle_generator(env))
            env.run(until=sim_duration_hours * 60)
            st.running = False
            st._update_stats()
            served = [v for v in st.vehicles if v.status == "done"]
            abandoned = [v for v in st.vehicles if v.status == "abandoned"]
            w = [v.wait_time for v in served]
            waits_all.extend(w)
            over15_list.append(sum(1 for x in w if x > 15))
            abandoned_list.append(len(abandoned))

        avg_w = sum(waits_all) / len(waits_all) if waits_all else 0
        max_w = max(waits_all) if waits_all else 0
        avg_o15 = sum(over15_list) / len(over15_list)
        avg_abn = sum(abandoned_list) / len(abandoned_list)
        total_v = len(waits_all) // runs_per_config

        results.append({
            "num_dc_chargers": n,
            "num_ac_chargers": num_ac,
            "avg_wait": round(avg_w, 1),
            "max_wait": round(max_w, 1),
            "avg_over_15": round(avg_o15, 1),
            "avg_abandoned": round(avg_abn, 1),
            "total_vehicles": total_v,
            "meets_target": avg_w <= 15 and max_w <= 30,
        })

    optimal = None
    for r in results:
        if r["meets_target"]:
            optimal = r["num_dc_chargers"]
            break

    return {"results": results, "optimal_dc_chargers": optimal,
            "target": "Ortalama bekleme <= 15 dk, Maksimum bekleme <= 30 dk"}
