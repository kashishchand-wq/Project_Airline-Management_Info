import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from aircraft import Aircraft, PrintAircraft, PrintAircrafts, LoadAircrafts, SaveAircrafts, LoadAircraftsWithPositions
from flight import Flight, PrintFlight, TimeToMinutes, MinutesToTime, FlightDuration, LoadFlights
from airport import Airport, PrintAirport, LoadAirports

class Airline:
   def __init__(self, name, fleet, operations, airports=None, costs=None):
       self.name = name
       self.fleet = fleet
       self.operations = operations
       if airports is not None:
           self.airports = airports
       else:
           self.airports = []
       if costs is not None:
           self.costs = costs
       else:
           self.costs = {"TICKET": 0.0, "SALARY": 0.0, "FUELPERMINUTE": 0.0}

# Carga todos los datos de una aerolínea completa a partir de una carpeta y devuelve un objeto Airline con toda esa información reunida.
# Esta es la función que une todas las anteriores (LoadAircraftsWithPositions, LoadFlights y LoadAirports)
def LoadAirlineFromFolder(folder_path, position_variant="A"):
    airline_name = os.path.basename(os.path.normpath(folder_path))
    ac_file = os.path.join(folder_path, "Aircrafts.txt")
    pos_file = os.path.join(folder_path, f"AircraftInitialPositions_{position_variant.upper()}.txt")
    ops_file = os.path.join(folder_path, "Operations.txt")
    ap_file = os.path.join(folder_path, "Airports.txt")
    costs_file = os.path.join(folder_path, "Costs.txt")

    fleet = LoadAircraftsWithPositions(ac_file, pos_file)
    operations = LoadFlights(ops_file)
    airports = LoadAirports(ap_file)
    costs = LoadCosts(costs_file)

    return Airline(airline_name, fleet, operations, airports, costs)

def PrintAirline (airline):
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

def PlotFlights (airline):
    hours = list(range(24))
    flights_per_hour = [0] * 24
    for flight in airline.operations:
        departure = TimeToMinutes(flight.DepartureTime)
        arrival = TimeToMinutes(flight.ArrivalTime)

        # Handle flights arriving on the next day
        if arrival <= departure:
            arrival += 24 * 60

        for hour in hours:
            start = hour * 60
            end = start + 60

            # Check whether the flight overlaps this hour
            if departure < end and arrival > start:
                flights_per_hour[hour] += 1

    plt.bar(hours, flights_per_hour)
    plt.xlabel("Hour of the day")
    plt.ylabel("Number of flights in the air")
    plt.title("Flights in the Air per Hour")
    plt.xticks(hours, [f"{hour:02d}:00" for hour in hours], rotation=45)
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.show()

def AssignAircraftsA(airline):
    assigned_flights = []      # Lista de asignaciones: (flight, aircraft)
    unassigned_flights = []    # Lista de objetos Flight sin asignar
    used_callsigns = set()     # Callsigns de aviones ya utilizados en el día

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
    assigned_flights = []      # Lista de parejas: [flight, aircraft]
    unassigned_flights = []    # Lista de vuelos sin asignar

    # Estado temporal de cada avión para no modificar airline.fleet
    aircraft_status = {}
    for aircraft in airline.fleet:
        aircraft_status[aircraft.callsign] = {
            "flights_count": 0,
            "current_location": aircraft.location,
            "available_from": 0
        }

    # Ordenamos una copia de los vuelos por hora de salida
    sorted_flights = sorted(airline.operations, key=lambda f: TimeToMinutes(f.DepartureTime))

    for flight in sorted_flights:
        dep_min = TimeToMinutes(flight.DepartureTime)
        arr_min = TimeToMinutes(flight.ArrivalTime)
        if dep_min == -1 or arr_min == -1:
            unassigned_flights.append(flight)
            continue

        # Si el vuelo llega al día siguiente
        if arr_min < dep_min:
            arr_min += 24 * 60

        assigned = False
        for aircraft in airline.fleet:
            status = aircraft_status[aircraft.callsign]

            if (status["flights_count"] < 2 and
                    status["current_location"] == flight.DepartureAirport and
                    aircraft.capacity >= flight.Passangers and
                    dep_min >= status["available_from"]):

                assigned_flights.append([flight, aircraft])
                status["flights_count"] += 1
                status["current_location"] = flight.ArrivalAirport
                status["available_from"] = arr_min + 120  # Mínimo 2 horas (120 min) de margen
                assigned = True
                break

        if not assigned:
            unassigned_flights.append(flight)

    return assigned_flights, unassigned_flights

