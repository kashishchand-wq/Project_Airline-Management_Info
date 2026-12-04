import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from aircraft import Aircraft, PrintAircraft, PrintAircrafts, LoadAircrafts, SaveAircrafts, LoadAircraftsWithPositions
from flight import Flight, PrintFlight, TimeToMinutes, FlightDuration, LoadFlights
from airport import Airport, PrintAirport, LoadAirports

class Airline:
    def __init__(self, name, fleet, operations, airports=None):
        self.name = name
        self.fleet = fleet
        self.operations = operations
        self.airports = airports if airports is not None else []

def MinutesToTime(total_minutes):
    total_minutes = int(total_minutes) % (24 * 60)
    hours = total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours:02d}:{minutes:02d}"

def LoadCosts(filename="costs.txt"):
    costs = {
        "TICKET": 120.0,
        "SALARY": 1500.0,
        "FUELPERMINUTE": 18.5
    }
    try:
        with open(filename, "r", encoding="utf-8") as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 2:
                    key = parts[0].upper()
                    if key in costs:
                        try:
                            costs[key] = float(parts[1])
                        except ValueError:
                            pass
    except FileNotFoundError:
        pass
    return costs

def LoadAirlineFromFolder(folder_path, position_variant="A"):
    airline_name = os.path.basename(os.path.normpath(folder_path))
    ac_file = os.path.join(folder_path, "Aircrafts.txt")
    pos_file = os.path.join(folder_path, f"AircraftInitialPositions_{position_variant.upper()}.txt")
    ops_file = os.path.join(folder_path, "Operations.txt")
    ap_file = os.path.join(folder_path, "Airports.txt")

    fleet = LoadAircraftsWithPositions(ac_file, pos_file)
    operations = LoadFlights(ops_file)
    airports = LoadAirports(ap_file)

    return Airline(airline_name, fleet, operations, airports)

def PrintAirline(airline):
    print("=" * 25)
    print("Name: ", airline.name)
    print("=" * 25)

    print("Fleet: ")
    for aircraft in airline.fleet:
        PrintAircraft(aircraft)
        print("-" * 20)

    print("Operations: ")
    for flight in airline.operations:
        PrintFlight(flight)
        print("-" * 20)

    print("Airports: ")
    for airport in airline.airports:
        PrintAirport(airport)
        print("-" * 20)

def AssignAircraftsA(airline):
    assigned_flights = []
    unassigned_flights = []
    used_callsigns = set()

    for flight in airline.operations:
        assigned = False
        for aircraft in airline.fleet:
            if (aircraft.callsign not in used_callsigns and
                    aircraft.location == flight.DepartureAirport and
                    aircraft.capacity >= flight.Passangers):
                assigned_flights.append((flight, aircraft))
                used_callsigns.add(aircraft.callsign)
                assigned = True
                break

        if not assigned:
            unassigned_flights.append(flight)

    return assigned_flights, unassigned_flights

def AssignAircraftsB(airline):
    assigned_flights = []
    unassigned_flights = []

    aircraft_status = {}
    for aircraft in airline.fleet:
        aircraft_status[aircraft.callsign] = {
            "flights_count": 0,
            "current_location": aircraft.location,
            "available_from": 0
        }

    sorted_flights = sorted(airline.operations, key=lambda f: TimeToMinutes(f.DepartureTime))

    for flight in sorted_flights:
        dep_min = TimeToMinutes(flight.DepartureTime)
        arr_min = TimeToMinutes(flight.ArrivalTime)
        if dep_min == -1 or arr_min == -1:
            unassigned_flights.append(flight)
            continue

        if arr_min < dep_min:
            arr_min += 24 * 60

        assigned = False
        for aircraft in airline.fleet:
            status = aircraft_status[aircraft.callsign]
            if (status["flights_count"] < 2 and
                    status["current_location"] == flight.DepartureAirport and
                    aircraft.capacity >= flight.Passangers and
                    dep_min >= status["available_from"]):

                assigned_flights.append((flight, aircraft))
                status["flights_count"] += 1
                status["current_location"] = flight.ArrivalAirport
                status["available_from"] = arr_min + 120
                assigned = True
                break

        if not assigned:
            unassigned_flights.append(flight)

    return assigned_flights, unassigned_flights

