import os

class Airport:
    def __init__(self, code, latitude, longitude, description="", tax=0.0):
        self.code = code
        self.latitude = float(latitude)
        self.longitude = float(longitude)
        self.description = description
        self.tax = float(tax)

def PrintAirport(airport):
    print("ICAO Code: ", airport.code)
    print("Latitude:  ", airport.latitude)
    print("Longitude: ", airport.longitude)
    print("Tax:       ", airport.tax)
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
                        tax = 0.0
                        description = ""

                        # Si hay palabras después de las coordenadas, las une con espacios; si no hay más palabras, deja ""
                        # Comprobar si el último elemento es la tasa numérica
                        if len(parts) > 2:
                            try:
                                tax = float(parts[-1])
                                description = " ".join(parts[2:-1])
                            except ValueError:
                                description = " ".join(parts[2:])

                        airports.append(Airport(code, latitude, longitude, description, tax))
                    except ValueError:
                        continue
                elif len(parts) >= 3:
                    try:
                        latitude = float(parts[1])
                        longitude = float(parts[2])
                        if len(parts) >= 4:
                            tax = float(parts[3])
                        else:
                            tax = 0.0
                        airports.append(Airport(code, latitude, longitude, "", tax))
                    except ValueError:
                        continue
    except FileNotFoundError:
        return []
    return airports

def SaveAirports(airports, filename):
    with open(filename, "w") as file:
        file.write("AIRP CoordinateLongitude,Latitude Description Tax\n")
        for airport in airports:
            desc = f" {airport.description}" if airport.description else ""
            file.write(f"{airport.code} {airport.longitude},{airport.latitude}{desc} {airport.tax}\n")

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