def AssignAircraftsC(airline):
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

        duration = FlightDuration(flight)
        if arr_min < dep_min:
            arr_min += 24 * 60

        assigned = False

        # 1. Prioridad: asignar a un avión que ya cumpla el horario sin necesidad de retrasar
        for aircraft in airline.fleet:
            status = aircraft_status[aircraft.callsign]
            if (status["flights_count"] < 2 and
                    status["current_location"] == flight.DepartureAirport and
                    aircraft.capacity >= flight.Passangers and
                    dep_min >= status["available_from"]):
                flight_copy = Flight(
                    flight.ID, flight.DepartureAirport, flight.ArrivalAirport,
                    flight.DepartureTime, flight.ArrivalTime, flight.Passangers, Delay=0
                )
                assigned_flights.append([flight_copy, aircraft])
                status["flights_count"] += 1
                status["current_location"] = flight.ArrivalAirport
                status["available_from"] = arr_min + 120
                assigned = True
                break

        # 2. Si ningún avión cumple sin retraso, buscar uno en el aeropuerto que pueda operar retrasando la salida
        if not assigned:
            best_aircraft = None
            min_delay = None

            for aircraft in airline.fleet:
                status = aircraft_status[aircraft.callsign]
                if (status["flights_count"] < 2 and
                        status["current_location"] == flight.DepartureAirport and
                        aircraft.capacity >= flight.Passangers and
                        dep_min < status["available_from"]):

                    needed_delay = status["available_from"] - dep_min
                    if min_delay is None or needed_delay < min_delay:
                        min_delay = needed_delay
                        best_aircraft = aircraft

            if best_aircraft is not None:
                status = aircraft_status[best_aircraft.callsign]
                new_dep_min = dep_min + min_delay
                new_arr_min = new_dep_min + duration

                flight_copy = Flight(
                    flight.ID,
                    flight.DepartureAirport,
                    flight.ArrivalAirport,
                    MinutesToTime(new_dep_min),
                    MinutesToTime(new_arr_min),
                    flight.Passangers,
                    Delay=min_delay
                )
                assigned_flights.append([flight_copy, best_aircraft])
                status["flights_count"] += 1
                status["current_location"] = flight.ArrivalAirport
                status["available_from"] = new_arr_min + 120
                assigned = True

        if not assigned:
            unassigned_flights.append(flight)

    return assigned_flights, unassigned_flights

def PrintAssignmentResults(assigned_flights, unassigned_flights, algorithm_name="ALGORITHM A"):
    print("=" * 40)
    print(f"ASSIGNED FLIGHTS ({algorithm_name})")
    print("=" * 40)
    if not assigned_flights:
        print("None")
    else:
        for flight, aircraft in assigned_flights:
            print(f"Flight {flight.ID} ({flight.DepartureAirport} -> {flight.ArrivalAirport}, "
                  f"{flight.DepartureTime}-{flight.ArrivalTime}, {flight.Passangers} pax) "
                  f"--> Aircraft: {aircraft.callsign} ({aircraft.type}, cap: {aircraft.capacity})")

    print("\n" + "=" * 40)
    print(f"UNASSIGNED FLIGHTS ({algorithm_name})")
    print("=" * 40)
    if not unassigned_flights:
        print("None")
    else:
        for flight in unassigned_flights:
            print(f"Flight {flight.ID} ({flight.DepartureAirport} -> {flight.ArrivalAirport}, "
                  f"{flight.DepartureTime}-{flight.ArrivalTime}, {flight.Passangers} pax)")

# Calcula dónde acaba estacionado cada avión al terminar la jornada
def GetEndOfDayFleet(airline, assigned_flights):
    # 1. Inicialmente cada avión está en su aeropuerto de inicio del día
    end_locations = {}
    for aircraft in airline.fleet:
        end_locations[aircraft.callsign] = aircraft.location

    # 2. Actualizar ubicación con el aeropuerto de llegada del último vuelo asignado
    for flight, aircraft in assigned_flights:
        end_locations[aircraft.callsign] = flight.ArrivalAirport

    # 3. Construir la nueva lista de objetos Aircraft sin alterar la flota actual
    updated_fleet = []
    for aircraft in airline.fleet:
        new_aircraft = Aircraft(
            aircraft.callsign,
            aircraft.type,
            aircraft.capacity,
            end_locations[aircraft.callsign]
        )
        updated_fleet.append(new_aircraft)

    return updated_fleet