def AssignAircraftsC(airline, max_delay=180):
    assigned_records = []
    unassigned_flights = []

    aircraft_status = {}
    for aircraft in airline.fleet:
        aircraft_status[aircraft.callsign] = {
            "flights_count": 0,
            "current_location": aircraft.location,
            "available_from": 0
        }

    sorted_flights = sorted(airline.operations, key=lambda f: TimeToMinutes(f.DepartureTime))

    for flight in sorted_flights:
        dep_min = TimeToMinutes(flight.DepartureTime)
        duration = FlightDuration(flight)
        if dep_min == -1 or duration == -1:
            unassigned_flights.append(flight)
            continue

        best_aircraft = None
        best_delay = None

        # 1. Intentar asignar sin retraso
        for aircraft in airline.fleet:
            status = aircraft_status[aircraft.callsign]
            if (status["flights_count"] < 2 and
                    status["current_location"] == flight.DepartureAirport and
                    aircraft.capacity >= flight.Passangers and
                    dep_min >= status["available_from"]):
                best_aircraft = aircraft
                best_delay = 0
                break

        # 2. Si no llega a tiempo, buscar el menor retraso posible (<= max_delay)
        if best_aircraft is None:
            min_required_delay = max_delay + 1
            for aircraft in airline.fleet:
                status = aircraft_status[aircraft.callsign]
                if (status["flights_count"] < 2 and
                        status["current_location"] == flight.DepartureAirport and
                        aircraft.capacity >= flight.Passangers):
                    needed_delay = status["available_from"] - dep_min
                    if 0 < needed_delay <= max_delay and needed_delay < min_required_delay:
                        min_required_delay = needed_delay
                        best_aircraft = aircraft
                        best_delay = needed_delay

        if best_aircraft is not None:
            actual_dep = dep_min + best_delay
            actual_arr = actual_dep + duration
            status = aircraft_status[best_aircraft.callsign]
            status["flights_count"] += 1
            status["current_location"] = flight.ArrivalAirport
            status["available_from"] = actual_arr + 120

            assigned_records.append({
                "flight": flight,
                "aircraft": best_aircraft,
                "delay": best_delay,
                "new_dep": MinutesToTime(actual_dep),
                "new_arr": MinutesToTime(actual_arr)
            })
        else:
            unassigned_flights.append(flight)

    return assigned_records, unassigned_flights

def _normalize_assignments(assigned_items):
    normalized = []
    for item in assigned_items:
        if isinstance(item, dict):
            normalized.append(item)
        else:
            flight, aircraft = item
            normalized.append({
                "flight": flight,
                "aircraft": aircraft,
                "delay": 0,
                "new_dep": flight.DepartureTime,
                "new_arr": flight.ArrivalTime
            })
    return normalized

def CalculateProfit(airline, assigned_items, costs=None, custom_fees=None):
    if costs is None:
        costs = LoadCosts()

    fee_map = {ap.code: ap.fee for ap in airline.airports}
    if custom_fees:
        fee_map.update(custom_fees)

    records = _normalize_assignments(assigned_items)

    total_revenue = 0.0
    total_salary = 0.0
    total_fuel = 0.0
    total_fees = 0.0

    for rec in records:
        fl = rec["flight"]
        dur = max(0, FlightDuration(fl))
        dep_fee = fee_map.get(fl.DepartureAirport, 350.0)
        arr_fee = fee_map.get(fl.ArrivalAirport, 350.0)

        total_revenue += fl.Passangers * costs["TICKET"]
        total_salary += costs["SALARY"]
        total_fuel += dur * costs["FUELPERMINUTE"]
        total_fees += (dep_fee + arr_fee)

    total_expenses = total_salary + total_fuel + total_fees
    net_profit = total_revenue - total_expenses

    return {
        "flights_count": len(records),
        "revenue": round(total_revenue, 2),
        "salary_cost": round(total_salary, 2),
        "fuel_cost": round(total_fuel, 2),
        "airport_fees": round(total_fees, 2),
        "total_expenses": round(total_expenses, 2),
        "net_profit": round(net_profit, 2)
    }

