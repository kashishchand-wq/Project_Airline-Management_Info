import os


class Airport:
    def __init__(self, code, latitude, longitude, description="", fee=350.0):
        self.code = code
        self.latitude = float(latitude)
        self.longitude = float(longitude)
        self.description = description
        self.fee = float(fee)


def PrintAirport(airport):
    print("ICAO Code: ", airport.code)
    print("Latitude:  ", airport.latitude)
    print("Longitude: ", airport.longitude)
    print("Fee (€):   ", airport.fee)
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
                        fee = 350.0
                        desc_start = 2

                        # Si hay un tercer elemento numérico, lo leemos como tasa del aeropuerto
                        if len(parts) >= 3:
                            try:
                                fee = float(parts[2])
                                desc_start = 3
                            except ValueError:
                                fee = 350.0
                                desc_start = 2

                        # Si hay palabras después de las coordenadas/tasa, las une con espacios; si no hay más palabras, deja ""
                        description = " ".join(parts[desc_start:]) if len(parts) > desc_start else ""
                        airports.append(Airport(code, latitude, longitude, description, fee))
                    except ValueError:
                        continue
                elif len(parts) >= 3:
                    try:
                        latitude = float(parts[1])
                        longitude = float(parts[2])
                        fee = float(parts[3]) if len(parts) >= 4 else 350.0
                        airports.append(Airport(code, latitude, longitude, "", fee))
                    except ValueError:
                        continue
    except FileNotFoundError:
        return []
    return airports


def SaveAirports(airports, filename):
    with open(filename, "w") as file:
        file.write("AIRP CoordinateLongitude,Latitude Fee Description\n")
        for airport in airports:
            desc = f" {airport.description}" if airport.description else ""
            file.write(f"{airport.code} {airport.longitude},{airport.latitude} {airport.fee}{desc}\n")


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
    print("Directorio actual:", os.getcwd())
    print("Carpetas y archivos aquí:", os.listdir("."))

    ruta = os.path.join("OY", "Airports.txt")
    print("¿Existe OY/Airports.txt?:", os.path.exists(ruta))

    loaded_airports = LoadAirports(ruta)
    print(f"Aeropuertos cargados: {len(loaded_airports)}")
    PrintAirports(loaded_airports[:3])