def SaveEndOfDayAircrafts(airline, assigned_flights, filename):
    updated_fleet = GetEndOfDayFleet(airline, assigned_flights)
    SaveAircrafts(updated_fleet, filename)
    return updated_fleet

def LoadCosts(filename="Costs.txt"):
    costs = {
        "TICKET": 0.0,
        "SALARY": 0.0,
        "FUELPERMINUTE": 0.0
    }
    try:
        with open(filename, "r") as file:
            for line in file:
                clean_line = line.replace("=", " ").replace(":", " ").strip()
                parts = clean_line.split()
                if len(parts) >= 2:
                    key = parts[0].upper()
                    if key in costs:
                        try:
                            costs[key] = float(parts[1])
                        except ValueError:
                            continue
    except FileNotFoundError:
        print(f"Warning: {filename} not found. Using 0.0 for all cost parameters.")
    return costs

def CalculateAlgorithmProfit(airline, assigned_flights, costs=None):
    if costs is None:
        costs = airline.costs

    airport_taxes = {ap.code: ap.tax for ap in airline.airports}

    total_revenue = 0.0
    total_salary = 0.0
    total_fuel = 0.0
    total_taxes = 0.0

    for flight, aircraft in assigned_flights:
        # Ingresos
        total_revenue += flight.Passangers * costs.get("TICKET", 0.0)

        # Coste fijo de tripulación por vuelo
        total_salary += costs.get("SALARY", 0.0)

        # Coste de combustible por minuto de vuelo
        duration = FlightDuration(flight)
        if duration > 0:
            total_fuel += duration * costs.get("FUELPERMINUTE", 0.0)

        # Tasas aeroportuarias (aeropuerto de salida + aeropuerto de llegada)
        dep_tax = airport_taxes.get(flight.DepartureAirport, 0.0)
        arr_tax = airport_taxes.get(flight.ArrivalAirport, 0.0)
        total_taxes += (dep_tax + arr_tax)

    total_expenses = total_salary + total_fuel + total_taxes
    net_profit = total_revenue - total_expenses

    return {
        "flights_count": len(assigned_flights),
        "revenue": total_revenue,
        "salary_cost": total_salary,
        "fuel_cost": total_fuel,
        "tax_cost": total_taxes,
        "expenses": total_expenses,
        "profit": net_profit
    }

def PrintProfitComparison(results_dict):
    print("\n" + "=" * 65)
    print("ECONOMIC PROFIT ANALYSIS COMPARISON")
    print("=" * 65)
    header = f"{'Algorithm':<15} {'Flights':>7} {'Revenue':>11} {'Expenses':>11} {'Net Profit':>12}"
    print(header)
    print("-" * 65)
    for alg_name, data in results_dict.items():
        print(f"{alg_name:<15} {data['flights_count']:>7} "
              f"{data['revenue']:>10.2f}€ {data['expenses']:>10.2f}€ {data['profit']:>11.2f}€")
    print("=" * 65)

