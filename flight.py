import os

class Flight:
    def __init__(self,ID,DepartureAirport,ArrivalAirport,DepartureTime,ArrivalTime,Passangers,Delay=0):
        self.ID = ID
        self.DepartureAirport = DepartureAirport
        self.ArrivalAirport = ArrivalAirport
        self.DepartureTime = DepartureTime
        self.ArrivalTime = ArrivalTime
        self.Passangers = Passangers
        self.Delay = Delay # Minutos de retraso aplicados (usado en Algoritmo C)

def PrintFlight (flight):
    print("ID: ", flight.ID)
    print("DepartureAirport: ", flight.DepartureAirport)
    print("ArrivalAirport: ", flight.ArrivalAirport)
    print("DepartureTime: ", flight.DepartureTime)
    print("ArrivalTime: ", flight.ArrivalTime)
    print("Passangers: ", flight.Passangers)
    if flight.delay > 0:
        print("Delay (min): ", flight.Delay)

def TimeToMinutes (time):
# Converts and returns time hh:mm to minuts counted from 00:00
    try:
        h, m = time.strip().split(":")
        hours, minutes = int(h), int(m)
        if 0 <= hours < 24 and 0 <= minutes < 60:
            return hours * 60 + minutes
        return -1
    except ValueError:
        return -1

def MinutesToTime (minutes):
# Converts minutes from 00:00 back to "HH:MM" format (modulo 24h)
    minutes = int(minutes) % (24 * 60)
    hours = minutes // 60
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"

def FlightDuration (flight):
# Returns the duration in minutes
    departure = TimeToMinutes(flight.DepartureTime)
    arrival = TimeToMinutes(flight.ArrivalTime)
    if departure == -1 or arrival == -1:
        return -1
    duration = arrival - departure
    if duration < 0:
        duration += 24 * 60
    return duration

def LoadFlights (filename):
    flights = []
    try:
        with open(filename, "r") as file:
            for line in file:
                data = line.strip().split()
                if len(data) != 6:
                    continue

                flight_id = data[0]
                try:
                    passengers = int(data[5])
                except ValueError:
                    continue

                # Detectar formato:
                # Formato OY/BA: ID TIMD TIMA DEPT ARRV PASS
                if ":" in data[1] and ":" in data[2]:
                    departure_time = data[1]
                    arrival_time = data[2]
                    departure_airport = data[3]
                    arrival_airport = data[4]

                # Formato clásico: ID DEPT ARRV TIMD TIMA PASS
                else:
                    departure_airport = data[1]
                    arrival_airport = data[2]
                    departure_time = data[3]
                    arrival_time = data[4]

                # Comprobar horas usando el retorno de TimeToMinutes (-1 indica error)
                dep_min = TimeToMinutes(departure_time)
                arr_min = TimeToMinutes(arrival_time)
                if dep_min == -1 or arr_min == -1 or passengers < 0:
                    continue

                flight = Flight(flight_id,departure_airport,arrival_airport,departure_time,arrival_time,passengers)
                flights.append(flight)
    except FileNotFoundError:
        return []
    return flights

def SaveFlights(flights, filename):
    with open(filename, "w") as file:
        file.write("ID  TIMD TIMA DEPT ARRV PASS\n")
        for flight in flights:
            file.write(f"{flight.ID} {flight.DepartureTime} {flight.ArrivalTime} {flight.DepartureAirport} {flight.ArrivalAirport} {flight.Passangers}\n")

def PrintFlights (flights):
    for flight in flights:
        PrintFlight(flight)
        print("-" * 20)

def AddFlights (flights, flight):
    flights.append(flight)

def RemoveFlights (flights, flight_id):
    for flight in flights:
        if flight.ID == flight_id:
            flights.remove(flight)
            return 0
    return -1

# Test section
if __name__ == "__main__":
    folder = "OY"
    loaded_flights = LoadFlights(os.path.join(folder, "Operations.txt"))
    print(f"Vuelos cargados desde {folder}: {len(loaded_flights)}")
    PrintFlights(loaded_flights[:3]) # [:3] quiere decir que coge los 3 primeros elementos de la lista
