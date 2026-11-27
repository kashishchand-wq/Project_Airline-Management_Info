import os

class Airport:
    def __init__(self, code, latitude, longitude, description=""):
        self.code = code
        self.latitude = float(latitude)
        self.longitude = float(longitude)
        self.description = description

def PrintAirport(airport):
    print("ICAO Code: ", airport.code)
    print("Latitude:  ", airport.latitude)
    print("Longitude: ", airport.longitude)
    if airport.description:
        print("Name:      ", airport.description)

def LoadAirports(filename):
    airports = []
    try:
        with open(filename, "r") as file:
            for line in file:
                parts = line.strip().split()
                # Si línea vacía (not parts) o cabecera del archivo ("AIRP"), salta directamente a la siguiente línea sin procesarla.
                if not parts or parts[0].upper() == "AIRP":
                    continue

                code = parts[0]
                if len(parts) >= 2 and "," in parts[1]:
                    try:
                        lon_str, lat_str = parts[1].split(",")
                        longitude = float(lon_str)
                        latitude = float(lat_str)
                        # Si hay palabras después de las coordenadas, las une con espacios; si no hay más palabras, deja ""
                        description = " ".join(parts[2:]) if len(parts) > 2 else ""
                        airports.append(Airport(code, latitude, longitude, description))
                    except ValueError:
                        continue
                elif len(parts) == 3:
                    try:
                        latitude = float(parts[1])
                        longitude = float(parts[2])
                        airports.append(Airport(code, latitude, longitude))
                    except ValueError:
                        continue
    except FileNotFoundError:
        return []
    return airports

def SaveAirports(airports, filename):
    with open(filename, "w") as file:
        file.write("AIRP CoordinateLongitude,Latitude Description\n")
        for airport in airports:
            desc = f" {airport.description}" if airport.description else ""
            file.write(f"{airport.code} {airport.longitude},{airport.latitude}{desc}\n")

def PrintAirports(airports):
    for airport in airports:
        PrintAirport(airport)
        print("-" * 20)

def AddAirports(airports, airport):
    airports.append(airport)

def RemoveAirports(airports, code):
    for airport in airports:
        if airport.code == code:
            airports.remove(airport)
            return 0
    return -1

# Test section
if __name__ == "__main__":
    folder = "OY"
    loaded_airports = LoadAirports(os.path.join(folder, "Airports.txt"))
    print(f"Aeropuertos cargados desde {folder}: {len(loaded_airports)}")
    PrintAirports(loaded_airports[:3])