def GenerateAircraftPlanPDF(airline, assigned_flights, aircraft_callsign, filename, algorithm_name="Algorithm C", costs=None):
    if costs is None:
        costs = airline.costs
    selected_aircraft = None
    for ac in airline.fleet:
        if ac.callsign == aircraft_callsign:
            selected_aircraft = ac
            break

    if selected_aircraft is None:
        print(f"Aircraft '{aircraft_callsign}' not found in fleet.")
        return False

    ac_flights = [flight for flight, ac in assigned_flights if ac.callsign == aircraft_callsign]
    end_airport = ac_flights[-1].ArrivalAirport if ac_flights else selected_aircraft.location

    with PdfPages(filename) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69))  # Tamaño A4 vertical
        ax = fig.add_axes([0, 0, 1, 1])
        ax.axis("off")

        # Encabezado
        ax.text(0.08, 0.93, f"{airline.name.upper()} - DAILY AIRCRAFT FLIGHT PLAN",
                fontsize=16, fontweight="bold", color="#1e3a8a")
        ax.text(0.08, 0.90, f"Assignment Strategy: {algorithm_name}",
                fontsize=11, color="#475569")
        ax.plot([0.08, 0.92], [0.885, 0.885], color="#cbd5e1", linewidth=1.5)

        # Ficha técnica del avión
        ax.text(0.08, 0.85, "AIRCRAFT DETAILS", fontsize=12, fontweight="bold", color="#0f172a")
        details = (
            f"Callsign: {selected_aircraft.callsign}      |      "
            f"Model / Type: {selected_aircraft.type}      |      "
            f"Capacity: {selected_aircraft.capacity} seats\n"
            f"Initial Base Airport: {selected_aircraft.location}      |      "
            f"End-of-Day Airport: {end_airport}      |      "
            f"Total Assigned Flights: {len(ac_flights)}"
        )
        ax.text(0.08, 0.80, details, fontsize=10, color="#1e293b", linespacing=1.6,
                bbox=dict(boxstyle="round,pad=0.6", facecolor="#f8fafc", edgecolor="#cbd5e1"))

        # Itinerario de vuelos
        ax.text(0.08, 0.73, "ASSIGNED SCHEDULE & OPERATIONS", fontsize=12, fontweight="bold", color="#0f172a")

        y_pos = 0.69
        if not ac_flights:
            ax.text(0.08, y_pos, "No flights assigned to this aircraft for today. Remains parked at initial base.",
                    fontsize=10, style="italic", color="#64748b")
            y_pos -= 0.05
        else:
            for idx, f in enumerate(ac_flights, start=1):
                duration = FlightDuration(f)
                delay_val = getattr(f, "delay", 0)
                delay_str = f"  [DELAYED +{delay_val} min to meet 2h turnaround]" if delay_val > 0 else "  [ON TIME]"

                block_text = (
                    f"LEG {idx}: Flight {f.ID}{delay_str}\n"
                    f"  • Route: {f.DepartureAirport}  --->  {f.ArrivalAirport}\n"
                    f"  • Schedule: Departure {f.DepartureTime}  |  Arrival {f.ArrivalTime}  (Duration: {duration} min)\n"
                    f"  • Load: {f.Passangers} / {selected_aircraft.capacity} passengers "
                    f"({(f.Passangers / selected_aircraft.capacity * 100):.1f}% occupancy)"
                )
                ax.text(0.08, y_pos - 0.075, block_text, fontsize=9.5, color="#1e293b", linespacing=1.5,
                        bbox=dict(boxstyle="round,pad=0.6", facecolor="#eff6ff", edgecolor="#93c5fd"))
                y_pos -= 0.14

        # Resumen económico del avión (si se proporcionan costes)
        if costs is not None and ac_flights:
            ac_pairs = [(f, selected_aircraft) for f in ac_flights]
            fin = CalculateAlgorithmProfit(airline, ac_pairs, costs)
            y_pos -= 0.02
            ax.text(0.08, y_pos, "AIRCRAFT ECONOMIC SUMMARY", fontsize=12, fontweight="bold", color="#0f172a")
            fin_text = (
                f"Total Ticket Revenue:  {fin['revenue']:.2f} €\n"
                f"Crew Salaries:         -{fin['salary_cost']:.2f} €\n"
                f"Fuel Consumption:      -{fin['fuel_cost']:.2f} €\n"
                f"Airport Taxes:         -{fin['tax_cost']:.2f} €\n"
                f"----------------------------------------\n"
                f"NET AIRCRAFT PROFIT:   {fin['profit']:.2f} €"
            )
            ax.text(0.08, y_pos - 0.13, fin_text, fontsize=9.5, family="monospace", color="#0f172a", linespacing=1.45,
                    bbox=dict(boxstyle="round,pad=0.6", facecolor="#f0fdf4", edgecolor="#86efac"))

        # Pie de página
        ax.plot([0.08, 0.92], [0.06, 0.06], color="#cbd5e1", linewidth=1)
        ax.text(0.08, 0.04, "Generated automatically by Airline Operations Management System - Version 3",
                fontsize=8, color="#64748b")

        pdf.savefig(fig)
        plt.close(fig)

    return True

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

def PlotFlightComparison(airline, assigned_a, assigned_b):
    hours = list(range(24))

    # Extraemos solo los objetos Flight de las parejas [flight, aircraft]
    flights_a = [flight for flight, aircraft in assigned_a]
    flights_b = [flight for flight, aircraft in assigned_b]

    scheduled_counts = CountFlightsPerHour(airline.operations)
    alg_a_counts = CountFlightsPerHour(flights_a)
    alg_b_counts = CountFlightsPerHour(flights_b)

    width = 0.27
    x_scheduled = [h - width for h in hours]
    x_alg_a = hours
    x_alg_b = [h + width for h in hours]

    plt.figure(figsize=(12, 5))
    plt.bar(x_scheduled, scheduled_counts, width=width, label="Scheduled", color="#94a3b8")
    plt.bar(x_alg_a, alg_a_counts, width=width, label="Algorithm A", color="#3b82f6")
    plt.bar(x_alg_b, alg_b_counts, width=width, label="Algorithm B", color="#10b981")

    plt.xlabel("Hour of the day")
    plt.ylabel("Number of flights in the air")
    plt.title(f"{airline.name} - Scheduled vs. Assigned Flights per Hour")
    plt.xticks(hours, [f"{h:02d}:00" for h in hours], rotation=45)
    plt.legend()
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.show()