def ExportAircraftPlanPDF(airline, aircraft_callsign, assigned_items, algorithm_name, costs, custom_fees, pdf_filename):
    selected_ac = next((ac for ac in airline.fleet if ac.callsign == aircraft_callsign), None)
    if selected_ac is None:
        return False, "Avión no encontrado en la flota."

    records = [r for r in _normalize_assignments(assigned_items) if r["aircraft"].callsign == aircraft_callsign]
    if not records:
        return False, f"El avión {aircraft_callsign} no tiene vuelos asignados en {algorithm_name}."

    fee_map = {ap.code: ap.fee for ap in airline.airports}
    if custom_fees:
        fee_map.update(custom_fees)

    with PdfPages(pdf_filename) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69))
        fig.patch.set_facecolor("#ffffff")
        ax = fig.add_axes([0, 0, 1, 1])
        ax.axis("off")

        ax.text(0.08, 0.93, f"PLAN DE VUELO DIARIO - AEROLÍNEA {airline.name}", fontsize=16, fontweight="bold", color="#1e3a8a")
        ax.text(0.08, 0.90, f"Estrategia aplicada: {algorithm_name}", fontsize=11, color="#475569")
        ax.plot([0.08, 0.92], [0.885, 0.885], color="#2563eb", lw=2)

        ax.text(0.08, 0.84, "DATOS DE LA AERONAVE", fontsize=11, fontweight="bold", color="#0f172a")
        ax.text(0.08, 0.81, f"Matrícula (Callsign): {selected_ac.callsign}", fontsize=10, color="#334155")
        ax.text(0.45, 0.81, f"Modelo: {selected_ac.type}", fontsize=10, color="#334155")
        ax.text(0.08, 0.785, f"Capacidad máxima: {selected_ac.capacity} pasajeros", fontsize=10, color="#334155")
        ax.text(0.45, 0.785, f"Base inicial: {selected_ac.location}", fontsize=10, color="#334155")

        ax.text(0.08, 0.73, "ITINERARIO Y OPERACIONES ASIGNADAS", fontsize=11, fontweight="bold", color="#0f172a")
        headers = ["Tramo", "Vuelo", "Ruta", "Horario Prog.", "Horario Real", "Retraso", "Pax", "Beneficio"]
        col_x = [0.08, 0.15, 0.24, 0.38, 0.52, 0.66, 0.75, 0.82]

        y = 0.695
        ax.add_patch(plt.Rectangle((0.075, y - 0.008), 0.85, 0.028, color="#e2e8f0"))
        for x, h in zip(col_x, headers):
            ax.text(x, y, h, fontsize=8.5, fontweight="bold", color="#1e293b")

        y -= 0.032
        ac_rev, ac_cost = 0.0, 0.0
        for idx, rec in enumerate(records):
            fl = rec["flight"]
            dur = max(0, FlightDuration(fl))
            rev = fl.Passangers * costs["TICKET"]
            cost = costs["SALARY"] + dur * costs["FUELPERMINUTE"] + fee_map.get(fl.DepartureAirport, 350.0) + fee_map.get(fl.ArrivalAirport, 350.0)
            profit = rev - cost
            ac_rev += rev
            ac_cost += cost

            row_vals = [
                f"#{idx + 1}",
                fl.ID,
                f"{fl.DepartureAirport}->{fl.ArrivalAirport}",
                f"{fl.DepartureTime}-{fl.ArrivalTime}",
                f"{rec['new_dep']}-{rec['new_arr']}",
                f"+{rec['delay']}m" if rec["delay"] > 0 else "0m",
                str(fl.Passangers),
                f"{profit:,.0f} €"
            ]
            for x, val in zip(col_x, row_vals):
                ax.text(x, y, val, fontsize=8.5, color="#334155")
            y -= 0.028

        y -= 0.03
        ax.plot([0.08, 0.92], [y + 0.015, y + 0.015], color="#cbd5e1", lw=1)
        ax.text(0.08, y - 0.01, "BALANCE ECONÓMICO DE LA AERONAVE", fontsize=11, fontweight="bold", color="#0f172a")
        ax.text(0.08, y - 0.04, f"Ingresos brutos generados: {ac_rev:,.2f} €", fontsize=10, color="#15803d")
        ax.text(0.08, y - 0.065, f"Costes operativos totales (Tripulación + Combustible + Tasas): {ac_cost:,.2f} €", fontsize=10, color="#b91c1c")
        ax.text(0.08, y - 0.095, f"BENEFICIO NETO DEL AVIÓN: {(ac_rev - ac_cost):,.2f} €", fontsize=11, fontweight="bold", color="#1e3a8a")

        pdf.savefig(fig)
        plt.close(fig)

    return True, f"PDF generado correctamente en:\n{pdf_filename}"

def GetEndOfDayFleet(airline, assigned_items):
    end_locations = {ac.callsign: ac.location for ac in airline.fleet}
    for rec in _normalize_assignments(assigned_items):
        end_locations[rec["aircraft"].callsign] = rec["flight"].ArrivalAirport

    return [
        Aircraft(ac.callsign, ac.type, ac.capacity, end_locations[ac.callsign])
        for ac in airline.fleet
    ]

def SaveEndOfDayAircrafts(airline, assigned_items, filename):
    updated_fleet = GetEndOfDayFleet(airline, assigned_items)
    SaveAircrafts(updated_fleet, filename)
    return updated_fleet

def CountFlightsPerHour(flights):
    hours = list(range(24))
    flights_per_hour = [0] * 24
    for flight in flights:
        departure = TimeToMinutes(flight.DepartureTime)
        arrival = TimeToMinutes(flight.ArrivalTime)
        if arrival <= departure:
            arrival += 24 * 60
        for hour in hours:
            start = hour * 60
            end = start + 60
            if departure < end and arrival > start:
                flights_per_hour[hour] += 1
    return flights_per_hour

# Test section
if __name__ == "__main__":
    airline = LoadAirlineFromFolder("OY", position_variant="A")
    costs = LoadCosts("costs.txt")

    assigned_a, _ = AssignAircraftsA(airline)
    assigned_b, _ = AssignAircraftsB(airline)
    assigned_c, unassigned_c = AssignAircraftsC(airline)

    print("Beneficio Algoritmo A:", CalculateProfit(airline, assigned_a, costs))
    print("Beneficio Algoritmo B:", CalculateProfit(airline, assigned_b, costs))
    print("Beneficio Algoritmo C:", CalculateProfit(airline, assigned_c, costs))
    print(f"Algoritmo C -> Asignados: {len(assigned_c)} | No asignados: {len(unassigned_c)}")