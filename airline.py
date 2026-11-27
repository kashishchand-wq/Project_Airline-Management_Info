import os
import matplotlib.pyplot as plt
from aircraft import Aircraft, PrintAircraft, PrintAircrafts, LoadAircrafts, SaveAircrafts, LoadAircraftsWithPositions
from flight import Flight, PrintFlight, TimeToMinutes, LoadFlights
from airport import Airport, PrintAirport, LoadAirports

class Airline:
   def __init__(self, name, fleet, operations, airports=None):
       self.name = name
       self.fleet = fleet
       self.operations = operations
       if airports is not None:
           self.airports = airports
       else:
           self.airports = []

# Carga todos los datos de una aerolínea completa a partir de una carpeta y devuelve un objeto Airline con toda esa información reunida.
# Esta es la función que une todas las anteriores (LoadAircraftsWithPositions, LoadFlights y LoadAirports)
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
    # Cambia "OY" por "BA" y "A" por "B" para probar cualquiera de las combinaciones
    airline = LoadAirlineFromFolder("OY", position_variant="A")
    PrintAirline(airline)

    assigned_a, unassigned_a = AssignAircraftsA(airline)
    PrintAssignmentResults(assigned_a, unassigned_a, "ALGORITHM A")

    assigned_b, unassigned_b = AssignAircraftsB(airline)
    PrintAssignmentResults(assigned_b, unassigned_b, "ALGORITHM B")

    # 1. Gráfico general de vuelos programados por hora
    PlotFlights(airline)

    # 2. Gráfico comparativo: Programados vs. Algoritmo A vs. Algoritmo B
    PlotFlightComparison(airline, assigned_a, assigned_b)

    # 3. Mapa de ruta de un avión concreto (elige el primero asignado en B, o el primero de la flota)
    if assigned_b:
        sample_callsign = assigned_b[0][1].callsign
        PlotAircraftRoute(airline, assigned_b, sample_callsign, "Algorithm B")
    elif airline.fleet:
        PlotAircraftRoute(airline, assigned_b, airline.fleet[0].callsign, "Algorithm B")