def PlotAircraftRoute(airline, assigned_flights, aircraft_callsign, algorithm_name="Algorithm B"):
    selected_aircraft = None
    for ac in airline.fleet:
        if ac.callsign == aircraft_callsign:
            selected_aircraft = ac
            break

    if selected_aircraft is None:
        print(f"Aircraft '{aircraft_callsign}' not found in fleet.")
        return

    airport_coords = {}
    for ap in airline.airports:
        airport_coords[ap.code] = (ap.longitude, ap.latitude)

    ac_flights = [flight for flight, ac in assigned_flights if ac.callsign == aircraft_callsign]

    plt.figure(figsize=(9, 6))

    # 1. Dibujar todos los aeropuertos conocidos
    for code, (lon, lat) in airport_coords.items():
        plt.scatter(lon, lat, color="#64748b", s=60, zorder=3)
        plt.text(lon + 0.25, lat + 0.25, code, fontsize=9, fontweight="bold", color="#1e293b")

    # 2. Marcar el aeropuerto inicial del avión
    if selected_aircraft.location in airport_coords:
        init_lon, init_lat = airport_coords[selected_aircraft.location]
        plt.scatter(init_lon, init_lat, color="#f59e0b", s=140, zorder=4, label=f"Start ({selected_aircraft.location})")

    # 3. Dibujar cada tramo asignado con flechas
    route_colors = ["#2563eb", "#16a34a"]
    for idx, flight in enumerate(ac_flights):
        dep = flight.DepartureAirport
        arr = flight.ArrivalAirport
        if dep in airport_coords and arr in airport_coords:
            x1, y1 = airport_coords[dep]
            x2, y2 = airport_coords[arr]
            color = route_colors[idx % len(route_colors)]

            plt.annotate(
                "",
                xy=(x2, y2),
                xytext=(x1, y1),
                arrowprops=dict(arrowstyle="->", color=color, lw=2.2, shrinkA=6, shrinkB=6),
                zorder=5
            )
            mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
            plt.text(
                mid_x, mid_y + 0.3,
                f"Leg {idx + 1}: {flight.ID}\n({flight.DepartureTime}-{flight.ArrivalTime})",
                fontsize=8, color=color, fontweight="bold", ha="center",
                bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor=color, alpha=0.85)
            )

    if not ac_flights:
        subtitle = "No flights assigned (remained at base)"
    else:
        route_str = " -> ".join([ac_flights[0].DepartureAirport] + [f.ArrivalAirport for f in ac_flights])
        subtitle = f"Route: {route_str}"

    plt.title(f"Aircraft {selected_aircraft.callsign} ({selected_aircraft.type}) - {algorithm_name}\n{subtitle}")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.margins(0.18)
    plt.tight_layout()
    plt.show()

# Test section
if __name__ == "__main__":
    folder = "OY"  # Cambia a "BA" para probar con los datos y costes de BA
    airline = LoadAirlineFromFolder(folder, position_variant="A")

    assigned_a, unassigned_a = AssignAircraftsA(airline)
    assigned_b, unassigned_b = AssignAircraftsB(airline)
    assigned_c, unassigned_c = AssignAircraftsC(airline)

    PrintAssignmentResults(assigned_c, unassigned_c, "ALGORITHM C")

    profit_comparison = {
        "Algorithm A": CalculateAlgorithmProfit(airline, assigned_a, airline.costs),
        "Algorithm B": CalculateAlgorithmProfit(airline, assigned_b, airline.costs),
        "Algorithm C": CalculateAlgorithmProfit(airline, assigned_c, airline.costs),
    }
    PrintProfitComparison(profit_comparison)

    # Gráfico comparativo con los 3 algoritmos
    PlotFlightComparison(airline, assigned_a, assigned_b)

    # Generar PDF del plan de vuelo para un avión asignado en Algoritmo C
    if assigned_c:
        sample_callsign = assigned_c[0][1].callsign
        pdf_name = f"FlightPlan_{folder}_{sample_callsign}.pdf"
        GenerateAircraftPlanPDF(airline, assigned_c, sample_callsign, pdf_name, "Algorithm C", airline.costs)
        print(f"\nPDF generado correctamente: {pdf_name}")
